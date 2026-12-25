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

const PILL_LABELS = {
  off: "TẮT",
  mask: "MASK",
  spoof: "SPOOF",
  audit: "AUDIT",
};

let activeTab = null;
let originInfo = null;
let currentState = { ...DEFAULT_CONFIG };

const els = {
  hostLabel: document.getElementById("hostLabel"),
  statusPill: document.getElementById("statusPill"),
  restrictedBanner: document.getElementById("restrictedBanner"),
  controlsWrap: document.getElementById("controlsWrap"),
  modeBtns: Array.from(document.querySelectorAll(".mode-btn")),
  familyBtns: Array.from(document.querySelectorAll("[data-family]")),
  scopeBtns: Array.from(document.querySelectorAll("[data-scope]")),
  scopeRegionsBtn: document.getElementById("scopeRegionsBtn"),
  regionCountHint: document.getElementById("regionCountHint"),
  pickTextBtn: document.getElementById("pickTextBtn"),
  pickBlurBtn: document.getElementById("pickBlurBtn"),
  selectorList: document.getElementById("selectorList"),
  autoProtectChk: document.getElementById("autoProtectChk"),
  showIndicatorChk: document.getElementById("showIndicatorChk"),
  tableNowrapChk: document.getElementById("tableNowrapChk"),
  feedbackMsg: document.getElementById("feedbackMsg"),
};

function parseOrigin(url) {
  if (!url || typeof url !== "string") return null;
  try {
    const u = new URL(url);
    if (u.protocol !== "http:" && u.protocol !== "https:") return null;
    return {
      hostname: u.hostname,
      originPattern: `${u.protocol}//${u.hostname}/*`,
    };
  } catch {
    return null;
  }
}

function showFeedback(text, isError = false) {
  if (!text) {
    els.feedbackMsg.hidden = true;
    els.feedbackMsg.textContent = "";
    els.feedbackMsg.classList.remove("err");
    return;
  }
  els.feedbackMsg.hidden = false;
  els.feedbackMsg.textContent = text;
  els.feedbackMsg.classList.toggle("err", isError);
}

function renderState() {
  els.statusPill.textContent = PILL_LABELS[currentState.mode] || "TẮT";
  els.statusPill.setAttribute("data-mode", currentState.mode);

  for (const btn of els.modeBtns) {
    btn.setAttribute("aria-pressed", String(btn.dataset.mode === currentState.mode));
  }
  for (const btn of els.familyBtns) {
    btn.setAttribute("aria-pressed", String(btn.dataset.family === currentState.family));
  }
  for (const btn of els.scopeBtns) {
    btn.setAttribute("aria-pressed", String(btn.dataset.scope === currentState.scope));
  }

  const textList = currentState.textSelectors || [];
  const blurList = currentState.blurSelectors || [];
  els.scopeRegionsBtn.textContent = `Chỉ vùng chọn (${textList.length})`;
  els.regionCountHint.textContent =
    currentState.scope === "regions"
      ? `${textList.length} vùng chữ · ${blurList.length} mờ`
      : blurList.length > 0
      ? `Toàn trang · ${blurList.length} mờ`
      : "Toàn trang";

  els.autoProtectChk.checked = Boolean(currentState.autoProtect);
  els.showIndicatorChk.checked = currentState.showIndicator !== false;
  els.tableNowrapChk.checked = Boolean(currentState.tableNowrap);

  renderSelectorList(textList, blurList);
}

function renderSelectorList(textList, blurList) {
  els.selectorList.textContent = "";
  const items = [
    ...textList.map((sel) => ({ type: "text", sel })),
    ...blurList.map((sel) => ({ type: "blur", sel })),
  ];
  for (const item of items) {
    const li = document.createElement("li");
    li.className = "sel-item";

    const tag = document.createElement("span");
    tag.className = item.type === "blur" ? "sel-tag blur" : "sel-tag";
    tag.textContent = item.type === "blur" ? "Mờ" : "Chữ";

    const code = document.createElement("span");
    code.className = "sel-code";
    code.textContent = item.sel;
    code.title = item.sel;

    const del = document.createElement("button");
    del.type = "button";
    del.className = "sel-del";
    del.textContent = "×";
    del.setAttribute("aria-label", `Xóa vùng ${item.sel}`);
    del.addEventListener("click", async () => {
      if (item.type === "blur") {
        currentState.blurSelectors = currentState.blurSelectors.filter((s) => s !== item.sel);
      } else {
        currentState.textSelectors = currentState.textSelectors.filter((s) => s !== item.sel);
        if (currentState.textSelectors.length === 0 && currentState.scope === "regions") {
          currentState.scope = "page";
        }
      }
      await persistAndApply();
    });

    li.append(tag, code, del);
    els.selectorList.appendChild(li);
  }
}

async function persistDomainAndDefaults(next) {
  const { domains = {} } = await chrome.storage.local.get("domains");
  const defaults = {
    mode: next.mode,
    family: next.family,
    showIndicator: next.showIndicator,
    tableNowrap: next.tableNowrap,
  };
  const updates = { defaults };
  if (next.mode !== "off") {
    updates.lastActiveMode = next.mode;
  }
  if (originInfo) {
    domains[originInfo.hostname] = {
      ...next,
      originPattern: originInfo.originPattern,
    };
    updates.domains = domains;
  }
  await chrome.storage.local.set(updates);
}

async function persistAndApply() {
  renderState();
  showFeedback("");
  try {
    await persistDomainAndDefaults(currentState);
    if (activeTab?.id != null && originInfo) {
      const res = await chrome.runtime.sendMessage({
        type: "APPLY_TO_TAB",
        tabId: activeTab.id,
        state: currentState,
      });
      if (!res?.ok) {
        showFeedback("Không thể áp dụng trên trang này.", true);
      }
    }
  } catch (err) {
    showFeedback(`Lỗi: ${err.message || err}`, true);
  }
}

