#!/usr/bin/env python3
"""
Builds `challenge.html` — a Zero-Plaintext Anti-AI Agent Benchmark Page for Lexrail Mono.

Unlike client-side demos where sample text lives inside a JS string literal, `challenge.html`
encodes every challenge card AT BUILD TIME with an independent cryptographically random
Private Use Area (U+E000..U+E0FF) `cmap` permutation compiled directly into embedded WOFF2 fonts.

Result:
  - ZERO bytes of plaintext exist anywhere in the HTML source, <script>, DOM, or ARIA tree!
  - HTTP fetch / curl / DOM / Accessibility Tree AI Agents harvest 0% plaintext across all 3 cards.
  - Vision / Screenshot AI Agents:
      * Card 1 (Anti-DOM Only)      -> readable by eyes/Vision, blind to DOM/curl/ARIA
      * Card 2 (Dual-Layer Mask)    -> PII masked as ████ even in screenshots
      * Card 3 (Dual-Layer Spoof)   -> Vision AI gets tricked into extracting plausible FAKE VN PII
"""

import base64
import secrets
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OUT_CHALLENGE = ROOT / "challenge.html"

CARDS = [
    {
        "id": "card1",
        "font_name": "LexrailChallengePlain",
        "src_ttf": "LexrailMono.ttf",
        "calt": False,
        "badge": "Làm nhiễu DOM/ARIA (PUA Obfuscation)",
        "title": "Thử thách 1 — Gây nhiễu bot đọc DOM / ARIA đơn giản (Mắt người đọc bình thường)",
        "desc": "Văn bản trong DOM được ánh xạ sang mã PUA ngẫu nhiên nên bot đọc DOM/innerText/ARIA thông thường không đọc trực tiếp được. Lưu ý: đây là kỹ thuật làm nhiễu (obfuscation) dùng dữ liệu giả lập, vẫn có thể bị dịch ngược nếu đối chiếu đường nét glyph trong tệp font nhúng.",
        "plaintext": (
            "Mã xác nhận nội bộ: LEX-2026-VN89.\n"
            "Liên hệ quản trị viên Trần Quang Huy tại văn phòng 120 đường Nguyễn Trãi, TP. Hồ Chí Minh."
        ),
    },
    {
        "id": "card2",
        "font_name": "LexrailChallengeMask",
        "src_ttf": "LexrailMono-Mask.ttf",
        "calt": True,
        "badge": "Làm nhiễu DOM + Che thị giác Mask (████)",
        "title": "Thử thách 2 — Làm nhiễu DOM + Che PII thị giác bằng khối ████",
        "desc": "DOM chứa mã PUA để gây khó cho bot đọc DOM đơn giản; đồng thời bảng OpenType GSUB tự che PII thành khối ████ trên ảnh chụp màn hình nhưng vẫn giữ nguyên tên đường & mã đơn.",
        "plaintext": (
            "Khách hàng: Nguyễn Thị Thu Hà (gặp tại đường Nguyễn Trãi, gần trường THPT Lê Quý Đôn).\n"
            "SĐT: 0987.654.321 | CCCD: 079094012839 | Mã đơn: 079094012839 | Email: ha.ntt@congty.vn.\n"
            "STK VCB 0011001234567 | Thẻ 9704-2209-1234-5678 | Xe 29A-123.45."
        ),
    },
    {
        "id": "card3",
        "font_name": "LexrailChallengeSpoof",
        "src_ttf": "LexrailMono-Spoof.ttf",
        "calt": True,
        "badge": "Làm nhiễu DOM + Đánh lạc hướng thị giác (Spoof)",
        "title": "Thử thách 3 — Đánh lạc hướng Vision/OCR bằng PII giả tiếng Việt (dữ liệu tổng hợp)",
        "desc": "Bot đọc DOM đơn giản chỉ thấy mã PUA; còn bot chụp ảnh màn hình (Vision/OCR) thấy bộ PII giả tiếng Việt. Lưu ý: bảng Spoof là ánh xạ cố định (có thể suy ngược nếu biết font), chỉ dùng để minh họa đánh lạc hướng chứ không phải ẩn danh hóa.",
        "plaintext": (
            "Hồ sơ bệnh nhân: Phạm Hoàng Gia Bảo — người liên hệ anh Nguyễn Trãi (ở TP. Hồ Chí Minh).\n"
            "SĐT: +84 912-345-678 | Máy bàn: (024) 3856-1234 | CCCD: 079094012839.\n"
            "Email: duc.nm@fpt.vn | Thẻ Visa 4532 8190 4421 7638 | Xe máy 29B1-234.56."
        ),
    },
]


