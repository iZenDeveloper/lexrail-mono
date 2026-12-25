"use strict";

const DEFAULT_CONFIG = {
  mode: "off",
  family: "sans",
  scope: "page",
  textSelectors: [],
  blurSelectors: [],
  showIndicator: true,
  tableNowrap: false,
  autoProtect: false,
};

const BADGE_META = {
  off: { text: "", color: "#050a24" },
  mask: { text: "MASK", color: "#2f5bff" },
  spoof: { text: "SPF", color: "#7c3aed" },
  audit: { text: "AUD", color: "#d97706" },
};

const MODE_CYCLE = ["off", "mask", "spoof", "audit"];

function isInjectableUrl(url) {
  return typeof url === "string" && /^https?:\/\//i.test(url);
}

function getOriginInfo(url) {
  try {
    const u = new URL(url);
    if (u.protocol !== "http:" && u.protocol !== "https:") return null;
    return {
      hostname: u.hostname,
      originPattern: `${u.protocol}//${u.hostname}/*`,
      scriptId: `lexrail-auto-${u.protocol.replace(":", "")}-${u.hostname.replace(/[^a-zA-Z0-9-]/g, "-")}`,
    };
  } catch {
    return null;
  }
}

async function getTabStates() {
  const { tabStates = {} } = await chrome.storage.session.get("tabStates");
  return tabStates;
}

async function saveTabState(tabId, state) {
  const tabStates = await getTabStates();
  tabStates[String(tabId)] = state;
  await chrome.storage.session.set({ tabStates });
}

async function deleteTabState(tabId) {
  const tabStates = await getTabStates();
  const key = String(tabId);
  if (Object.prototype.hasOwnProperty.call(tabStates, key)) {
    delete tabStates[key];
    await chrome.storage.session.set({ tabStates });
  }
}

async function updateBadge(tabId, mode) {
  const meta = BADGE_META[mode] || BADGE_META.off;
  try {
    await chrome.action.setBadgeText({ tabId, text: meta.text });
    if (meta.text) {
      await chrome.action.setBadgeBackgroundColor({ tabId, color: meta.color });
      if (chrome.action.setBadgeTextColor) {
        await chrome.action.setBadgeTextColor({ tabId, color: "#ffffff" });
      }
    }
  } catch (err) {
    console.warn("[Lexrail SW] Badge update failed:", err);
  }
}

async function ensureInjected(tabId) {
  try {
    const pong = await chrome.tabs.sendMessage(tabId, { type: "PING" });
    if (pong?.ok) return true;
  } catch {
    // Not injected yet
  }
  await chrome.scripting.executeScript({
    target: { tabId, allFrames: true },
    files: ["content/shield.js"],
  });
  return true;
}

async function applyToTab(tabId, config) {
  const normalized = { ...DEFAULT_CONFIG, ...config };
  try {
    await ensureInjected(tabId);
    const res = await chrome.tabs.sendMessage(tabId, {
      type: "APPLY_STATE",
      state: normalized,
    });
    await saveTabState(tabId, normalized);
    await updateBadge(tabId, normalized.mode);
    return { ok: true, state: normalized, result: res };
  } catch (err) {
    return { ok: false, error: String(err) };
  }
}

async function getEffectiveStateForTab(tab) {
  const tabStates = await getTabStates();
  const sessionState = tabStates[String(tab.id)];
  const { defaults = DEFAULT_CONFIG, domains = {} } = await chrome.storage.local.get([
    "defaults",
    "domains",
  ]);
  const info = isInjectableUrl(tab.url) ? getOriginInfo(tab.url) : null;
  const domainCfg = info ? domains[info.hostname] : null;
  return {
    ...DEFAULT_CONFIG,
    ...defaults,
    ...(domainCfg || {}),
    ...(sessionState || {}),
  };
}

async function registerAutoProtectScript(originPattern, scriptId) {
  const existing = await chrome.scripting.getRegisteredContentScripts({ ids: [scriptId] });
  if (existing.length > 0) {
    await chrome.scripting.unregisterContentScripts({ ids: [scriptId] });
  }
  await chrome.scripting.registerContentScripts([
    {
      id: scriptId,
      matches: [originPattern],
      js: ["content/shield.js"],
      runAt: "document_start",
      allFrames: true,
      persistAcrossSessions: true,
    },
  ]);
}

async function unregisterAutoProtectScript(scriptId) {
  const existing = await chrome.scripting.getRegisteredContentScripts({ ids: [scriptId] });
  if (existing.length > 0) {
    await chrome.scripting.unregisterContentScripts({ ids: [scriptId] });
  }
}

