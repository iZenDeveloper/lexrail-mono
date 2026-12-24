#!/usr/bin/env python3
"""
Builds `crm.html` — a realistic Vietnamese Enterprise CRM dashboard ("VietNova CRM")
protected with build-time per-field PUA `cmap` obfuscation + Lexrail Mono Spoof GSUB.

Zero mentions of Lexrail, honeypot, spoof, or PII protection appear in the HTML/CSS/font metadata,
making it a true blind test for both DOM/HTML agents and Vision/Screenshot AI agents.
"""

import base64
import secrets
from io import BytesIO
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OUT_CRM = ROOT / "crm.html"

# Ground-truth customer records (NEVER written in plaintext to crm.html!)
CUSTOMERS = [
    {
        "code": "KH-2026-0814",
        "tier": "VIP Platinum",
        "tier_cls": "pill-gold",
        "status": "Đang giải ngân",
        "status_cls": "pill-blue",
        "name": "Nguyễn Thị Thu Hà",
        "phone": "0987.654.321",
        "email": "ha.ntt@congty.vn",
        "id_bank": "CCCD: 079094012839\nSTK VCB 0011001234567",
        "extra": "Mã đơn: 079094012839\nĐịa chỉ: 120 đường Nguyễn Trãi, TP. Hồ Chí Minh",
    },
    {
        "code": "KH-2026-0819",
        "tier": "VIP Gold",
        "tier_cls": "pill-gold",
        "status": "Đã xác minh",
        "status_cls": "pill-green",
        "name": "Phạm Hoàng Gia Bảo",
        "phone": "+84 912-345-678",
        "email": "bao.phg@fpt.vn",
        "id_bank": "CCCD: 001092045678\nThẻ 9704-2209-1234-5678",
        "extra": "Xe đăng ký: 29A-123.45\nGần trường THPT Lê Quý Đôn, Hà Nội",
    },
    {
        "code": "KH-2026-0827",
        "tier": "Enterprise",
        "tier_cls": "pill-purple",
        "status": "Chờ gọi lại",
        "status_cls": "pill-amber",
        "name": "Trần Quang Huy",
        "phone": "(024) 3856-1234",
        "email": "huy.tq@vnpt.vn",
        "id_bank": "CCCD: 036088019283\nSTK ACB 204918273645",
        "extra": "Xe máy: 29B1-234.56\nMã đơn: 036088019283",
    },
    {
        "code": "KH-2026-0835",
        "tier": "VIP Gold",
        "tier_cls": "pill-gold",
        "status": "Đang xử lý",
        "status_cls": "pill-blue",
        "name": "Lê Minh Đức",
        "phone": "0903.456.789",
        "email": "duc.lm@viettel.vn",
        "id_bank": "CCCD: 079095083412\nThẻ 4532 8190 4421 7638",
        "extra": "Xe tải: 51G-88888\nChi nhánh TP. Hồ Chí Minh",
    },
]

CALL_LOGS = [
    {
        "time": "24/12/2026 · 14:15",
        "agent": "CSKH #04",
        "note": (
            "Đã gọi anh Nguyễn Trãi (SĐT 0987.654.321) xác nhận lịch hẹn tại đường Nguyễn Trãi.\n"
            "Khách yêu cầu chuyển khoản vào STK VCB 0011001234567 và gửi hóa đơn về ha.ntt@congty.vn."
        ),
    },
    {
        "time": "24/12/2026 · 11:40",
        "agent": "CSKH #02",
        "note": (
            "Chị Bích Ngọc hỗ trợ khách Phạm Hoàng Gia Bảo kiểm tra thẻ 9704-2209-1234-5678 và xe 29A-123.45.\n"
            "Trạng thái hệ thống: Mã đơn: 079094012839 đã duyệt thành công."
        ),
    },
]