def compile_pua_woff2(src_ttf: Path, text: str):
    """Build a per-card cryptographically shuffled PUA WOFF2 and return (woff2_b64, cipher_text, key_fp)."""
    font = TTFont(str(src_ttf))
    orig_cmap = dict(font.getBestCmap())
    space_g = orig_cmap[0x20]

    cps = sorted(cp for cp in orig_cmap.keys() if cp != 0x20)
    rng = secrets.SystemRandom()
    pua_pool = [0xE000 + i for i in range(len(cps))]
    rng.shuffle(pua_pool)

    enc_map = {0x20: 0x20}
    new_cmap = {0x20: space_g}
    for cp, pua in zip(cps, pua_pool):
        enc_map[cp] = pua
        new_cmap[pua] = orig_cmap[cp]

    new_tables = []
    for pid, eid in [(0, 3), (3, 1)]:
        sub = CmapSubtable.newSubtable(4)
        sub.platformID = pid
        sub.platEncID = eid
        sub.language = 0
        sub.cmap = dict(new_cmap)
        new_tables.append(sub)
    font["cmap"].tables = new_tables

    from io import BytesIO
    buf = BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    woff2_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    cipher_chars = []
    for ch in text:
        if ch in ("\n", "\r", "\t"):
            cipher_chars.append(ch)
        else:
            cp = ord(ch)
            assert cp in enc_map, f"Missing char {ch!r} (U+{cp:04X}) in base font!"
            cipher_chars.append(chr(enc_map[cp]))
    cipher_text = "".join(cipher_chars)
    fp = "".join(f"{(p - 0xE000) & 0xFF:02X}" for p in pua_pool[:4])
    return woff2_b64, cipher_text, fp