async function syncAllAutoProtectScripts() {
  const { domains = {} } = await chrome.storage.local.get("domains");
  for (const [hostname, cfg] of Object.entries(domains)) {
    if (!cfg?.autoProtect || !cfg.originPattern) continue;
    try {
      const granted = await chrome.permissions.contains({ origins: [cfg.originPattern] });
      if (!granted) continue;
      const info = getOriginInfo(cfg.originPattern.replace(/\*$/, ""));
      const scriptId = info?.scriptId || `lexrail-auto-${hostname.replace(/[^a-zA-Z0-9-]/g, "-")}`;
      await registerAutoProtectScript(cfg.originPattern, scriptId);
    } catch (err) {
      console.warn(`[Lexrail SW] Failed syncing auto-protect for ${hostname}:`, err);
    }
  }
}

// --- Top-level synchronous MV3 event listeners ---

chrome.runtime.onInstalled.addListener((details) => {
  (async () => {
    try {
      if (details.reason === "install") {
        const current = await chrome.storage.local.get(["defaults", "domains"]);
        if (!current.defaults) {
          await chrome.storage.local.set({ defaults: { ...DEFAULT_CONFIG } });
        }
        if (!current.domains) {
          await chrome.storage.local.set({ domains: {} });
        }
      } else if (details.reason === "update") {
        await syncAllAutoProtectScripts();
      }
    } catch (err) {
      console.warn("[Lexrail SW] onInstalled error:", err);
    }
  })();
});

chrome.commands.onCommand.addListener((command) => {
  (async () => {
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) return;
      const current = await getEffectiveStateForTab(tab);
      const { lastActiveMode = "mask" } = await chrome.storage.local.get("lastActiveMode");

      let nextMode = current.mode;
      if (command === "toggle-shield") {
        if (current.mode === "off") {
          nextMode = lastActiveMode !== "off" ? lastActiveMode : "mask";
        } else {
          await chrome.storage.local.set({ lastActiveMode: current.mode });
          nextMode = "off";
        }
      } else if (command === "cycle-mode") {
        const idx = MODE_CYCLE.indexOf(current.mode);
        nextMode = MODE_CYCLE[(idx + 1) % MODE_CYCLE.length];
        if (nextMode !== "off") {
          await chrome.storage.local.set({ lastActiveMode: nextMode });
        }
      }

      const nextState = { ...current, mode: nextMode };
      await applyToTab(tab.id, nextState);
    } catch (err) {
      console.warn(`[Lexrail SW] Command ${command} failed:`, err);
    }
  })();
});

chrome.tabs.onRemoved.addListener((tabId) => {
  deleteTabState(tabId).catch(() => {});
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || typeof message !== "object") return false;

  if (message.type === "SYNC_TAB_STATE") {
    (async () => {
      try {
        const tabId = message.tabId ?? sender.tab?.id;
        if (tabId == null) {
          sendResponse({ ok: false, error: "missing tabId" });
          return;
        }
        const normalized = { ...DEFAULT_CONFIG, ...(message.state || {}) };
        await saveTabState(tabId, normalized);
        await updateBadge(tabId, normalized.mode);
        sendResponse({ ok: true });
      } catch (err) {
        sendResponse({ ok: false, error: String(err) });
      }
    })();
    return true;
  }

  if (message.type === "APPLY_TO_TAB") {
    (async () => {
      const res = await applyToTab(message.tabId, message.state);
      sendResponse(res);
    })();
    return true;
  }

  if (message.type === "START_PICKER_ON_TAB") {
    (async () => {
      try {
        await ensureInjected(message.tabId);
        await chrome.tabs.sendMessage(message.tabId, {
          type: "START_PICKER",
          pickType: message.pickType === "blur" ? "blur" : "text",
        });
        sendResponse({ ok: true });
      } catch (err) {
        sendResponse({ ok: false, error: String(err) });
      }
    })();
    return true;
  }

  if (message.type === "ENABLE_AUTO_PROTECT") {
    (async () => {
      try {
        const info = getOriginInfo(message.originPattern.replace(/\*$/, ""));
        if (!info) {
          sendResponse({ ok: false, error: "Unsupported origin" });
          return;
        }
        const granted = await chrome.permissions.contains({ origins: [info.originPattern] });
        if (!granted) {
          sendResponse({ ok: false, error: "Host permission not granted" });
          return;
        }
        await registerAutoProtectScript(info.originPattern, info.scriptId);
        sendResponse({ ok: true, scriptId: info.scriptId });
      } catch (err) {
        sendResponse({ ok: false, error: String(err) });
      }
    })();
    return true;
  }

  if (message.type === "DISABLE_AUTO_PROTECT") {
    (async () => {
      try {
        const info = getOriginInfo(message.originPattern.replace(/\*$/, ""));
        if (info) {
          await unregisterAutoProtectScript(info.scriptId);
        }
        sendResponse({ ok: true });
      } catch (err) {
        sendResponse({ ok: false, error: String(err) });
      }
    })();
    return true;
  }

  return false;
});
