(() => {
  "use strict";

  if (globalThis.__LEXRAIL_SHIELD_LOADED__) {
    return;
  }
  globalThis.__LEXRAIL_SHIELD_LOADED__ = true;

  const FONT_DEFS = {
    sans: {
      cssName: "LexrailShieldSans",
      fallback: "sans-serif",
      faces: [
        { file: "LexrailSans.woff2", weight: "400", style: "normal" },
        { file: "LexrailSans-Medium.woff2", weight: "500", style: "normal" },
        { file: "LexrailSans-SemiBold.woff2", weight: "600", style: "normal" },
        { file: "LexrailSans-Bold.woff2", weight: "700", style: "normal" },
        { file: "LexrailSans-Italic.woff2", weight: "400", style: "italic" },
      ],
    },
    viet: {
      cssName: "LexrailShieldViet",
      fallback: "sans-serif",
      faces: [
        { file: "LexrailViet.woff2", weight: "400", style: "normal" },
        { file: "LexrailViet-Bold.woff2", weight: "700", style: "normal" },
      ],
    },
    code: {
      cssName: "LexrailShieldCode",
      fallback: "monospace",
      faces: [
        { file: "LexrailCode.woff2", weight: "400", style: "normal" },
        { file: "LexrailCode-Bold.woff2", weight: "700", style: "normal" },
      ],
    },
  };

  const MODE_META = {
    mask: {
      label: "Mask",
      accent: "#2f5bff",
      features: '"calt" 1, "ss01" 1',
    },
    spoof: {
      label: "Spoof",
      accent: "#7c3aed",
      features: '"calt" 1, "ss02" 1',
    },
    audit: {
      label: "Audit",
      accent: "#d97706",
      features: '"calt" 1, "ss01" 0, "ss02" 0',
    },
  };

  const ICON_EXCLUSIONS = [
    ".material-icons",
    ".material-icons-outlined",
    ".material-icons-round",
    ".material-icons-sharp",
    ".material-icons-two-tone",
    '[class*="material-symbols"]',
    ".fa",
    ".fas",
    ".far",
    ".fal",
    ".fab",
    ".fad",
    '[class^="fa-"]',
    '[class*=" fa-"]',
    ".codicon",
    ".glyphicon",
    ".dashicons",
    ".anticon",
    ".mdi",
    '[class^="mdi-"]',
    '[class*=" mdi-"]',
    ".bx",
    '[class^="bx-"]',
    '[class*=" bx-"]',
    '[class^="ri-"]',
    '[class*=" ri-"]',
    '[class^="bi-"]',
    '[class*=" bi-"]',
    '[class^="lucide-"]',
    '[class*=" lucide-"]',
    "svg",
    "svg *",
    "[data-lexrail-ui]",
    "[data-lexrail-ui] *",
  ]
    .map((s) => `:not(${s})`)
    .join("");

  const MONO_SELECTORS = [
    "code",
    "pre",
    "kbd",
    "samp",
    "tt",
    ".monaco-editor",
    ".CodeMirror",
  ];

  const DEFAULT_STATE = {
    mode: "off",
    family: "sans",
    scope: "page",
    textSelectors: [],
    blurSelectors: [],
    showIndicator: true,
    tableNowrap: false,
  };

  const loadedFamilies = new Map();
  let sharedSheet = null;
  let fallbackStyleEl = null;
  let patchedRoots = new WeakSet();
  let activeShadowRoots = new Set();
  let domObserver = null;
  let scanQueue = [];
  let scanScheduled = false;
  let indicatorHost = null;
  let pickerCleanup = null;
  let currentState = { ...DEFAULT_STATE };

  function normalizeState(raw) {
    const mode = ["off", "mask", "spoof", "audit"].includes(raw?.mode) ? raw.mode : "off";
    const family = Object.prototype.hasOwnProperty.call(FONT_DEFS, raw?.family) ? raw.family : "sans";
    const scope = raw?.scope === "regions" ? "regions" : "page";
    const textSelectors = Array.isArray(raw?.textSelectors)
      ? [...new Set(raw.textSelectors.filter((s) => typeof s === "string" && s.trim()))]
      : [];
    const blurSelectors = Array.isArray(raw?.blurSelectors)
      ? [...new Set(raw.blurSelectors.filter((s) => typeof s === "string" && s.trim()))]
      : [];
    return {
      mode,
      family,
      scope,
      textSelectors,
      blurSelectors,
      showIndicator: raw?.showIndicator !== false,
      tableNowrap: Boolean(raw?.tableNowrap),
    };
  }

  function isValidSelector(selector) {
    if (!selector || typeof selector !== "string") return false;
    try {
      document.querySelector(selector);
      return true;
    } catch {
      return false;
    }
  }

  async function ensureFamilyLoaded(familyKey) {
    if (loadedFamilies.has(familyKey)) {
      return loadedFamilies.get(familyKey);
    }
    const def = FONT_DEFS[familyKey];
    if (!def) return false;

    const task = (async () => {
      try {
        const faces = await Promise.all(
          def.faces.map(async (f) => {
            const url = chrome.runtime.getURL(`fonts/${f.file}`);
            const resp = await fetch(url);
            if (!resp.ok) throw new Error(`HTTP ${resp.status} for ${f.file}`);
            const buf = await resp.arrayBuffer();
            const ff = new FontFace(def.cssName, buf, {
              weight: f.weight,
              style: f.style,
              display: "swap",
            });
            await ff.load();
            return ff;
          })
        );
        for (const ff of faces) {
          document.fonts.add(ff);
        }
        return true;
      } catch (err) {
        console.warn(`[Lexrail ScreenShield] Font load failed for "${familyKey}":`, err);
        loadedFamilies.delete(familyKey);
        return false;
      }
    })();

    loadedFamilies.set(familyKey, task);
    return task;
  }

  function buildCss(state) {
    if (state.mode === "off") return "";
    const meta = MODE_META[state.mode];
    const fam = FONT_DEFS[state.family];
    const codeFam = FONT_DEFS.code;
    const validText = state.textSelectors.filter(isValidSelector);
    const validBlur = state.blurSelectors.filter(isValidSelector);

    const rules = [];
    const textProps = [
      `font-family: "${fam.cssName}", ${fam.fallback} !important;`,
      `font-feature-settings: ${meta.features} !important;`,
      `font-variant-ligatures: contextual common-ligatures !important;`,
      `letter-spacing: 0 !important;`,
      `text-rendering: optimizeLegibility !important;`,
    ].join("\n  ");

    const monoProps = [
      `font-family: "${codeFam.cssName}", monospace !important;`,
      `font-feature-settings: ${meta.features} !important;`,
      `font-variant-ligatures: contextual common-ligatures !important;`,
      `letter-spacing: 0 !important;`,
      `text-rendering: optimizeLegibility !important;`,
    ].join("\n  ");

    if (state.scope === "page") {
      rules.push(
        `body, body *${ICON_EXCLUSIONS}, input, textarea, select, option {\n  ${textProps}\n}`
      );
      const monoTargets = MONO_SELECTORS.map((s) => `${s}, ${s} *${ICON_EXCLUSIONS}`).join(",\n");
      rules.push(`${monoTargets} {\n  ${monoProps}\n}`);
    } else if (validText.length > 0) {
      const regionTargets = validText
        .flatMap((sel) => [
          `${sel}${ICON_EXCLUSIONS}`,
          `${sel} *${ICON_EXCLUSIONS}`,
        ])
        .join(",\n");
      rules.push(`${regionTargets} {\n  ${textProps}\n}`);

      const regionMono = validText
        .flatMap((sel) => MONO_SELECTORS.map((m) => `${sel} ${m}, ${sel} ${m} *${ICON_EXCLUSIONS}`))
        .join(",\n");
      rules.push(`${regionMono} {\n  ${monoProps}\n}`);
    }

    if (state.tableNowrap) {
      rules.push(
        `table td:not([data-lexrail-ui]), table th:not([data-lexrail-ui]) {\n  white-space: nowrap !important;\n}`
      );
    }

    if (validBlur.length > 0) {
      rules.push(
        `${validBlur.join(",\n")} {\n  filter: blur(10px) !important;\n  user-select: none !important;\n}`
      );
    }

    return rules.join("\n\n");
  }

  function ensureSharedSheet() {
    if (sharedSheet) return sharedSheet;
    try {
      sharedSheet = new CSSStyleSheet();
      return sharedSheet;
    } catch {
      return null;
    }
  }

  function attachSheetToDocument(cssText) {
    const sheet = ensureSharedSheet();
    if (sheet && "adoptedStyleSheets" in document) {
      try {
        sheet.replaceSync(cssText);
        if (cssText && !document.adoptedStyleSheets.includes(sheet)) {
          document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
        } else if (!cssText && document.adoptedStyleSheets.includes(sheet)) {
          document.adoptedStyleSheets = document.adoptedStyleSheets.filter((s) => s !== sheet);
        }
        if (fallbackStyleEl) {
          fallbackStyleEl.remove();
          fallbackStyleEl = null;
        }
        return true;
      } catch {
        // Fallback below
      }
    }

    if (!cssText) {
      if (fallbackStyleEl) {
        fallbackStyleEl.remove();
        fallbackStyleEl = null;
      }
      return false;
    }
    if (!fallbackStyleEl) {
      fallbackStyleEl = document.createElement("style");
      fallbackStyleEl.id = "lexrail-shield-style";
      fallbackStyleEl.setAttribute("data-lexrail-ui", "1");
      (document.head || document.documentElement).appendChild(fallbackStyleEl);
    }
    fallbackStyleEl.textContent = cssText;
    return false;
  }

  function attachSheetToShadow(shadowRoot) {
    const sheet = ensureSharedSheet();
    if (!sheet || !shadowRoot || !("adoptedStyleSheets" in shadowRoot)) return;
    if (shadowRoot.host?.hasAttribute?.("data-lexrail-ui")) return;
    if (patchedRoots.has(shadowRoot)) return;
    try {
      if (!shadowRoot.adoptedStyleSheets.includes(sheet)) {
        shadowRoot.adoptedStyleSheets = [...shadowRoot.adoptedStyleSheets, sheet];
      }
      patchedRoots.add(shadowRoot);
      activeShadowRoots.add(shadowRoot);
    } catch {
      // Ignore closed/locked roots
    }
  }

  function detachAllShadows() {
    if (sharedSheet) {
      for (const root of activeShadowRoots) {
        try {
          if (root.adoptedStyleSheets.includes(sharedSheet)) {
            root.adoptedStyleSheets = root.adoptedStyleSheets.filter((s) => s !== sharedSheet);
          }
        } catch {
          // Root may be gone
        }
      }
    }
    activeShadowRoots.clear();
    patchedRoots = new WeakSet();
  }

  function flushShadowQueue() {
    scanScheduled = false;
    if (currentState.mode === "off") {
      scanQueue = [];
      return;
    }
    const BATCH = 20;
    const chunk = scanQueue.splice(0, BATCH);
    for (const el of chunk) {
      if (el?.shadowRoot) {
        attachSheetToShadow(el.shadowRoot);
        enqueueSubtree(el.shadowRoot);
      }
    }
    if (scanQueue.length > 0) {
      scheduleShadowFlush();
    }
  }

  function scheduleShadowFlush() {
    if (scanScheduled) return;
    scanScheduled = true;
    requestAnimationFrame(flushShadowQueue);
  }

  function enqueueSubtree(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    if (root instanceof Element && root.shadowRoot && !root.hasAttribute("data-lexrail-ui")) {
      scanQueue.push(root);
    }
    const nodes = root.querySelectorAll("*");
    for (let i = 0; i < nodes.length; i += 1) {
      const el = nodes[i];
      if (el.shadowRoot && !el.hasAttribute("data-lexrail-ui")) {
        scanQueue.push(el);
      }
    }
    if (scanQueue.length > 0) {
      scheduleShadowFlush();
    }
  }

  function startShadowObserver() {
    if (domObserver) return;
    const target = document.documentElement || document;
    domObserver = new MutationObserver((mutations) => {
      if (currentState.mode === "off") return;
      for (const m of mutations) {
        for (const node of m.addedNodes) {
          if (node instanceof Element && !node.hasAttribute("data-lexrail-ui")) {
            enqueueSubtree(node);
          }
        }
      }
    });
    domObserver.observe(target, { childList: true, subtree: true });
    enqueueSubtree(document);
  }

  function stopShadowObserver() {
    if (domObserver) {
      domObserver.disconnect();
      domObserver = null;
    }
    scanQueue = [];
    scanScheduled = false;
  }

  function updateIndicator(state) {
    if (window !== window.top) return;
    const shouldShow = state.mode !== "off" && state.showIndicator;
    if (!shouldShow) {
      if (indicatorHost) {
        indicatorHost.remove();
        indicatorHost = null;
      }
      return;
    }
    const meta = MODE_META[state.mode];
    if (!indicatorHost) {
      indicatorHost = document.createElement("div");
      indicatorHost.setAttribute("data-lexrail-ui", "1");
      indicatorHost.style.cssText =
        "position:fixed;inset:0;pointer-events:none;z-index:2147483646;display:block;";
      const sr = indicatorHost.attachShadow({ mode: "open" });
      sr.innerHTML = `
        <style>
          .bar {
            position: fixed; top: 0; left: 0; right: 0; height: 2px;
            background: var(--lr-accent, #2f5bff);
            pointer-events: none;
            box-shadow: 0 0 8px rgba(47,91,255,0.45);
          }
          .pill {
            position: fixed; right: 12px; bottom: 12px;
            display: inline-flex; align-items: center; gap: 6px;
            padding: 4px 10px;
            background: rgba(5, 10, 36, 0.84);
            border: 1px solid var(--lr-accent, #2f5bff);
            color: #e6ebff;
            font: 600 11px/1.2 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            letter-spacing: 0.02em;
            border-radius: 3px;
            backdrop-filter: blur(6px);
            pointer-events: none;
          }
          .dot {
            width: 6px; height: 6px; border-radius: 50%;
            background: var(--lr-accent, #2f5bff);
          }
        </style>
        <div class="bar"></div>
        <div class="pill"><span class="dot"></span><span id="lbl"></span></div>
      `;
      (document.documentElement || document.body).appendChild(indicatorHost);
    }
    const sr = indicatorHost.shadowRoot;
    sr.host.style.setProperty("--lr-accent", meta.accent);
    const lbl = sr.getElementById("lbl");
    if (lbl) {
      const scopeNote = state.scope === "regions" ? ` · ${state.textSelectors.length} vùng` : "";
      lbl.textContent = `Lexrail · ${meta.label}${scopeNote}`;
    }
  }

  async function applyState(rawState) {
    const state = normalizeState(rawState);
    currentState = state;

    if (state.mode === "off") {
      stopShadowObserver();
      attachSheetToDocument("");
      detachAllShadows();
      updateIndicator(state);
      return { ok: true, mode: "off", loadedFonts: [], shadowCount: 0 };
    }

    const familiesToLoad = state.family === "code" ? ["code"] : [state.family, "code"];
    await Promise.all(familiesToLoad.map((f) => ensureFamilyLoaded(f)));

    const cssText = buildCss(state);
    attachSheetToDocument(cssText);
    startShadowObserver();
    updateIndicator(state);

    return {
      ok: true,
      mode: state.mode,
      loadedFonts: familiesToLoad.filter((f) => loadedFamilies.has(f)),
      shadowCount: activeShadowRoots.size,
    };
  }

  function cssEscapeIdent(str) {
    if (globalThis.CSS?.escape) return globalThis.CSS.escape(str);
    return str.replace(/([^a-zA-Z0-9_-])/g, "\\$1");
  }

  function buildElementSelector(el, wholeColumn) {
    if (!(el instanceof Element)) return "";

    if (wholeColumn) {
      const cell = el.closest("td, th");
      if (cell && cell.parentElement) {
        const idx = Array.from(cell.parentElement.children).indexOf(cell) + 1;
        const table = cell.closest("table");
        if (table) {
          const tableSel = table.id ? `#${cssEscapeIdent(table.id)}` : buildSimplePath(table, 3);
          return `${tableSel} tr > :is(td, th):nth-child(${idx})`;
        }
        return `tr > :is(td, th):nth-child(${idx})`;
      }
    }

    if (el.id && !/^\d/.test(el.id) && el.id.length < 64) {
      const idSel = `#${cssEscapeIdent(el.id)}`;
      if (isUnique(idSel)) return idSel;
    }

    for (const attr of ["data-testid", "data-test", "data-cy", "name"]) {
      const val = el.getAttribute(attr);
      if (val && val.length < 64) {
        const attrSel = `${el.tagName.toLowerCase()}[${attr}="${val.replace(/"/g, '\\"')}"]`;
        if (isUnique(attrSel)) return attrSel;
      }
    }

    return buildSimplePath(el, 4);
  }

  function isUnique(sel) {
    try {
      return document.querySelectorAll(sel).length === 1;
    } catch {
      return false;
    }
  }

  function buildSimplePath(el, maxDepth) {
    const parts = [];
    let cur = el;
    let depth = 0;
    while (cur && cur.nodeType === 1 && cur !== document.body && cur !== document.documentElement && depth < maxDepth) {
      let part = cur.tagName.toLowerCase();
      if (cur.id && !/^\d/.test(cur.id) && cur.id.length < 48) {
        parts.unshift(`#${cssEscapeIdent(cur.id)}`);
        break;
      }
      const stableClasses = Array.from(cur.classList)
        .filter((c) => c.length >= 2 && c.length <= 32 && !/^(is-|has-|active|hover|focus|selected)/.test(c) && !/\d{4,}/.test(c))
        .slice(0, 2);
      if (stableClasses.length > 0) {
        part += stableClasses.map((c) => `.${cssEscapeIdent(c)}`).join("");
      } else if (cur.parentElement) {
        const siblings = Array.from(cur.parentElement.children).filter((s) => s.tagName === cur.tagName);
        if (siblings.length > 1) {
          part += `:nth-of-type(${siblings.indexOf(cur) + 1})`;
        }
      }
      parts.unshift(part);
      const candidate = parts.join(" > ");
      if (isUnique(candidate)) return candidate;
      cur = cur.parentElement;
      depth += 1;
    }
    return parts.join(" > ");
  }

  function stopPicker() {
    if (pickerCleanup) {
      pickerCleanup();
      pickerCleanup = null;
    }
  }

  function startPicker(pickType = "text") {
    stopPicker();
    if (window !== window.top) return;

    let wholeColumn = true;
    let hoveredEl = null;
    let rafId = 0;

    const host = document.createElement("div");
    host.setAttribute("data-lexrail-ui", "1");
    host.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:2147483647;";
    const sr = host.attachShadow({ mode: "open" });
    sr.innerHTML = `
      <style>
        .box {
          position: fixed; pointer-events: none;
          border: 2px solid ${pickType === "blur" ? "#f59e0b" : "#2f5bff"};
          background: ${pickType === "blur" ? "rgba(245,158,11,0.16)" : "rgba(47,91,255,0.16)"};
          box-sizing: border-box;
          display: none;
          border-radius: 2px;
        }
        .bar {
          position: fixed; top: 14px; left: 50%; transform: translateX(-50%);
          display: flex; align-items: center; gap: 10px; flex-wrap: nowrap;
          padding: 8px 12px;
          background: #050a24;
          border: 1px solid ${pickType === "blur" ? "#f59e0b" : "#2f5bff"};
          color: #e6ebff;
          font: 500 12px/1.3 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          box-shadow: 0 12px 32px rgba(0,0,0,0.45);
          pointer-events: auto;
          max-width: 92vw;
          border-radius: 4px;
        }
        .tag {
          font-weight: 700; color: ${pickType === "blur" ? "#fbbf24" : "#6f8fff"};
          white-space: nowrap;
        }
        .sel {
          font-family: ui-monospace, SFMono-Regular, monospace;
          font-size: 11px; color: #a3b3ea;
          max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
        }
        label {
          display: none; align-items: center; gap: 5px;
          color: #e6ebff; font-size: 11px; cursor: pointer; white-space: nowrap;
        }
        button {
          background: #e6ebff; color: #050a24; border: 0; border-radius: 3px;
          padding: 5px 10px; font: 600 11px/1 sans-serif; cursor: pointer; white-space: nowrap;
        }
        button:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }
        .toast {
          position: fixed; bottom: 52px; left: 50%; transform: translateX(-50%);
          padding: 7px 14px; background: #050a24; border: 1px solid #22c55e;
          color: #e6ebff; font: 600 12px/1.2 sans-serif; border-radius: 3px;
          display: none; pointer-events: none;
        }
      </style>
      <div class="box" id="box"></div>
      <div class="bar" id="bar">
        <span class="tag">${pickType === "blur" ? "Chọn ảnh / vùng cần làm mờ" : "Chọn vùng che chữ"}</span>
        <span class="sel" id="sel">Rê chuột vào phần tử trên trang…</span>
        <label id="colWrap"><input type="checkbox" id="colChk" checked /> Cả cột bảng</label>
        <button type="button" id="doneBtn">Xong (Esc)</button>
      </div>
      <div class="toast" id="toast"></div>
    `;
    document.documentElement.appendChild(host);

    const box = sr.getElementById("box");
    const selLabel = sr.getElementById("sel");
    const colWrap = sr.getElementById("colWrap");
    const colChk = sr.getElementById("colChk");
    const doneBtn = sr.getElementById("doneBtn");
    const toast = sr.getElementById("toast");
    let toastTimer = null;

    function showToast(msg) {
      toast.textContent = msg;
      toast.style.display = "block";
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        toast.style.display = "none";
      }, 1500);
    }

    function updatePreview() {
      rafId = 0;
      if (!hoveredEl || !(hoveredEl instanceof Element)) {
        box.style.display = "none";
        return;
      }
      const rect = hoveredEl.getBoundingClientRect();
      box.style.display = "block";
      box.style.top = `${rect.top}px`;
      box.style.left = `${rect.left}px`;
      box.style.width = `${rect.width}px`;
      box.style.height = `${rect.height}px`;

      const inCell = Boolean(hoveredEl.closest("td, th")) && pickType === "text";
      colWrap.style.display = inCell ? "inline-flex" : "none";
      const previewSel = buildElementSelector(hoveredEl, inCell && wholeColumn);
      selLabel.textContent = previewSel || hoveredEl.tagName.toLowerCase();
    }

    function onMove(e) {
      const target = e.target;
      if (!(target instanceof Element)) return;
      if (target === host || target.hasAttribute("data-lexrail-ui") || target.closest?.("[data-lexrail-ui]")) {
        return;
      }
      hoveredEl = target;
      if (!rafId) {
        rafId = requestAnimationFrame(updatePreview);
      }
    }

    async function onClick(e) {
      const path = e.composedPath ? e.composedPath() : [];
      if (path.includes(host)) return;
      const target = e.target;
      if (!(target instanceof Element)) return;
      if (target.hasAttribute("data-lexrail-ui") || target.closest?.("[data-lexrail-ui]")) return;

      e.preventDefault();
      e.stopPropagation();

      const inCell = Boolean(target.closest("td, th")) && pickType === "text";
      const selector = buildElementSelector(target, inCell && wholeColumn);
      if (!selector) return;

      const hostKey = location.hostname || location.origin;
      const store = await chrome.storage.local.get({ domains: {}, defaults: DEFAULT_STATE });
      const domains = store.domains || {};
      const existing = normalizeState({
        ...store.defaults,
        ...(domains[hostKey] || {}),
        mode: currentState.mode !== "off" ? currentState.mode : domains[hostKey]?.mode || "mask",
      });
      if (pickType === "blur") {
        if (!existing.blurSelectors.includes(selector)) {
          existing.blurSelectors.push(selector);
        }
      } else {
        if (!existing.textSelectors.includes(selector)) {
          existing.textSelectors.push(selector);
        }
        existing.scope = "regions";
      }
      const nextDomain = {
        ...(domains[hostKey] || {}),
        ...existing,
      };
      domains[hostKey] = nextDomain;
      await chrome.storage.local.set({ domains });
      await applyState(nextDomain);
      try {
        await chrome.runtime.sendMessage({ type: "SYNC_TAB_STATE", state: nextDomain });
      } catch {
        // Ignore if SW unavailable
      }
      showToast(pickType === "blur" ? "Đã lưu vùng làm mờ" : "Đã lưu vùng che chữ");
    }

    function onKeyDown(e) {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        stopPicker();
      }
    }

    colChk.addEventListener("change", () => {
      wholeColumn = colChk.checked;
      updatePreview();
    });
    doneBtn.addEventListener("click", () => stopPicker());
    document.addEventListener("mousemove", onMove, true);
    document.addEventListener("click", onClick, true);
    document.addEventListener("keydown", onKeyDown, true);

    pickerCleanup = () => {
      if (rafId) cancelAnimationFrame(rafId);
      if (toastTimer) clearTimeout(toastTimer);
      document.removeEventListener("mousemove", onMove, true);
      document.removeEventListener("click", onClick, true);
      document.removeEventListener("keydown", onKeyDown, true);
      host.remove();
    };
  }

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (!message || typeof message !== "object") return false;

    if (message.type === "PING") {
      sendResponse({ ok: true, state: currentState });
      return false;
    }
    if (message.type === "GET_STATE") {
      sendResponse({ ok: true, state: currentState });
      return false;
    }
    if (message.type === "APPLY_STATE") {
      (async () => {
        try {
          const res = await applyState(message.state);
          sendResponse(res);
        } catch (err) {
          sendResponse({ ok: false, error: String(err) });
        }
      })();
      return true;
    }
    if (message.type === "START_PICKER") {
      startPicker(message.pickType === "blur" ? "blur" : "text");
      sendResponse({ ok: true });
      return false;
    }
    if (message.type === "STOP_PICKER") {
      stopPicker();
      sendResponse({ ok: true });
      return false;
    }
    return false;
  });

  // Auto-Protect document_start bootstrap
  (async () => {
    try {
      const hostKey = location.hostname || location.origin;
      const { domains = {}, defaults = DEFAULT_STATE } = await chrome.storage.local.get([
        "domains",
        "defaults",
      ]);
      const cfg = domains[hostKey];
      if (cfg?.autoProtect && cfg.mode && cfg.mode !== "off") {
        const merged = normalizeState({ ...defaults, ...cfg });
        await applyState(merged);
        if (window === window.top) {
          try {
            await chrome.runtime.sendMessage({ type: "SYNC_TAB_STATE", state: merged });
          } catch {
            // Ignore
          }
        }
      }
    } catch {
      // Ignore on restricted frames
    }
  })();
})();