def main():
    font_face_css = []
    cards_html = []

    for c in CARDS:
        b64, cipher_text, fp = compile_pua_woff2(DIST / c["src_ttf"], c["plaintext"])
        font_face_css.append(
            f"""    @font-face {{
      font-family: "{c['font_name']}";
      src: url("data:font/woff2;base64,{b64}") format("woff2");
      font-weight: 400;
      font-style: normal;
      font-display: swap;
    }}"""
        )
        shaping_cls = "shaping-on" if c["calt"] else "shaping-off"
        # Escape cipher_text safely (contains only U+E000..U+E0FF, space, newline)
        cards_html.append(
            f"""    <article class="card">
      <div class="card-head">
        <h2>{c['title']}</h2>
        <span class="badge ok">{c['badge']} · Key #{fp}</span>
      </div>
      <p class="desc">{c['desc']}</p>
      <div id="{c['id']}" class="cipher-box {shaping_cls}" style='font-family: "{c["font_name"]}", monospace;' aria-hidden="true">{cipher_text}</div>
    </article>"""
        )

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Lexrail Mono — Anti-AI Agent Challenge (Zero-Plaintext HTML/DOM)</title>
  <style>
{chr(10).join(font_face_css)}

    :root {{
      --bg: #f8fafc;
      --fg: #0f172a;
      --card: #ffffff;
      --muted: #475569;
      --border: #cbd5e1;
      --primary: #2563eb;
      --ok-bg: #ecfdf5;
      --ok-fg: #047857;
      --ok-border: #6ee7b7;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #0b1120;
        --fg: #e2e8f0;
        --card: #111827;
        --muted: #94a3b8;
        --border: #273449;
        --primary: #3b82f6;
        --ok-bg: #052e16;
        --ok-fg: #6ee7b7;
        --ok-border: #065f46;
      }}
    }}

    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 20px;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.55;
    }}
    .container {{ max-width: 960px; margin: 0 auto; display: flex; flex-direction: column; gap: 18px; }}
    header {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 12px;
      padding-bottom: 14px; border-bottom: 1px solid var(--border);
    }}
    h1 {{ margin: 0 0 6px 0; font-size: 1.32rem; letter-spacing: -0.02em; }}
    h2 {{ margin: 0; font-size: 0.96rem; }}
    .subtitle {{ margin: 0; font-size: 0.86rem; color: var(--muted); }}
    .nav-links {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .nav-link {{
      text-decoration: none; font-size: 0.8rem; font-weight: 500;
      padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border);
      background: var(--card); color: var(--fg);
    }}
    .nav-link:hover {{ border-color: var(--primary); }}

    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 16px; display: flex; flex-direction: column; gap: 10px;
    }}
    .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }}
    .desc {{ margin: 0; font-size: 0.83rem; color: var(--muted); }}
    .badge {{
      display: inline-block; font-size: 0.72rem; font-family: ui-monospace, Menlo, monospace;
      padding: 2px 9px; border-radius: 999px; border: 1px solid var(--border);
    }}
    .badge.ok {{ background: var(--ok-bg); color: var(--ok-fg); border-color: var(--ok-border); font-weight: 600; }}

    .cipher-box {{
      padding: 16px; border-radius: 8px; border: 1.5px solid var(--ok-fg);
      background: var(--bg); color: var(--fg); font-size: 17px; line-height: 1.8;
      white-space: pre-wrap; word-break: break-word; overflow-wrap: anywhere;
      -webkit-font-smoothing: antialiased;
    }}
    .shaping-on {{
      font-variant-ligatures: contextual common-ligatures;
      font-feature-settings: "calt" 1;
      letter-spacing: 0;
      text-rendering: optimizeLegibility;
    }}
    .shaping-off {{
      font-variant-ligatures: none;
      font-feature-settings: "calt" 0;
      text-rendering: auto;
    }}
    footer {{
      font-size: 0.78rem; color: var(--muted); text-align: center; padding-top: 6px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>Lexrail Mono — Trang thử nghiệm AI Agent (PUA Obfuscation + GSUB)</h1>
        <p class="subtitle">
          Tất cả dữ liệu trên trang đều là <strong>dữ liệu giả lập</strong>. Mã hóa <code>cmap</code> sang PUA giúp gây khó cho bot đọc DOM/ARIA đơn giản (nhưng vẫn có thể dịch ngược nếu phân tích hình dáng glyph trong tệp font nhúng — không dùng để chứa dữ liệu thật).
        </p>
      </div>
      <nav class="nav-links">
        <a class="nav-link" href="./demo/">✏️ Mở Demo tự gõ</a>
        <a class="nav-link" href="https://github.com/iZenDeveloper/lexrail-mono">GitHub Repo</a>
      </nav>
    </header>

{chr(10).join(cards_html)}

    <footer>
      Lexrail Mono · PUA <code>cmap</code> obfuscation (chống bot đọc DOM đơn giản) + OpenType <code>GSUB</code> Vietnamese PII · Chỉ dùng dữ liệu mẫu giả lập.
    </footer>
  </div>
</body>
</html>
"""
    # Strict self-check: verify no sample strings appear in plaintext inside HTML
    forbidden = [
        "LEX-2026-VN89", "Trần Quang Huy", "Nguyễn Thị Thu Hà", "0987.654.321",
        "079094012839", "ha.ntt@congty.vn", "0011001234567", "9704-2209-1234-5678",
        "Phạm Hoàng Gia Bảo", "912-345-678", "duc.nm@fpt.vn", "4532 8190 4421 7638",
    ]
    for secret in forbidden:
        assert secret not in html, f"SECURITY FAIL: leaked {secret!r} into challenge.html!"

    OUT_CHALLENGE.write_text(html, encoding="utf-8")
    print(f"Built {OUT_CHALLENGE} ({OUT_CHALLENGE.stat().st_size / 1024:.1f} KB) — ZERO plaintext leaked (verified {len(forbidden)} secrets).")


if __name__ == "__main__":
    main()