async function startPicker(pickType) {
  if (!activeTab?.id || !originInfo) return;
  try {
    const res = await chrome.runtime.sendMessage({
      type: "START_PICKER_ON_TAB",
      tabId: activeTab.id,
      pickType,
    });
    if (res?.ok) {
      window.close();
    } else {
      showFeedback("Không thể bật chế độ chọn vùng trên trang này.", true);
    }
  } catch (err) {
    showFeedback(`Lỗi: ${err.message || err}`, true);
  }
}

function wireEvents() {
  for (const btn of els.modeBtns) {
    btn.addEventListener("click", async () => {
      currentState.mode = btn.dataset.mode;
      await persistAndApply();
    });
  }

  for (const btn of els.familyBtns) {
    btn.addEventListener("click", async () => {
      currentState.family = btn.dataset.family;
      if (currentState.mode === "off") currentState.mode = "mask";
      await persistAndApply();
    });
  }

  for (const btn of els.scopeBtns) {
    btn.addEventListener("click", async () => {
      const targetScope = btn.dataset.scope;
      if (targetScope === "regions" && currentState.textSelectors.length === 0) {
        showFeedback("Chưa có vùng nào — hãy bấm '+ Chọn vùng che chữ'.");
        return;
      }
      currentState.scope = targetScope;
      await persistAndApply();
    });
  }

  els.pickTextBtn.addEventListener("click", () => startPicker("text"));
  els.pickBlurBtn.addEventListener("click", () => startPicker("blur"));

  els.showIndicatorChk.addEventListener("change", async () => {
    currentState.showIndicator = els.showIndicatorChk.checked;
    await persistAndApply();
  });

  els.tableNowrapChk.addEventListener("change", async () => {
    currentState.tableNowrap = els.tableNowrapChk.checked;
    await persistAndApply();
  });

  // CRITICAL MV3 RULE: chrome.permissions.request() must be called synchronously
  // with NO await before it inside the user-gesture event handler!
  els.autoProtectChk.addEventListener("change", () => {
    if (!originInfo) {
      els.autoProtectChk.checked = false;
      return;
    }
    const wantOn = els.autoProtectChk.checked;
    const originPattern = originInfo.originPattern;

    if (wantOn) {
      const permPromise = chrome.permissions.request({ origins: [originPattern] });
      (async () => {
        try {
          const granted = await permPromise;
          if (!granted) {
            els.autoProtectChk.checked = false;
            showFeedback("Chưa cấp quyền cho trang này nên chưa thể tự động bật.", true);
            return;
          }
          currentState.autoProtect = true;
          if (currentState.mode === "off") {
            currentState.mode = "mask";
          }
          await persistAndApply();
          const reg = await chrome.runtime.sendMessage({
            type: "ENABLE_AUTO_PROTECT",
            originPattern,
          });
          if (reg?.ok) {
            showFeedback(`Đã bật tự động bảo vệ cho ${originInfo.hostname}.`);
          } else {
            showFeedback("Không thể đăng ký tự động bảo vệ.", true);
          }
        } catch (err) {
          els.autoProtectChk.checked = false;
          showFeedback(`Lỗi cấp quyền: ${err.message || err}`, true);
        }
      })();
    } else {
      (async () => {
        try {
          currentState.autoProtect = false;
          await persistDomainAndDefaults(currentState);
          await chrome.runtime.sendMessage({
            type: "DISABLE_AUTO_PROTECT",
            originPattern,
          });
          try {
            await chrome.permissions.remove({ origins: [originPattern] });
          } catch {
            // Optional cleanup
          }
          renderState();
          showFeedback(`Đã tắt tự động bảo vệ cho ${originInfo.hostname}.`);
        } catch (err) {
          showFeedback(`Lỗi: ${err.message || err}`, true);
        }
      })();
    }
  });
}

async function init() {
  wireEvents();
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    activeTab = tab || null;
    originInfo = parseOrigin(tab?.url);

    if (!originInfo) {
      els.hostLabel.textContent = "Trang không hỗ trợ";
      els.restrictedBanner.hidden = false;
      els.controlsWrap.classList.add("disabled-controls");
      return;
    }

    els.hostLabel.textContent = originInfo.hostname;

    const [{ defaults = DEFAULT_CONFIG, domains = {} }, sessionData] = await Promise.all([
      chrome.storage.local.get(["defaults", "domains"]),
      chrome.storage.session.get("tabStates"),
    ]);

    const domainCfg = domains[originInfo.hostname] || {};
    const tabStates = sessionData?.tabStates || {};
    const tabCfg = tabStates[String(tab.id)] || {};

    currentState = {
      ...DEFAULT_CONFIG,
      ...defaults,
      ...domainCfg,
      ...tabCfg,
      autoProtect: Boolean(domainCfg.autoProtect),
      textSelectors: Array.isArray(domainCfg.textSelectors)
        ? domainCfg.textSelectors
        : Array.isArray(tabCfg.textSelectors)
        ? tabCfg.textSelectors
        : [],
      blurSelectors: Array.isArray(domainCfg.blurSelectors)
        ? domainCfg.blurSelectors
        : Array.isArray(tabCfg.blurSelectors)
        ? tabCfg.blurSelectors
        : [],
    };

    renderState();
  } catch (err) {
    showFeedback(`Không thể khởi tạo: ${err.message || err}`, true);
  }
}

document.addEventListener("DOMContentLoaded", init);