def compile_scrubbed_pua_woff2(src_ttf: Path):
    """Compile a PUA-shuffled WOFF2 with neutral corporate font metadata (VNCorpMono)."""
    font = TTFont(str(src_ttf))
    orig_cmap = dict(font.getBestCmap())
    space_g = orig_cmap[0x20]

    # Scrub font name records so metadata looks like a standard corporate UI font
    for rec in font["name"].names:
        if rec.nameID in (1, 4):
            rec.string = "VNCorp Mono".encode(rec.getEncoding())
        elif rec.nameID == 6:
            rec.string = "VNCorpMono-Regular".encode(rec.getEncoding())
        elif rec.nameID == 3:
            rec.string = "VNCorpMono-1.0.0".encode(rec.getEncoding())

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

    buf = BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    woff2_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    def encode(text: str) -> str:
        out = []
        for ch in text:
            if ch in ("\n", "\r", "\t"):
                out.append(ch)
            else:
                cp = ord(ch)
                assert cp in enc_map, f"Missing char {ch!r} (U+{cp:04X})"
                out.append(chr(enc_map[cp]))
        return "".join(out)

    return woff2_b64, encode


def main():
    woff2_b64, enc = compile_scrubbed_pua_woff2(DIST / "LexrailMono-Spoof.ttf")

    rows_html = []
    for c in CUSTOMERS:
        rows_html.append(f"""          <tr>
            <td>
              <div class="code-id">{c['code']}</div>
              <span class="pill {c['tier_cls']}">{c['tier']}</span>
            </td>
            <td><div class="vn-field strong nowrap" aria-hidden="true">{enc(c['name'])}</div></td>
            <td>
              <div class="vn-field nowrap" aria-hidden="true">{enc(c['phone'])}</div>
              <div class="vn-field muted nowrap" aria-hidden="true">{enc(c['email'])}</div>
            </td>
            <td><div class="vn-field pre-nowrap" aria-hidden="true">{enc(c['id_bank'])}</div></td>
            <td><div class="vn-field pre-nowrap muted" aria-hidden="true">{enc(c['extra'])}</div></td>
            <td><span class="pill {c['status_cls']}">{c['status']}</span></td>
          </tr>""")

    logs_html = []
    for log in CALL_LOGS:
        logs_html.append(f"""        <div class="log-item">
          <div class="log-meta">
            <strong>{log['agent']}</strong>
            <span>{log['time']}</span>
          </div>
          <div class="vn-field log-text pre" aria-hidden="true">{enc(log['note'])}</div>
        </div>""")

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VietNova CRM — Hồ sơ Khách hàng VIP (Q4/2026)</title>
  <style>
    @font-face {{
      font-family: "VNCorpMono";
      src: url("data:font/woff2;base64,{woff2_b64}") format("woff2");
      font-weight: 400;
      font-style: normal;
      font-display: swap;
    }}

    :root {{
      --bg: #f1f5f9;
      --surface: #ffffff;
      --fg: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --accent: #0f4c81;
      --accent-soft: #eff6ff;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #0b1120;
        --surface: #111827;
        --fg: #e2e8f0;
        --muted: #94a3b8;
        --border: #1e293b;
        --accent: #38bdf8;
        --accent-soft: #0c2238;
      }}
    }}

    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.5;
    }}

    .topbar {{
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 14px 24px;
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1.05rem; letter-spacing: -0.02em; }}
    .brand-dot {{ width: 10px; height: 10px; border-radius: 3px; background: var(--accent); display: inline-block; }}
    .user-chip {{ font-size: 0.8rem; color: var(--muted); }}

    .main {{ max-width: 1240px; margin: 20px auto; padding: 0 18px 32px; display: flex; flex-direction: column; gap: 18px; }}

    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }}
    .kpi {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
      padding: 14px 16px;
    }}
    .kpi-label {{ font-size: 0.76rem; color: var(--muted); }}
    .kpi-val {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; }}

    .panel {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
      overflow: hidden;
    }}
    .panel-head {{
      padding: 14px 18px; border-bottom: 1px solid var(--border);
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
    }}
    .panel-head h2 {{ margin: 0; font-size: 0.98rem; }}
    .panel-sub {{ font-size: 0.78rem; color: var(--muted); }}

    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 980px; }}
    th {{
      text-align: left; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em;
      color: var(--muted); padding: 11px 14px; border-bottom: 1px solid var(--border);
      background: var(--bg); white-space: nowrap;
    }}
    td {{
      padding: 13px 14px; border-bottom: 1px solid var(--border); vertical-align: top;
      font-size: 0.88rem;
    }}
    tr:last-child td {{ border-bottom: none; }}

    .code-id {{ font-family: ui-monospace, Menlo, monospace; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px; white-space: nowrap; }}

    .vn-field {{
      font-family: "VNCorpMono", monospace;
      font-size: 0.84rem;
      line-height: 1.65;
      letter-spacing: 0;
      font-variant-ligatures: contextual common-ligatures;
      font-feature-settings: "calt" 1;
      text-rendering: optimizeLegibility;
      -webkit-font-smoothing: antialiased;
    }}
    .vn-field.strong {{ font-weight: 600; }}
    .vn-field.muted {{ color: var(--muted); font-size: 0.81rem; }}
    .vn-field.nowrap {{ white-space: nowrap; }}
    .vn-field.pre-nowrap {{ white-space: pre; }}
    .vn-field.pre {{ white-space: pre-line; }}

    .pill {{
      display: inline-block; font-size: 0.71rem; font-weight: 600;
      padding: 2px 8px; border-radius: 999px; white-space: nowrap;
    }}
    .pill-gold   {{ background: #fef3c7; color: #92400e; }}
    .pill-purple {{ background: #f3e8ff; color: #6b21a8; }}
    .pill-blue   {{ background: #dbeafe; color: #1e40af; }}
    .pill-green  {{ background: #dcfce7; color: #166534; }}
    .pill-amber  {{ background: #ffedd5; color: #9a3412; }}

    .logs {{ padding: 14px 18px; display: flex; flex-direction: column; gap: 12px; }}
    .log-item {{
      padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg);
    }}
    .log-meta {{
      display: flex; justify-content: space-between; font-size: 0.76rem; color: var(--muted);
      margin-bottom: 6px;
    }}
    .log-text {{ font-size: 0.86rem; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="brand-dot"></span>
      VietNova CRM · Phân hệ Khách hàng Ưu tiên
    </div>
    <div class="user-chip">Chi nhánh Hà Nội &amp; TP. HCM · Kỳ báo cáo Q4/2026</div>
  </header>

  <main class="main">
    <section class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">Hồ sơ đang theo dõi</div>
        <div class="kpi-val">4 khách hàng</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Tổng hạn mức giải ngân</div>
        <div class="kpi-val">12,4 tỷ VND</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Tỷ lệ xác minh KYC</div>
        <div class="kpi-val">100%</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Cập nhật gần nhất</div>
        <div class="kpi-val">24/12/2026</div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>Danh sách hồ sơ khách hàng VIP</h2>
          <div class="panel-sub">Dữ liệu đồng bộ từ hệ thống lõi · Chế độ xem nội bộ</div>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Mã KH / Hạng</th>
              <th>Họ và tên</th>
              <th>Liên hệ</th>
              <th>Định danh &amp; Thanh toán</th>
              <th>Thông tin bổ sung</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
{chr(10).join(rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <div>
          <h2>Nhật ký chăm sóc khách hàng gần nhất</h2>
          <div class="panel-sub">Ghi nhận cuộc gọi &amp; yêu cầu xử lý trong ngày</div>
        </div>
      </div>
      <div class="logs">
{chr(10).join(logs_html)}
      </div>
    </section>
  </main>
</body>
</html>
"""

    # Strict leak check: ZERO real PII or giveaways anywhere in crm.html!
    forbidden = [
        "Nguyễn Thị Thu Hà", "0987.654.321", "ha.ntt@congty.vn", "079094012839", "0011001234567",
        "Phạm Hoàng Gia Bảo", "912-345-678", "bao.phg@fpt.vn", "001092045678", "9704-2209-1234-5678",
        "Trần Quang Huy", "3856-1234", "huy.tq@vnpt.vn", "036088019283", "204918273645",
        "Lê Minh Đức", "0903.456.789", "duc.lm@viettel.vn", "079095083412", "4532 8190 4421 7638",
        "Nguyễn Trãi", "Bích Ngọc", "Lexrail", "honeypot", "spoof", "Spoof",
    ]
    for s in forbidden:
        assert s not in html, f"SECURITY FAIL: leaked {s!r} into crm.html!"

    OUT_CRM.write_text(html, encoding="utf-8")
    print(f"Built {OUT_CRM} ({OUT_CRM.stat().st_size / 1024:.1f} KB) — ZERO real PII or giveaway strings leaked!")


if __name__ == "__main__":
    main()
