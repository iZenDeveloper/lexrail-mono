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
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OUT_CHALLENGE = ROOT / "challenge.html"

sys.path.insert(0, str(ROOT / "anti-dom"))
from split_stroke import harden_font_split_stroke

CARDS = [
    {
        "id": "card1",
        "font_name": "LexrailChallengePlain",
        "src_ttf": "LexrailMono.ttf",
        "keep_pii_rules": False,
        "badge": "Level 2 · Split-Stroke (ccmp) + PUA",
        "title": "Thử thách 1 — Làm nhiễu DOM Level 2: Zero-Complete-Glyph Split-Stroke (Mắt đọc rõ)",
        "desc": "Tất cả 234 glyph trong cmap đều rỗng (0 contour), bảng post xóa sạch tên glyph (Format 3.0), mỗi chữ bị cắt chéo thành 2 mảnh rời f1/f2 (phá kịch bản 30 dòng so hash glyf = 0%). Lưu ý: vẫn đọc được bằng trình duyệt/HarfBuzz + Vision/OCR (Analog Hole) — chỉ dùng dữ liệu giả lập.",
        "plaintext": (
            "Mã xác nhận nội bộ: LEX-2026-VN89.\n"
            "Liên hệ quản trị viên Trần Quang Huy tại văn phòng 120 đường Nguyễn Trãi, TP. Hồ Chí Minh."
        ),
    },
    {
        "id": "card2",
        "font_name": "LexrailChallengeMask",
        "src_ttf": "LexrailMono-Mask.ttf",
        "keep_pii_rules": True,
        "badge": "Level 2 · Split-Stroke + Che thị giác Mask (████)",
        "title": "Thử thách 2 — Level 2 Split-Stroke + Che PII thị giác bằng khối ████",
        "desc": "Không có glyph hoàn chỉnh nào trong bảng glyf (chống so khớp glyf tĩnh); đồng thời OpenType GSUB tự che PII thành khối ████ trên ảnh chụp màn hình và giữ nguyên tên đường & mã đơn.",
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
        "keep_pii_rules": True,
        "badge": "Level 2 · Split-Stroke + Đánh lạc hướng thị giác (Spoof)",
        "title": "Thử thách 3 — Level 2 Split-Stroke + Đánh lạc hướng Vision/OCR (dữ liệu tổng hợp)",
        "desc": "DOM là mã PUA + bảng glyf chỉ chứa mảnh cắt chéo rời; ảnh màn hình hiển thị PII giả tiếng Việt. Lưu ý: bảng Spoof là ánh xạ cố định (có thể suy ngược nếu biết font), chỉ dùng để minh họa đánh lạc hướng chứ không phải ẩn danh hóa.",
        "plaintext": (
            "Hồ sơ bệnh nhân: Phạm Hoàng Gia Bảo — người liên hệ anh Nguyễn Trãi (ở TP. Hồ Chí Minh).\n"
            "SĐT: +84 912-345-678 | Máy bàn: (024) 3856-1234 | CCCD: 079094012839.\n"
            "Email: duc.nm@fpt.vn | Thẻ Visa 4532 8190 4421 7638 | Xe máy 29B1-234.56."
        ),
    },
]


def main():
    font_face_css = []
    cards_html = []

    for c in CARDS:
        woff2_bytes, enc, fp, stats = harden_font_split_stroke(
            DIST / c["src_ttf"],
            keep_pii_rules=c["keep_pii_rules"],
            flavor="woff2",
        )
        b64 = base64.b64encode(woff2_bytes).decode("ascii")
        cipher_text = enc(c["plaintext"])
        font_face_css.append(
            f"""    @font-face {{
      font-family: "{c['font_name']}";
      src: url("data:font/woff2;base64,{b64}") format("woff2");
      font-weight: 400;
      font-style: normal;
      font-display: swap;
    }}"""
        )
        shaping_cls = "shaping-on"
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
