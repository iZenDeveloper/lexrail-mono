#!/usr/bin/env python3
"""
Builds the 100% self-contained Dual-Layer Anti-AI Demo (`demo/index.html`):
  - Layer 1 (Anti-Vision / Screenshot AI): Lexrail Mono OpenType GSUB (Mask / Spoof / Highlight)
  - Layer 2 (Anti-DOM / Anti-ARIA AI): Per-session dynamic `cmap` PUA Cipher (anti-dom/lexrail-cipher.js)
Embeds gzip-compressed TrueType fonts (~38-40 KB each) decoded natively via DecompressionStream('gzip').
"""

import base64
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
CIPHER_JS = ROOT / "anti-dom" / "lexrail-cipher.js"
OUT_DEMO = ROOT / "demo" / "index.html"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Lexrail Fonts — Demo OpenType GSUB (5 họ chữ · 69 biến thể) + Làm nhiễu DOM</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%232563eb'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='sans-serif' font-size='18' font-weight='700' fill='white'%3EL%3C/text%3E%3C/svg%3E" />
  <style>
    :root {
      --bg: #f8fafc;
      --fg: #0f172a;
      --card: #ffffff;
      --muted: #475569;
      --border: #cbd5e1;
      --primary: #2563eb;
      --primary-fg: #ffffff;
      --code-bg: #f1f5f9;
      --ok-bg: #ecfdf5;
      --ok-fg: #047857;
      --ok-border: #6ee7b7;
      --warn-bg: #fef2f2;
      --warn-fg: #b91c1c;
      --warn-border: #fca5a5;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #0b1120;
        --fg: #e2e8f0;
        --card: #111827;
        --muted: #94a3b8;
        --border: #273449;
        --primary: #3b82f6;
        --primary-fg: #ffffff;
        --code-bg: #0f172a;
        --ok-bg: #052e16;
        --ok-fg: #6ee7b7;
        --ok-border: #065f46;
        --warn-bg: #450a0a;
        --warn-fg: #fca5a5;
        --warn-border: #7f1d1d;
      }
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 18px;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.5;
    }
    .container { max-width: 1080px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }
    header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 12px;
      padding-bottom: 14px; border-bottom: 1px solid var(--border);
    }
    h1 { margin: 0; font-size: 1.28rem; letter-spacing: -0.02em; }
    h2 { margin: 0; font-size: 0.92rem; }
    .title-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 6px; }
    .subtitle { margin: 0; font-size: 0.85rem; color: var(--muted); }

    .badge {
      display: inline-flex; align-items: center; gap: 4px;
      font-size: 0.72rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      padding: 2px 9px; border-radius: 999px; border: 1px solid var(--border);
      background: var(--card); color: var(--muted);
    }
    .badge.ok { background: var(--ok-bg); color: var(--ok-fg); border-color: var(--ok-border); font-weight: 600; }
    .badge.warn { background: var(--warn-bg); color: var(--warn-fg); border-color: var(--warn-border); font-weight: 600; }

    .dl-links { display: flex; flex-wrap: wrap; gap: 6px; }
    .dl-btn {
      font-size: 0.75rem; font-family: ui-monospace, monospace;
      padding: 6px 10px; border-radius: 6px; border: 1px solid var(--border);
      background: var(--card); color: var(--fg); cursor: pointer;
    }
    .dl-btn:hover { border-color: var(--primary); }

    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 15px; display: flex; flex-direction: column; gap: 13px;
    }

    .layer-row {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    }
    .layer-label {
      font-size: 0.76rem; font-weight: 600; color: var(--muted);
      text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px;
    }
    .btn-group { display: flex; flex-wrap: wrap; gap: 6px; }
    button {
      cursor: pointer; font-family: inherit; font-size: 0.8rem; font-weight: 500;
      padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border);
      background: var(--bg); color: var(--fg); transition: border-color 0.15s, background 0.15s;
    }
    button:hover:not(:disabled) { border-color: var(--primary); }
    button:disabled { opacity: 0.42; cursor: not-allowed; }
    button.active { background: var(--primary); color: var(--primary-fg); border-color: var(--primary); }
    button.ok-active { background: var(--ok-fg); color: #ffffff; border-color: var(--ok-fg); }
    button:focus-visible, textarea:focus-visible, input:focus-visible {
      outline: 2px solid var(--primary); outline-offset: 2px;
    }

    .divider { border: 0; border-top: 1px solid var(--border); margin: 0; }

    .meta-bar {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
      font-size: 0.8rem; color: var(--muted);
    }
    code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      background: var(--code-bg); padding: 2px 6px; border-radius: 4px; color: var(--fg);
      font-size: 0.78rem;
    }

    .chips { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; font-size: 0.78rem; color: var(--muted); }
    .chips button { font-size: 0.74rem; padding: 4px 9px; font-weight: 400; }

    .editor-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    .editor-grid.single { grid-template-columns: 1fr; }
    @media (max-width: 820px) { .editor-grid { grid-template-columns: 1fr; } }

    .col { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
    .col-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px; font-size: 0.78rem; }
    .link-btn {
      background: none; border: none; padding: 0; color: var(--muted);
      text-decoration: underline; font-size: 0.78rem;
    }
    .link-btn:hover { color: var(--fg); }

    textarea, .protected-box, .dom-dump {
      width: 100%; min-height: 210px; padding: 14px; border-radius: 8px;
      border: 1px solid var(--border); background: var(--bg); color: var(--fg);
      line-height: 1.75; white-space: pre-wrap; word-break: break-word;
      overflow-wrap: anywhere;
    }
    textarea {
      resize: vertical; font-size: 15px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
    .protected-box {
      font-size: 17px;
      -webkit-font-smoothing: antialiased;
      border-width: 1.5px;
      border-color: var(--primary);
    }
    .protected-box.anti-dom-on {
      border-color: var(--ok-fg);
    }

    /* OpenType GSUB activation (explicit "calt" 1 + letter-spacing: 0 for Chrome & iOS WebKit) */
    .shaping-on {
      font-variant-ligatures: contextual common-ligatures;
      font-feature-settings: "calt" 1;
      letter-spacing: 0;
      text-rendering: optimizeLegibility;
    }
    .shaping-off {
      font-variant-ligatures: none;
      font-feature-settings: "calt" 0;
      text-rendering: auto;
    }

    /* AI Agent Attack Inspector */
    .inspector-card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 15px; display: flex; flex-direction: column; gap: 10px;
    }
    .dom-dump {
      min-height: 110px; max-height: 220px; overflow: auto;
      font-size: 0.78rem; line-height: 1.6;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      color: var(--muted);
    }
    .leak-grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 8px;
    }
    .stat-box {
      background: var(--bg); border: 1px solid var(--border); border-radius: 8px;
      padding: 8px 10px; font-size: 0.76rem;
    }
    .stat-box .k { color: var(--muted); display: block; margin-bottom: 2px; }
    .stat-box .v { font-family: ui-monospace, monospace; font-weight: 600; font-size: 0.85rem; }

    .guide ul { margin: 0; padding-left: 20px; font-size: 0.8rem; color: var(--muted); }
    .guide li { margin-bottom: 4px; }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <div class="title-row">
          <h1>Lexrail — Demo OpenType GSUB (5 họ chữ · 69 biến thể)</h1>
          <span id="font-status" class="badge">Đang khởi tạo font...</span>
          <span id="key-badge" class="badge">🔑 Khóa phiên: ...</span>
        </div>
        <p class="subtitle">
          <strong>5 họ chữ OpenType GSUB:</strong> <code>Lexrail Sans</code> (Inter), <code>Lexrail Viet</code> (Be Vietnam Pro), <code>Lexrail Serif</code> (Lora), <code>Lexrail Code</code> (JetBrains Mono), <code>Lexrail Mono</code> (Liberation) — hỗ trợ <strong>Regular · Medium · SemiBold · Bold · Italic</strong>.
          <strong>Tầng 2 (PUA Obfuscation):</strong> xáo trộn bảng <code>cmap</code> theo phiên <em>(không phải mã hóa mật mã — không đưa dữ liệu thật lên client)</em>.
          <span style="display:inline-flex;gap:8px;margin-left:6px;">
            <a href="../challenge.html" style="color:var(--primary);text-decoration:none;font-weight:500;">Thử thách Level 2 →</a>
            <a href="../crm.html" style="color:var(--primary);text-decoration:none;font-weight:500;">Demo CRM →</a>
            <a href="https://github.com/izendeveloper/lexrail-mono" target="_blank" rel="noopener noreferrer" style="color:var(--muted);text-decoration:none;">GitHub ↗</a>
          </span>
        </p>
      </div>
      <div class="dl-links">
        <button type="button" id="dl-mask" class="dl-btn">⬇ LexrailSans-Mask.ttf</button>
        <button type="button" id="dl-spoof" class="dl-btn">⬇ LexrailSans-Spoof.ttf</button>
        <button type="button" id="dl-default" class="dl-btn">⬇ LexrailSans.ttf</button>
      </div>
    </header>

    <!-- Typeface, Weight & Dual-Layer Controls -->
    <section class="card">
      <div class="layer-row">
        <div>
          <div class="layer-label">Kiểu chữ (5 họ chữ OpenType GSUB · 100% tiếng Việt NFC)</div>
          <div class="btn-group" role="group" aria-label="Chọn kiểu chữ Lexrail">
            <button type="button" data-family="sans" class="fam-btn active" aria-pressed="true">Lexrail Sans (Inter)</button>
            <button type="button" data-family="viet" class="fam-btn" aria-pressed="false">Lexrail Viet (Be Vietnam)</button>
            <button type="button" data-family="serif" class="fam-btn" aria-pressed="false">Lexrail Serif (Lora)</button>
            <button type="button" data-family="code" class="fam-btn" aria-pressed="false">Lexrail Code (JetBrains)</button>
            <button type="button" data-family="mono" class="fam-btn" aria-pressed="false">Lexrail Mono (Liberation)</button>
          </div>
        </div>

        <div>
          <div class="layer-label">Độ đậm &amp; Kiểu nét (Weight / Style)</div>
          <div class="btn-group" role="group" aria-label="Chọn độ đậm và kiểu nét">
            <button type="button" data-style="regular" class="sty-btn active" aria-pressed="true">Regular (400)</button>
            <button type="button" data-style="medium" class="sty-btn" aria-pressed="false">Medium (500)</button>
            <button type="button" data-style="semibold" class="sty-btn" aria-pressed="false">SemiBold (600)</button>
            <button type="button" data-style="bold" class="sty-btn" aria-pressed="false">Bold (700)</button>
            <button type="button" data-style="italic" class="sty-btn" aria-pressed="false">Italic</button>
          </div>
        </div>
      </div>

      <hr class="divider" />

      <div class="layer-row">
        <div>
          <div class="layer-label">Tầng 1 · Che / Đánh lạc hướng thị giác (OpenType GSUB)</div>
          <div class="btn-group" role="group" aria-label="Chế độ hiển thị Lexrail">
            <button type="button" data-visual="mask" class="vis-btn active">Mask (Che ████)</button>
            <button type="button" data-visual="spoof" class="vis-btn">Spoof (Giả mạo VN)</button>
            <button type="button" data-visual="highlight" class="vis-btn">Highlight (Gạch chân)</button>
            <button type="button" data-visual="plain" class="vis-btn">Hiện chữ bình thường</button>
          </div>
        </div>

        <div>
          <div class="layer-label">Tầng 2 · Gây nhiễu bot đọc DOM &amp; ARIA đơn giản</div>
          <div class="btn-group" role="group" aria-label="Chế độ làm nhiễu DOM">
            <button type="button" id="btn-antidom" class="ok-active">🛡️ Làm nhiễu DOM (PUA): BẬT</button>
            <button type="button" id="btn-rotate">🔄 Xoay khóa phiên</button>
            <button type="button" id="btn-lock-input">🔒 Ẩn ô gõ thử</button>
          </div>
        </div>
      </div>

      <hr class="divider" />

      <div class="meta-bar">
        <div class="chips" id="chips-wrap">
          <span>Chèn nhanh:</span>
          <div id="chip-bar" style="display: contents;"></div>
        </div>
        <label style="display: flex; align-items: center; gap: 8px;">
          Cỡ chữ
          <input id="size-slider" type="range" min="14" max="24" value="17" />
          <span id="size-readout" style="font-family: ui-monospace, monospace; color: var(--fg);">17px</span>
        </label>
      </div>

      <div id="editor-grid" class="editor-grid">
        <!-- Input Sandbox Column (can be hidden to inspect protected DOM view cleanly) -->
        <div id="input-col" class="col">
          <div class="col-head">
            <label for="input-box"><strong>1. Ô nhập thử (Gõ tiếng Việt tự do)</strong></label>
            <button type="button" id="clear-btn" class="link-btn">Xóa sạch</button>
          </div>
          <textarea id="input-box" rows="8" spellcheck="false" placeholder="Gõ họ tên, SĐT, CCCD, email, biển số xe..."></textarea>
        </div>

        <!-- Protected Output Column -->
        <div class="col">
          <div class="col-head">
            <span id="protected-title"><strong>2. Khung Hiển Thị Lexrail Mono</strong></span>
            <span id="protected-mode-badge" class="badge ok">Vision: Mask · DOM: PUA Obfuscation</span>
          </div>
          <div id="protected-view" class="protected-box anti-dom-on shaping-on" aria-hidden="true"></div>
        </div>
      </div>
    </section>

    <!-- Live Naive DOM Bot Simulator -->
    <section class="inspector-card">
      <div class="col-head">
        <h2>🤖 Giả lập bot đọc DOM &amp; ARIA đơn giản (Từ khung số 2)</h2>
        <span id="leak-badge" class="badge ok">🛡️ 0 ký tự gốc trong innerText &amp; ARIA</span>
      </div>

      <div class="leak-grid">
        <div class="stat-box">
          <span class="k">Ký tự gốc đọc trực tiếp từ DOM</span>
          <span id="stat-plain" class="v">0 / 0</span>
        </div>
        <div class="stat-box">
          <span class="k">PII trích xuất thẳng từ innerText</span>
          <span id="stat-pii" class="v">0 mục</span>
        </div>
        <div class="stat-box">
          <span class="k">Accessibility Tree (ARIA)</span>
          <span id="stat-aria" class="v">aria-hidden="true"</span>
        </div>
        <div class="stat-box">
          <span class="k">Copy-Paste từ khung số 2</span>
          <span id="stat-copy" class="v">Chỉ ra mã PUA</span>
        </div>
      </div>

      <div class="col">
        <div class="col-head">
          <span style="color: var(--muted);">Kết quả thực tế khi bot chạy <code>protectedView.innerText</code>:</span>
          <button type="button" id="btn-hex-toggle" class="link-btn">Xem mã điểm Unicode (U+E0xx)</button>
        </div>
        <div id="dom-dump" class="dom-dump"></div>
      </div>
    </section>

    <section class="card guide">
      <h2>Cách kiểm chứng &amp; lưu ý giới hạn bảo mật</h2>
      <ul>
        <li><strong>Thử bôi đen &amp; Copy ở khung số 2:</strong> Dán ra ngoài sẽ chỉ ra mã PUA (bấm <strong>Xoay khóa phiên</strong> để đổi bảng mã PUA tức thời).</li>
        <li><strong>Tắt “Làm nhiễu DOM (PUA)” để so sánh:</strong> Khung giả lập bot bên dưới sẽ lập tức đọc trọn bộ văn bản gốc từ <code>innerText</code>.</li>
        <li><strong>Giới hạn quan trọng:</strong> Làm nhiễu PUA <code>cmap</code> chỉ chặn được bot đọc DOM/ARIA đơn giản. Vì tệp font được tải về trình duyệt, kẻ tấn công có chủ đích vẫn có thể đối chiếu đường nét glyph (<code>glyf</code>) để dịch ngược bảng PUA — <strong>tuyệt đối không đưa dữ liệu thật nhạy cảm lên client mà kỳ vọng PUA sẽ bảo mật được</strong>.</li>
      </ul>
    </section>
  </div>

  <script type="module">
    // --- Embedded Lexrail Cipher engine (anti-dom/lexrail-cipher.js) ---
    @@LEXRAIL_CIPHER_JS@@

    // --- Embedded gzipped Lexrail Regular TTF binaries (5 families x 3 variants) ---
    // Non-Regular styles (Medium, SemiBold, Bold, Italic) are fetched lazily from ../dist/ and cached.
    const STYLE_META = {
      regular:  { tag: "",         label: "Regular",  badge: "Regular" },
      medium:   { tag: "Medium",   label: "Medium",   badge: "Medium" },
      semibold: { tag: "SemiBold", label: "SemiBold", badge: "SemiBold" },
      bold:     { tag: "Bold",     label: "Bold",     badge: "Bold" },
      italic:   { tag: "Italic",   label: "Italic",   badge: "Italic" },
    };

    const FONT_BUNDLES = {
      sans: {
        label: "Lexrail Sans",
        fallback: "sans-serif",
        prefix: "LexrailSans",
        styles: ["regular", "medium", "semibold", "bold", "italic"],
        mask: "@@SANS_MASK_GZ_B64@@",
        spoof: "@@SANS_SPOOF_GZ_B64@@",
        default: "@@SANS_DEFAULT_GZ_B64@@",
      },
      viet: {
        label: "Lexrail Viet",
        fallback: "sans-serif",
        prefix: "LexrailViet",
        styles: ["regular", "medium", "semibold", "bold", "italic"],
        mask: "@@VIET_MASK_GZ_B64@@",
        spoof: "@@VIET_SPOOF_GZ_B64@@",
        default: "@@VIET_DEFAULT_GZ_B64@@",
      },
      serif: {
        label: "Lexrail Serif",
        fallback: "Georgia, serif",
        prefix: "LexrailSerif",
        styles: ["regular", "medium", "semibold", "bold", "italic"],
        mask: "@@SERIF_MASK_GZ_B64@@",
        spoof: "@@SERIF_SPOOF_GZ_B64@@",
        default: "@@SERIF_DEFAULT_GZ_B64@@",
      },
      code: {
        label: "Lexrail Code",
        fallback: "monospace",
        prefix: "LexrailCode",
        styles: ["regular", "medium", "semibold", "bold", "italic"],
        mask: "@@CODE_MASK_GZ_B64@@",
        spoof: "@@CODE_SPOOF_GZ_B64@@",
        default: "@@CODE_DEFAULT_GZ_B64@@",
      },
      mono: {
        label: "Lexrail Mono",
        fallback: "monospace",
        prefix: "LexrailMono",
        styles: ["regular", "bold", "italic"],
        mask: "@@MONO_MASK_GZ_B64@@",
        spoof: "@@MONO_SPOOF_GZ_B64@@",
        default: "@@MONO_DEFAULT_GZ_B64@@",
      },
    };

    const DEFAULT_TEXT = [
      "Gặp anh Nguyễn\u00A0Trãi tại đường\u00A0Nguyễn\u00A0Trãi, TP.\u00A0Hồ\u00A0Chí\u00A0Minh.",
      "Khách hàng Nguyễn\u00A0Thị\u00A0Thu\u00A0Hà & Nguyễn\u00A0Thị\u00A0Như\u00A0Ý.",
      "SĐT: 0987.654.321 | Email: ha.ntt@congty.vn.",
      "CCCD: 079094012839 | Hóa\u00A0đơn\u00A0số\u00A0079094012839.",
      "STK\u00A0VCB\u00A00011001234567 | Thẻ 9704-2209-1234-5678.",
      "Đơn hàng: 0987.654.321 | Mã\u00A0đơn:\u00A0079094012839.",
      "Xe 29A-123.45 của Phạm\u00A0Hoàng\u00A0Gia\u00A0Bảo (gần trường\u00A0THPT\u00A0Lê\u00A0Quý\u00A0Đôn)."
    ].join("\n");

    const CHIPS = [
      { label: "+ Họ tên & Ý", text: "Khách hàng Trần\u00A0Quang\u00A0Huy và Nguyễn\u00A0Thị\u00A0Như\u00A0Ý." },
      { label: "+ HOA / Không dấu / Họ hiếm", text: "NGUYỄN\u00A0MINH\u00A0ĐỨC | Nguyen\u00A0Minh\u00A0Duc | Tôn\u00A0Thất\u00A0Tùng | Trần\u00A0Hải\u00A0Phòng." },
      { label: "+ CCCD khoảng trắng & Chủ CH", text: "CCCD: 079\u00A0094\u00A0012\u00A0839 | Chủ\u00A0cửa\u00A0hàng\u00A0Lê\u00A0Thị\u00A0Hoa (tại cửa\u00A0hàng\u00A0Lê\u00A0Thị\u00A0Hoa)." },
      { label: "+ SĐT & Đơn hàng", text: "Đơn hàng: 0987.654.321 | +84 912-345-678." },
      { label: "+ CCCD vs Hóa đơn số", text: "CCCD 079094012839 | Hóa\u00A0đơn\u00A0số\u00A0079094012839." },
      { label: "+ STK & Thẻ", text: "STK\u00A0VCB\u00A00011001234567 | Thẻ 4532 8190 4421 7638." },
      { label: "+ Email & Xe", text: "Email duc.nm@fpt.vn | Xe 30K-456.78." },
      { label: "+ Bẫy địa danh/tổ chức", text: "Bệnh\u00A0Viện\u00A0Nguyễn\u00A0Tri\u00A0Phương, TP.\u00A0Hồ\u00A0Chí\u00A0Minh." },
      { label: "Khôi phục mẫu", reset: true }
    ];

    // Private in-memory Closure Vault
    let vaultText = DEFAULT_TEXT;
    let activeFamily = "sans";      // sans | viet | serif | code | mono
    let activeStyle = "regular";    // regular | medium | semibold | bold | italic
    let visualMode = "mask";        // mask | spoof | highlight | plain
    let antiDomEnabled = true;
    let pageLocked = false;
    let showUnicodeHex = false;

    const bundleCache = {};         // `${fam}:${style}` -> { raw: { mask, spoof, default }, baseCmap, plainNames }
    let sessionKey = null;
    let cipherGen = 0;
    let loadSeq = 0;
    let activeCipherFaces = [];

    const fontStatus = document.getElementById("font-status");
    const keyBadge = document.getElementById("key-badge");
    const inputCol = document.getElementById("input-col");
    const inputBox = document.getElementById("input-box");
    const editorGrid = document.getElementById("editor-grid");
    const protectedTitle = document.getElementById("protected-title");
    const protectedView = document.getElementById("protected-view");
    const protectedBadge = document.getElementById("protected-mode-badge");
    const domDump = document.getElementById("dom-dump");
    const leakBadge = document.getElementById("leak-badge");
    const statPlain = document.getElementById("stat-plain");
    const statPii = document.getElementById("stat-pii");
    const statAria = document.getElementById("stat-aria");
    const statCopy = document.getElementById("stat-copy");
    const btnAntiDom = document.getElementById("btn-antidom");
    const btnRotate = document.getElementById("btn-rotate");
    const btnLock = document.getElementById("btn-lock-input");
    const btnHexToggle = document.getElementById("btn-hex-toggle");
    const chipsWrap = document.getElementById("chips-wrap");
    const dlMask = document.getElementById("dl-mask");
    const dlSpoof = document.getElementById("dl-spoof");
    const dlDefault = document.getElementById("dl-default");
    const famBtns = [...document.querySelectorAll(".fam-btn")];
    const styBtns = [...document.querySelectorAll(".sty-btn")];
    const visBtns = [...document.querySelectorAll(".vis-btn")];

    function fontFileName(famKey, variant, styleKey) {
      const meta = FONT_BUNDLES[famKey];
      const varSuffix = variant === "default" ? "" : `-${variant[0].toUpperCase()}${variant.slice(1)}`;
      const tag = STYLE_META[styleKey].tag;
      const stySuffix = tag ? `-${tag}` : "";
      return `${meta.prefix}${varSuffix}${stySuffix}.ttf`;
    }

    async function gunzipBase64(b64) {
      const bin = atob(b64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const ds = new DecompressionStream("gzip");
      const stream = new Blob([bytes]).stream().pipeThrough(ds);
      const buf = await new Response(stream).arrayBuffer();
      return new Uint8Array(buf);
    }

    async function fetchDistTtf(filename) {
      const res = await fetch(`../dist/${filename}`);
      if (!res.ok) throw new Error(`HTTP ${res.status} (${filename})`);
      return new Uint8Array(await res.arrayBuffer());
    }

    async function registerFont(family, bytes) {
      const ff = new FontFace(family, bytes);
      await ff.load();
      document.fonts.add(ff);
      return ff;
    }

    async function ensureBundleLoaded(famKey, styleKey) {
      const key = `${famKey}:${styleKey}`;
      if (bundleCache[key]) return bundleCache[key];
      const meta = FONT_BUNDLES[famKey];
      const st = STYLE_META[styleKey];
      fontStatus.textContent = `Đang nạp ${meta.label} ${st.label}...`;
      fontStatus.className = "badge";

      let mask, spoof, def;
      if (styleKey === "regular") {
        [mask, spoof, def] = await Promise.all([
          gunzipBase64(meta.mask),
          gunzipBase64(meta.spoof),
          gunzipBase64(meta.default),
        ]);
      } else {
        [mask, spoof, def] = await Promise.all([
          fetchDistTtf(fontFileName(famKey, "mask", styleKey)),
          fetchDistTtf(fontFileName(famKey, "spoof", styleKey)),
          fetchDistTtf(fontFileName(famKey, "default", styleKey)),
        ]);
      }

      const plainNames = {
        mask: `LexrailPlain_${famKey}_${styleKey}_Mask`,
        spoof: `LexrailPlain_${famKey}_${styleKey}_Spoof`,
        default: `LexrailPlain_${famKey}_${styleKey}_Default`,
      };
      const baseCmap = extractCmapFormat4(mask);
      await Promise.all([
        registerFont(plainNames.mask, mask),
        registerFont(plainNames.spoof, spoof),
        registerFont(plainNames.default, def),
      ]);
      bundleCache[key] = { raw: { mask, spoof, default: def }, baseCmap, plainNames };
      return bundleCache[key];
    }

    function syncStyleButtons() {
      const supported = FONT_BUNDLES[activeFamily].styles;
      if (!supported.includes(activeStyle)) {
        activeStyle = "regular";
      }
      styBtns.forEach((btn) => {
        const s = btn.dataset.style;
        const ok = supported.includes(s);
        btn.disabled = !ok;
        const isAct = s === activeStyle;
        btn.classList.toggle("active", isAct);
        btn.setAttribute("aria-pressed", isAct ? "true" : "false");
      });
    }

    function updateDownloadLabels() {
      const meta = FONT_BUNDLES[activeFamily];
      const st = STYLE_META[activeStyle];
      dlMask.textContent = `⬇ ${fontFileName(activeFamily, "mask", activeStyle)}`;
      dlSpoof.textContent = `⬇ ${fontFileName(activeFamily, "spoof", activeStyle)}`;
      dlDefault.textContent = `⬇ ${fontFileName(activeFamily, "default", activeStyle)}`;
      protectedTitle.innerHTML = `<strong>2. Khung Hiển Thị ${meta.label} ${st.label}</strong>`;
    }

    async function rotateSessionKey() {
      const entry = bundleCache[`${activeFamily}:${activeStyle}`];
      if (!entry) return;
      const t0 = performance.now();
      sessionKey = createSessionKey(entry.baseCmap);
      cipherGen += 1;

      const nextMask = `LexrailCipherMask_${cipherGen}`;
      const nextSpoof = `LexrailCipherSpoof_${cipherGen}`;
      const nextDefault = `LexrailCipherDefault_${cipherGen}`;

      const newFaces = await Promise.all([
        registerFont(nextMask, buildCipherFontBytes(entry.raw.mask, sessionKey)),
        registerFont(nextSpoof, buildCipherFontBytes(entry.raw.spoof, sessionKey)),
        registerFont(nextDefault, buildCipherFontBytes(entry.raw.default, sessionKey)),
      ]);

      for (const old of activeCipherFaces) document.fonts.delete(old);
      activeCipherFaces = newFaces;

      const dt = (performance.now() - t0).toFixed(1);
      keyBadge.textContent = `🔑 Khóa phiên: #${sessionKey.fingerprint} (${dt} ms)`;
      keyBadge.className = "badge ok";
      renderProtected();
    }

    async function loadActiveFont() {
      const seq = ++loadSeq;
      syncStyleButtons();
      famBtns.forEach((x) => {
        const isAct = x.dataset.family === activeFamily;
        x.classList.toggle("active", isAct);
        x.setAttribute("aria-pressed", isAct ? "true" : "false");
      });
      updateDownloadLabels();
      try {
        await ensureBundleLoaded(activeFamily, activeStyle);
        if (seq !== loadSeq) return;
        const meta = FONT_BUNDLES[activeFamily];
        const st = STYLE_META[activeStyle];
        fontStatus.textContent = `✓ Đã nạp ${meta.label} ${st.label}`;
        fontStatus.className = "badge ok";
        await rotateSessionKey();
      } catch (err) {
        if (seq !== loadSeq) return;
        if (activeStyle !== "regular") {
          fontStatus.textContent = "⚠ Mở qua HTTP/GitHub Pages để tải các trọng số ngoài Regular — tạm dùng Regular";
          fontStatus.className = "badge warn";
          activeStyle = "regular";
          syncStyleButtons();
          updateDownloadLabels();
          await ensureBundleLoaded(activeFamily, "regular");
          await rotateSessionKey();
          return;
        }
        fontStatus.textContent = "⚠ Lỗi nạp font: " + err.message;
        fontStatus.className = "badge warn";
        renderProtected();
      }
    }

    function detectLeakedPii(domText) {
      const patterns = [
        /(?:\+84|0)(?:3|5|7|8|9)\d(?:[.\-\s]?\d){7,8}/g,
        /\(02[48]\)\s?\d{4}[.\-\s]?\d{4}/g,
        /\b0\d{2}[0-5]\d{8}\b/g,
        /\b[\w.%+-]+@[\w.-]+\.[a-z]{2,}\b/gi,
        /\b(?:9704|4\d{3}|5[1-5]\d{2})(?:[\s-]?\d{4}){3}\b/g,
        /\b[1-9]\d[A-Z]\d?-\d{3}\.?\d{2}\b/g,
      ];
      let hits = 0;
      for (const re of patterns) {
        const m = domText.match(re);
        if (m) hits += m.length;
      }
      return hits;
    }

    function toUnicodePoints(str) {
      const parts = [];
      for (let i = 0; i < str.length; i++) {
        const cp = str.charCodeAt(i);
        if (cp === 0x0A) parts.push("\\n");
        else if (cp === 0x20) parts.push(" ");
        else parts.push("U+" + cp.toString(16).toUpperCase().padStart(4, "0"));
      }
      return parts.join(" ");
    }

    function applyProtectedFont() {
      const meta = FONT_BUNDLES[activeFamily];
      const entry = bundleCache[`${activeFamily}:${activeStyle}`];
      const useCipher = antiDomEnabled && sessionKey && cipherGen > 0;
      const g = cipherGen;
      let fam;
      let shaping = true;
      if (visualMode === "mask") {
        fam = useCipher ? `"LexrailCipherMask_${g}", ${meta.fallback}` : `"${entry?.plainNames?.mask || meta.label}", ${meta.fallback}`;
      } else if (visualMode === "spoof") {
        fam = useCipher ? `"LexrailCipherSpoof_${g}", ${meta.fallback}` : `"${entry?.plainNames?.spoof || meta.label}", ${meta.fallback}`;
      } else if (visualMode === "highlight") {
        fam = useCipher ? `"LexrailCipherDefault_${g}", ${meta.fallback}` : `"${entry?.plainNames?.default || meta.label}", ${meta.fallback}`;
      } else {
        fam = useCipher ? `"LexrailCipherDefault_${g}", ${meta.fallback}` : `"${entry?.plainNames?.default || meta.label}", ${meta.fallback}`;
        shaping = false;
      }
      protectedView.style.fontFamily = fam;
      protectedView.style.fontWeight = "400";
      protectedView.style.fontStyle = "normal";
      protectedView.classList.toggle("shaping-on", shaping);
      protectedView.classList.toggle("shaping-off", !shaping);
      protectedView.classList.toggle("anti-dom-on", antiDomEnabled);
      protectedView.setAttribute("aria-hidden", antiDomEnabled ? "true" : "false");
    }

    function renderProtected() {
      applyProtectedFont();
      const meta = FONT_BUNDLES[activeFamily];
      const st = STYLE_META[activeStyle];
      const domString = (antiDomEnabled && sessionKey) ? sessionKey.encode(vaultText) : vaultText;
      protectedView.textContent = domString;

      const visLabels = { mask: "Mask", spoof: "Spoof", highlight: "Highlight", plain: "Chữ thường" };
      protectedBadge.textContent = `${meta.label} ${st.badge} · ${visLabels[visualMode]} · DOM: ${antiDomEnabled ? "PUA Cipher" : "Plaintext"}`;
      protectedBadge.className = "badge " + (antiDomEnabled ? "ok" : "warn");

      // Simulate a naive Browser AI Agent inspecting protectedView.innerText
      const harvested = protectedView.innerText;
      const nonWsTotal = vaultText.replace(/\s/g, "").length;
      const leakedPlainChars = harvested.replace(/[\uE000-\uF8FF\s]/g, "").length;
      const leakedPii = detectLeakedPii(harvested);

      statPlain.textContent = `${leakedPlainChars} / ${nonWsTotal} ký tự`;
      statPii.textContent = `${leakedPii} mục PII`;
      statAria.textContent = antiDomEnabled ? 'aria-hidden="true" (ẩn khỏi ARIA)' : "Lộ toàn bộ text node";
      statCopy.textContent = antiDomEnabled ? "Chỉ ra mã PUA rác" : "Copy ra nguyên văn PII";

      if (antiDomEnabled && leakedPlainChars === 0 && leakedPii === 0) {
        leakBadge.textContent = "🛡️ 0 ký tự gốc trong innerText & ARIA (đã làm nhiễu PUA)";
        leakBadge.className = "badge ok";
      } else {
        leakBadge.textContent = `⚠️ Bot đọc trực tiếp được ${leakedPlainChars} ký tự gốc & ${leakedPii} mục PII`;
        leakBadge.className = "badge warn";
      }

      domDump.textContent = showUnicodeHex ? toUnicodePoints(harvested) : harvested;
    }

    // Typeface & Weight/Style Selector Buttons
    famBtns.forEach((b) => {
      b.addEventListener("click", () => {
        activeFamily = b.dataset.family;
        loadActiveFont();
      });
    });

    styBtns.forEach((b) => {
      b.addEventListener("click", () => {
        if (b.disabled) return;
        activeStyle = b.dataset.style;
        loadActiveFont();
      });
    });

    // Visual Layer Buttons
    visBtns.forEach((b) => {
      b.addEventListener("click", () => {
        visualMode = b.dataset.visual;
        visBtns.forEach((x) => x.classList.toggle("active", x === b));
        renderProtected();
      });
    });

    // Anti-DOM Toggle
    btnAntiDom.addEventListener("click", () => {
      antiDomEnabled = !antiDomEnabled;
      btnAntiDom.textContent = antiDomEnabled ? "🛡️ Làm nhiễu DOM (PUA): BẬT" : "⚠️ Làm nhiễu DOM (PUA): TẮT";
      btnAntiDom.className = antiDomEnabled ? "ok-active" : "";
      renderProtected();
    });

    // Rotate Session Key
    btnRotate.addEventListener("click", () => rotateSessionKey());

    // Hide input textarea to test DOM inspection cleanly
    btnLock.addEventListener("click", () => {
      pageLocked = !pageLocked;
      if (pageLocked) {
        vaultText = inputBox.value;
        inputBox.value = "";
        inputCol.classList.add("hidden");
        chipsWrap.classList.add("hidden");
        editorGrid.classList.add("single");
        btnLock.textContent = "✏️ Mở lại ô gõ";
        btnLock.className = "ok-active";
      } else {
        inputBox.value = vaultText;
        inputCol.classList.remove("hidden");
        chipsWrap.classList.remove("hidden");
        editorGrid.classList.remove("single");
        btnLock.textContent = "🔒 Ẩn ô gõ thử";
        btnLock.className = "";
        inputBox.focus();
      }
      renderProtected();
    });

    // Hex toggle in AI Inspector
    btnHexToggle.addEventListener("click", () => {
      showUnicodeHex = !showUnicodeHex;
      btnHexToggle.textContent = showUnicodeHex ? "Xem chuỗi ký tự thô (innerText)" : "Xem mã điểm Unicode (U+E0xx)";
      renderProtected();
    });

    // Quick insert chips
    const chipBar = document.getElementById("chip-bar");
    for (const c of CHIPS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = c.label;
      btn.addEventListener("click", () => {
        if (c.reset) {
          vaultText = DEFAULT_TEXT;
        } else {
          const sep = vaultText && !vaultText.endsWith("\n") && !vaultText.endsWith(" ") ? "\n" : "";
          vaultText += sep + c.text;
        }
        if (!pageLocked) inputBox.value = vaultText;
        renderProtected();
      });
      chipBar.appendChild(btn);
    }

    document.getElementById("clear-btn").addEventListener("click", () => {
      vaultText = "";
      inputBox.value = "";
      renderProtected();
      inputBox.focus();
    });

    inputBox.addEventListener("input", () => {
      vaultText = inputBox.value;
      renderProtected();
    });

    const slider = document.getElementById("size-slider");
    const sizeOut = document.getElementById("size-readout");
    slider.addEventListener("input", () => {
      protectedView.style.fontSize = slider.value + "px";
      sizeOut.textContent = slider.value + "px";
    });

    function downloadBytes(bytes, filename) {
      if (!bytes) return;
      const blob = new Blob([bytes], { type: "font/ttf" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    dlMask.addEventListener("click", () => {
      const entry = bundleCache[`${activeFamily}:${activeStyle}`];
      downloadBytes(entry?.raw?.mask, fontFileName(activeFamily, "mask", activeStyle));
    });
    dlSpoof.addEventListener("click", () => {
      const entry = bundleCache[`${activeFamily}:${activeStyle}`];
      downloadBytes(entry?.raw?.spoof, fontFileName(activeFamily, "spoof", activeStyle));
    });
    dlDefault.addEventListener("click", () => {
      const entry = bundleCache[`${activeFamily}:${activeStyle}`];
      downloadBytes(entry?.raw?.default, fontFileName(activeFamily, "default", activeStyle));
    });

    // Initialize with Lexrail Sans Regular
    inputBox.value = vaultText;
    loadActiveFont();
  </script>
</body>
</html>
"""


def main():
    cipher_src = CIPHER_JS.read_text(encoding="utf-8")
    # Strip `export ` keywords so the module code runs cleanly inline inside <script type="module">
    cipher_inline = cipher_src.replace("export function ", "function ")

    def gz_b64(fname):
        raw = (DIST / fname).read_bytes()
        return base64.b64encode(gzip.compress(raw, compresslevel=9)).decode("ascii")

    html = (
        TEMPLATE
        .replace("@@LEXRAIL_CIPHER_JS@@", cipher_inline)
        .replace("@@SANS_MASK_GZ_B64@@", gz_b64("LexrailSans-Mask.ttf"))
        .replace("@@SANS_SPOOF_GZ_B64@@", gz_b64("LexrailSans-Spoof.ttf"))
        .replace("@@SANS_DEFAULT_GZ_B64@@", gz_b64("LexrailSans.ttf"))
        .replace("@@VIET_MASK_GZ_B64@@", gz_b64("LexrailViet-Mask.ttf"))
        .replace("@@VIET_SPOOF_GZ_B64@@", gz_b64("LexrailViet-Spoof.ttf"))
        .replace("@@VIET_DEFAULT_GZ_B64@@", gz_b64("LexrailViet.ttf"))
        .replace("@@SERIF_MASK_GZ_B64@@", gz_b64("LexrailSerif-Mask.ttf"))
        .replace("@@SERIF_SPOOF_GZ_B64@@", gz_b64("LexrailSerif-Spoof.ttf"))
        .replace("@@SERIF_DEFAULT_GZ_B64@@", gz_b64("LexrailSerif.ttf"))
        .replace("@@CODE_MASK_GZ_B64@@", gz_b64("LexrailCode-Mask.ttf"))
        .replace("@@CODE_SPOOF_GZ_B64@@", gz_b64("LexrailCode-Spoof.ttf"))
        .replace("@@CODE_DEFAULT_GZ_B64@@", gz_b64("LexrailCode.ttf"))
        .replace("@@MONO_MASK_GZ_B64@@", gz_b64("LexrailMono-Mask.ttf"))
        .replace("@@MONO_SPOOF_GZ_B64@@", gz_b64("LexrailMono-Spoof.ttf"))
        .replace("@@MONO_DEFAULT_GZ_B64@@", gz_b64("LexrailMono.ttf"))
    )
    assert "@@" not in html, "Unreplaced placeholders remain!"
    OUT_DEMO.parent.mkdir(parents=True, exist_ok=True)
    OUT_DEMO.write_text(html, encoding="utf-8")
    print(f"Built {OUT_DEMO} ({OUT_DEMO.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
