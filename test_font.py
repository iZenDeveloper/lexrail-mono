#!/usr/bin/env python3
"""
Automated HarfBuzz Shaping Verification Suite for Lexrail Mono
Runs real `hb-shape` across Original / Highlight (calt) / Mask (ss01) / Spoof (ss02)
on LexrailMono.ttf AND default-calt (no --features) on LexrailMono-Mask.ttf and LexrailMono-Spoof.ttf.
"""

import re
import subprocess
import sys
import time
from pathlib import Path
from fontTools.ttLib import TTFont

DIST_DIR = Path(__file__).resolve().parent / "dist"
FONT_PATH = DIST_DIR / "LexrailMono.ttf"
MASK_FONT_PATH = DIST_DIR / "LexrailMono-Mask.ttf"
SPOOF_FONT_PATH = DIST_DIR / "LexrailMono-Spoof.ttf"


def build_reverse_cmap(font_path):
    font = TTFont(str(font_path))
    cmap = font.getBestCmap()
    order = font.getGlyphOrder()
    rev = {}
    for cp, gname in cmap.items():
        if gname not in rev:
            rev[gname] = chr(cp)
    return rev, order


def shape_to_text(font_path, rev_cmap, glyph_order, text, features=None):
    cmd = ["hb-shape", str(font_path)]
    if features is not None:
        cmd.append(f"--features={features}")
    cmd.extend(["--no-positions", "--no-clusters", text])
    out = subprocess.check_output(cmd, text=True).strip()
    inner = out.strip("[]")
    raw_glyphs = inner.split("|") if inner else []
    glyphs = []
    for g in raw_glyphs:
        if g.startswith("gid") and g[3:].isdigit():
            glyphs.append(glyph_order[int(g[3:])])
        else:
            glyphs.append(g)
    rendered = []
    tagged_count = 0
    for g in glyphs:
        if ".pii_" in g:
            tagged_count += 1
            base = g.split(".")[0]
            rendered.append(rev_cmap.get(base, f"<{g}>"))
        elif ".safe" in g:
            base = g.split(".")[0]
            rendered.append(rev_cmap.get(base, f"<{g}>"))
        else:
            rendered.append(rev_cmap.get(g, f"<{g}>"))
    return "".join(rendered), glyphs, tagged_count


TEST_CASES = [
    (
        "Bẫy Nguyễn Trãi (Người vs Đường vs Trường vs TP)",
        "Gặp anh Nguyễn Trãi tại đường Nguyễn Trãi, gần trường THPT Lê Quý Đôn và TP. Hồ Chí Minh.",
        "Gặp anh ██████ ████ tại đường Nguyễn Trãi, gần trường THPT Lê Quý Đôn và TP. Hồ Chí Minh.",
        "Gặp anh Trương Khải tại đường Nguyễn Trãi, gần trường THPT Lê Quý Đôn và TP. Hồ Chí Minh.",
    ),
    (
        "Họ tên 4 âm tiết + SĐT dấu chấm + Email",
        "Chào anh Minh, em là Nguyễn Thị Thu Hà, SĐT 0987.654.321, email ha.ntt@congty.vn.",
        "Chào anh ████, em là ██████ ███ ███ ██, SĐT ████.███.███, email ████████████████.",
        "Chào anh Tuấn, em là Trương Thu Kim An, SĐT 0980.381.694, email ke.pvv@vnmail.vn.",
    ),
    (
        "Email bảo toàn đuôi .vn/.com/.com.vn + hoán vị nguyên/phụ âm",
        "Liên hệ bao.phg@fpt.vn, duc.lm@viettel.vn, an.le@gmail.com và info@vcb.com.vn.",
        "Liên hệ ██████████████, █████████████████, ███████████████ và ███████████████.",
        "Liên hệ deu.rkh@vtc.vn, gab.mn@mobifon.vn, ep.mi@yahoo.com và oppu@acb.com.vn.",
    ),
    (
        "CCCD 12 số vs Bẫy Mã đơn 12 số",
        "CCCD: 079094012839, Mã đơn: 079094012839, STK VCB 0011001234567.",
        "CCCD: ████████████, Mã đơn: 079094012839, STK VCB █████████████.",
        "CCCD: 079021749562, Mã đơn: 079094012839, STK VCB 0044774961830.",
    ),
    (
        "SĐT +84, máy bàn (024), và thẻ Visa/Napas",
        "Gọi +84 912-345-678 hoặc (024) 3856-1234. Thẻ 4111 1111 1111 1111 và 9704-2209-1234-5678.",
        "Gọi +██ ███-███-███ hoặc (███) ████-████. Thẻ ████ ████ ████ ████ và ████-████-████-████.",
        "Gọi +84 949-618-305 hoặc (024) 6583-4961. Thẻ 4111 4444 4444 4444 và 9704-9972-4961-8305.",
    ),
    (
        "Biển số xe VN ô tô & xe máy",
        "Đăng ký xe 29A-123.45, xe tải 51G-88888 và xe máy 29B1-234.56 cho Phạm Hoàng Gia Bảo.",
        "Đăng ký xe 29A-███.██, xe tải 51G-█████ và xe máy 29B1-███.██ cho ████ █████ ███ ███.",
        "Đăng ký xe 29A-496.18, xe tải 51G-55555 và xe máy 29B1-961.83 cho Đặng Huỳnh Hữu Hải.",
    ),
    (
        "Bẫy từ đa nghĩa & cụm cố định (0 PII)",
        "Minh Bạch tài chính là nguyên tắc Bình Thường của doanh nghiệp An Toàn tại Hà Nội.",
        "Minh Bạch tài chính là nguyên tắc Bình Thường của doanh nghiệp An Toàn tại Hà Nội.",
        "Minh Bạch tài chính là nguyên tắc Bình Thường của doanh nghiệp An Toàn tại Hà Nội.",
    ),
    (
        "Hồi quy #1: Khách hàng / yêu cầu vs ngân hàng / công ty / cầu",
        "Khách hàng Trần Quang Huy và yêu cầu Nguyễn Văn An tại ngân hàng Quân Đội gần cầu Chương Dương.",
        "Khách hàng ████ █████ ███ và yêu cầu ██████ ███ ██ tại ngân hàng Quân Đội gần cầu Chương Dương.",
        "Khách hàng Phạm Thanh Đạt và yêu cầu Trương Đức My tại ngân hàng Quân Đội gần cầu Chương Dương.",
    ),
    (
        "Hồi quy #2: anh Hoàng Long / chị Hoàng Mai / Nguyễn Hoàng Mai vs quận Hoàng Mai",
        "Gặp anh Hoàng Long, chị Hoàng Mai và Nguyễn Hoàng Mai tại quận Hoàng Mai (công ty Hoàng Long).",
        "Gặp anh █████ ████, chị █████ ███ và ██████ █████ ███ tại quận Hoàng Mai (công ty Hoàng Long).",
        "Gặp anh Huỳnh Minh, chị Huỳnh Cao và Trương Huỳnh Cao tại quận Hoàng Mai (công ty Hoàng Long).",
    ),
    (
        "Hồi quy #3: Dấu cách không ngắt dòng NBSP (U+00A0) giữ ngữ cảnh STK & Họ tên",
        "Chuyển\u00A0khoản STK\u00A0VCB\u00A00011001234567 cho Nguyễn\u00A0Thị\u00A0Thu\u00A0Hà.",
        "Chuyển\u00A0khoản STK\u00A0VCB\u00A0█████████████ cho ██████\u00A0███\u00A0███\u00A0██.",
        "Chuyển\u00A0khoản STK\u00A0VCB\u00A00044774961830 cho Trương\u00A0Thu\u00A0Kim\u00A0An.",
    ),
    (
        "Hồi quy #4: Họ + tên đệm + cụm trùng địa danh/từ thông dụng",
        "Hồ sơ: Nguyễn Thị Hoàng Mai, Phạm Thị Hạnh Phúc và Lê Văn An Toàn.",
        "Hồ sơ: ██████ ███ █████ ███, ████ ███ ████ ████ và ██ ███ ██ ████.",
        "Hồ sơ: Trương Thu Huỳnh Cao, Đặng Thu Thủy Mạnh và Vũ Đức My Bình.",
    ),
    (
        "Hồi quy #5: Tên đệm Trường (Nguyễn Trường Giang) vs Trường THPT",
        "Anh Nguyễn Trường Giang và Trần Trường Sơn học tại Trường THPT Lê Quý Đôn.",
        "Anh ██████ ██████ █████ và ████ ██████ ███ học tại Trường THPT Lê Quý Đôn.",
        "Anh Trương Thương Khang và Phạm Thương Văn học tại Trường THPT Lê Quý Đôn.",
    ),
    (
        "Hồi quy #6: Hủy đơn + SĐT vs Mã đơn / hóa đơn / vận đơn",
        "Hủy đơn 0987.654.321, giữ lại Mã đơn: 079094012839 và hóa đơn 079094012839.",
        "Hủy đơn ████.███.███, giữ lại Mã đơn: 079094012839 và hóa đơn 079094012839.",
        "Hủy đơn 0980.381.694, giữ lại Mã đơn: 079094012839 và hóa đơn 079094012839.",
    ),
    (
        "Hồi quy #7: Thị trường / Toàn cầu + Họ tên",
        "Thị trường Nguyễn Văn An và Toàn cầu Nguyễn Văn An đều xác nhận.",
        "Thị trường ██████ ███ ██ và Toàn cầu ██████ ███ ██ đều xác nhận.",
        "Thị trường Trương Đức My và Toàn cầu Trương Đức My đều xác nhận.",
    ),
    (
        "Hồi quy #8: Tổ chức viết hoa cả hai chữ (Bệnh Viện, Tập Đoàn)",
        "Bệnh Viện Nguyễn Tri Phương và Tập Đoàn Trần Anh tại Hà Nội.",
        "Bệnh Viện Nguyễn Tri Phương và Tập Đoàn Trần Anh tại Hà Nội.",
        "Bệnh Viện Nguyễn Tri Phương và Tập Đoàn Trần Anh tại Hà Nội.",
    ),
    (
        "Hồi quy #9: Tên một chữ cái có dấu (Nguyễn Thị Như Ý, chị Ý vs nước Ý)",
        "Gặp Nguyễn Thị Như Ý và chị Ý vừa đi du lịch nước Ý về.",
        "Gặp ██████ ███ ███ █ và chị █ vừa đi du lịch nước Ý về.",
        "Gặp Trương Thu Kim Á và chị Á vừa đi du lịch nước Ý về.",
    ),
    (
        "Hồi quy #10: Tên đệm mới (Tiến, Hà, Mạnh, Đại) + cụm trùng tên công ty/trường",
        "Nguyễn Tiến Thành Công và Lưu Hà Trường Giang đang làm việc.",
        "██████ ████ █████ ████ và ███ ██ ██████ █████ đang làm việc.",
        "Trương Thái Trọng Đình và Chu An Thương Khang đang làm việc.",
    ),
    (
        "Hồi quy #11: [Họ] Việt Nam vs tại Việt Nam",
        "Hồ sơ Nguyễn Việt Nam và Trần Việt Nam sống tại Việt Nam.",
        "Hồ sơ ██████ ████ ███ và ████ ████ ███ sống tại Việt Nam.",
        "Hồ sơ Trương Vinh Sơn và Phạm Vinh Sơn sống tại Việt Nam.",
    ),
    (
        "Hồi quy #12: Đơn hàng + SĐT (có dấu chấm và liền 10 số) vs mã đơn 12 số",
        "Đơn hàng: 0987.654.321 | Đơn hàng: 0987654321 | Đơn hàng: 079094012839.",
        "Đơn hàng: ████.███.███ | Đơn hàng: ██████████ | Đơn hàng: 079094012839.",
        "Đơn hàng: 0980.381.694 | Đơn hàng: 0980381694 | Đơn hàng: 079094012839.",
    ),
    (
        "Hồi quy #13: Hóa đơn số / Hợp đồng số 12 chữ số (không che nhầm)",
        "Hóa đơn số 079094012839, Hợp đồng số 079094012839, liên hệ 0912-345-678.",
        "Hóa đơn số 079094012839, Hợp đồng số 079094012839, liên hệ ████-███-███.",
        "Hóa đơn số 079094012839, Hợp đồng số 079094012839, liên hệ 0919-618-305.",
    ),
    (
        "Hồi quy #14: Tên viết hoa toàn bộ (ALL CAPS) vs ĐƯỜNG / TP. / stopwords",
        "NGUYỄN MINH ĐỨC TẠI HÀ NỘI SĐT 0987.654.321, ĐƯỜNG NGUYỄN TRÃI và TP. HỒ CHÍ MINH.",
        "██████ ████ ███ TẠI HÀ NỘI SĐT ████.███.███, ĐƯỜNG NGUYỄN TRÃI và TP. HỒ CHÍ MINH.",
        "TRƯƠNG TUẤN BẢO TẠI HÀ NỘI SĐT 0980.381.694, ĐƯỜNG NGUYỄN TRÃI và TP. HỒ CHÍ MINH.",
    ),
    (
        "Hồi quy #15: Tên không dấu (ASCII) vs tiếng Anh / địa danh không dấu",
        "Nguyen Minh Duc, Le Thi Hoa, Ton That Tung vs Do Not Disturb, Mac OS, Ho Chi Minh.",
        "██████ ████ ███, ██ ███ ███, ███ ████ ████ vs Do Not Disturb, Mac OS, Ho Chi Minh.",
        "Truong Tuấn Bao, Vu Thu Chi, Bui Khai Phat vs Do Not Disturb, Mac OS, Ho Chi Minh.",
    ),
    (
        "Hồi quy #16: Họ mở rộng ngoài top 40 (Tôn Thất Tùng, Hà Anh Tuấn, Mạc Văn Khoa vs Hà Giang)",
        "Bệnh nhân Tôn Thất Tùng, Hà Anh Tuấn và Mạc Văn Khoa quê Hà Giang.",
        "Bệnh nhân ███ ████ ████, ██ ███ ████ và ███ ███ ████ quê Hà Giang.",
        "Bệnh nhân Bùi Khải Phát, An Hân Dũng và Cao Đức Khôi quê Hà Giang.",
    ),
    (
        "Hồi quy #17: Tên trùng tỉnh/thành phố (Trần Hải Phòng, Nguyễn Thị Hải Phòng vs tại Hải Phòng)",
        "Trần Hải Phòng và Nguyễn Thị Hải Phòng sống tại Hải Phòng (đường Trần Hải Phòng).",
        "████ ███ █████ và ██████ ███ ███ █████ sống tại Hải Phòng (đường Trần Hải Phòng).",
        "Phạm Huy Thành và Trương Thu Huy Thành sống tại Hải Phòng (đường Trần Hải Phòng).",
    ),
    (
        "Hồi quy #18: Số CCCD có khoảng trắng / dấu gạch (3-3-3-3, 3-3-6, 4-4-4) vs Mã đơn",
        "CCCD: 079 094 012 839 | 079-094-012-839 | 0790 9401 2839 | 079 094 012839 | Mã đơn: 079 094 012 839.",
        "CCCD: ███ ███ ███ ███ | ███-███-███-███ | ████ ████ ████ | ███ ███ ██████ | Mã đơn: 079 094 012 839.",
        "CCCD: 079 021 749 562 | 079-021-749-562 | 0790 2174 9562 | 079 021 749562 | Mã đơn: 079 094 012 839.",
    ),
    (
        "Hồi quy #19: Chức danh + tổ chức (Chủ cửa hàng Lê Thị Hoa, Giám đốc công ty...) vs tên cơ sở",
        "Chủ cửa hàng Lê Thị Hoa, CHỦ CỬA HÀNG LÊ THỊ HOA, Giám đốc công ty Nguyễn Văn An tại cửa hàng Lê Thị Hoa.",
        "Chủ cửa hàng ██ ███ ███, CHỦ CỬA HÀNG ██ ███ ███, Giám đốc công ty ██████ ███ ██ tại cửa hàng Lê Thị Hoa.",
        "Chủ cửa hàng Vũ Thu Chi, CHỦ CỬA HÀNG VŨ THU CHI, Giám đốc công ty Trương Đức My tại cửa hàng Lê Thị Hoa.",
    ),
    (
        "Hồi quy #20: Ranh giới trái danh xưng (CÔNG TY TNHH ABC, THÔNG BÁO, ĐỒNG Ý, nhanh Minh vs ÔNG TÙNG)",
        "CÔNG TY TNHH ABC, THÔNG BÁO ĐỒNG Ý, chạy nhanh Minh, gặp ÔNG TÙNG.",
        "CÔNG TY TNHH ABC, THÔNG BÁO ĐỒNG Ý, chạy nhanh Minh, gặp ÔNG ████.",
        "CÔNG TY TNHH ABC, THÔNG BÁO ĐỒNG Ý, chạy nhanh Minh, gặp ÔNG PHÁT.",
    ),
    (
        "Hồi quy #21: Họ Dương/Trương/Quản không dấu (Title & ALL CAPS) vs duong / Truong THPT",
        "Duong Van Tu, DUONG VAN TU, Truong Van An, Quan Van Minh vs duong Nguyen Trai, Truong THPT Le Quy Don.",
        "█████ ███ ██, █████ ███ ██, ██████ ███ ██, ████ ███ ████ vs duong Nguyen Trai, Truong THPT Le Quy Don.",
        "Luong Duc Ly, LUONG DUC LY, Nghiem Duc My, Doan Duc Tuấn vs duong Nguyen Trai, Truong THPT Le Quy Don.",
    ),
    (
        "Hồi quy #22: Không che nhầm menu/tiêu đề UI (Quản Lý, Tiêu Chuẩn, Phí Dịch Vụ, Dang Nhap, ĐÀO TẠO) vs họ hiếm",
        "Quản Lý Nhân Sự, Tiêu Chuẩn, Biện Pháp, Phí Dịch Vụ, Trình Duyệt, Dang Nhap, ĐÀO TẠO NHÂN VIÊN, Hồ Sơ Nguyễn Văn An vs Quản Trọng Nghĩa, Đàm Vĩnh Hưng, Dang Van Lam.",
        "Quản Lý Nhân Sự, Tiêu Chuẩn, Biện Pháp, Phí Dịch Vụ, Trình Duyệt, Dang Nhap, ĐÀO TẠO NHÂN VIÊN, Hồ Sơ ██████ ███ ██ vs ████ █████ █████, ███ ████ ████, ████ ███ ███.",
        "Quản Lý Nhân Sự, Tiêu Chuẩn, Biện Pháp, Phí Dịch Vụ, Trình Duyệt, Dang Nhap, ĐÀO TẠO NHÂN VIÊN, Hồ Sơ Trương Đức My vs Đoàn Trung Thắng, Lâm Tuấn Dũng, Doan Duc Luu.",
    ),
    (
        "Hồi quy #23: Họ dân tộc thiểu số (Giàng A Páo, GIÀNG A PÁO, Lò Văn Sơn, Sùng A Phủ vs Lò Nướng, Lò Vi Sóng, Do A Test)",
        "Giàng A Páo, GIÀNG A PÁO, Lò Văn Sơn và Sùng A Phủ (không che Lò Nướng, Lò Vi Sóng, Vàng Bạc, Do A Test).",
        "█████ █ ███, █████ █ ███, ██ ███ ███ và ████ █ ███ (không che Lò Nướng, Lò Vi Sóng, Vàng Bạc, Do A Test).",
        "Dương D Sơn, DƯƠNG D SƠN, Vũ Đức Văn và Đặng D Hải (không che Lò Nướng, Lò Vi Sóng, Vàng Bạc, Do A Test).",
    ),
    (
        "Hồi quy #24: Chặn che nhầm QUAN TRỌNG/Lương Cơ Bản/Tiêu Chí/Thái Lan/Tong Cong vs TÔ THANH HOA/Do Hai Phong/Thái Lan Anh",
        "QUAN TRỌNG: Lương Cơ Bản, Tiêu Chí, Thái Lan, Tong Cong, Phạm Vi, Khong Hop Le vs TÔ THANH HOA, Do Hai Phong, Thái Lan Anh.",
        "QUAN TRỌNG: Lương Cơ Bản, Tiêu Chí, Thái Lan, Tong Cong, Phạm Vi, Khong Hop Le vs ██ █████ ███, ██ ███ █████, ████ ███ ███.",
        "QUAN TRỌNG: Lương Cơ Bản, Tiêu Chí, Thái Lan, Tong Cong, Phạm Vi, Khong Hop Le vs VŨ KHÁNH CHI, Ho Huy Quang, Quốc Hoa Hân.",
    ),
    (
        "Hồi quy #25: Tên viết thường 3-4 âm tiết (nguyễn minh đức, trần thị thu hà, phạm hoàng gia bảo vs đường nguyễn văn linh, vương quốc anh)",
        "gặp nguyễn minh đức, trần thị thu hà và phạm hoàng gia bảo tại đường nguyễn văn linh (vương quốc anh).",
        "gặp ██████ ████ ███, ████ ███ ███ ██ và ████ █████ ███ ███ tại đường nguyễn văn linh (vương quốc anh).",
        "gặp qjxáíq plqk cựf, wuẫq wkỏ wkx kã và skắp krãqj jld eăr tại đường nguyễn văn linh (vương quốc anh).",
    ),
]


from compile_font import FAMILIES as COMPILER_FAMILIES, STYLES as COMPILER_STYLES, font_file_stem


def verify_metadata(font_path, family_key, variant, style_key):
    font = TTFont(str(font_path))
    st = COMPILER_STYLES[style_key]
    os2 = font["OS/2"]
    head = font["head"]
    name_tbl = font["name"]
    errs = []
    if os2.usWeightClass != st["weight"]:
        errs.append(f"usWeightClass={os2.usWeightClass} != {st['weight']}")
    is_italic_fs = bool(os2.fsSelection & 0x01)
    is_italic_mac = bool(head.macStyle & 0x02)
    if is_italic_fs != st["italic"] or is_italic_mac != st["italic"]:
        errs.append(f"italic flags mismatch (fs={is_italic_fs}, mac={is_italic_mac}, exp={st['italic']})")
    is_bold_fs = bool(os2.fsSelection & 0x20)
    is_bold_mac = bool(head.macStyle & 0x01)
    exp_bold = st["weight"] >= 700
    if is_bold_fs != exp_bold or is_bold_mac != exp_bold:
        errs.append(f"bold flags mismatch (fs={is_bold_fs}, mac={is_bold_mac}, exp={exp_bold})")
    disp = COMPILER_FAMILIES[family_key]["display_family"]
    n1 = name_tbl.getDebugName(1) or ""
    n4 = name_tbl.getDebugName(4) or ""
    n6 = name_tbl.getDebugName(6) or ""
    if not n1.startswith(disp) or not n4.startswith(disp):
        errs.append(f"unexpected name1={n1!r} / name4={n4!r} (expected prefix {disp!r})")
    if not n6.startswith(COMPILER_FAMILIES[family_key]["ps_prefix"]):
        errs.append(f"unexpected psName={n6!r}")
    if not st["ribbi"]:
        n16 = name_tbl.getDebugName(16) or ""
        n17 = name_tbl.getDebugName(17) or ""
        if not n16.startswith(disp) or n17 != st["label"]:
            errs.append(f"non-RIBBI typographic names mismatch: id16={n16!r}, id17={n17!r}")
    return errs


def run_style_tests(fam_key, style_key, run_bench=True):
    disp = COMPILER_FAMILIES[fam_key]["display_family"]
    st_label = COMPILER_STYLES[style_key]["label"]
    font_path = DIST_DIR / f"{font_file_stem(fam_key, 'default', style_key)}.ttf"
    mask_path = DIST_DIR / f"{font_file_stem(fam_key, 'mask', style_key)}.ttf"
    spoof_path = DIST_DIR / f"{font_file_stem(fam_key, 'spoof', style_key)}.ttf"

    meta_errs = []
    for var_key, p in [("default", font_path), ("mask", mask_path), ("spoof", spoof_path)]:
        for e in verify_metadata(p, fam_key, var_key, style_key):
            meta_errs.append(f"{p.name}: {e}")

    rev, order = build_reverse_cmap(font_path)
    rev_m, order_m = build_reverse_cmap(mask_path)
    rev_s, order_s = build_reverse_cmap(spoof_path)
    passed = 0
    failed = 0

    print(f"=== HarfBuzz Shaping Tests: {disp} {st_label} ({font_path.stem} — 3 variants) ===")
    if meta_errs:
        for e in meta_errs:
            print(f"[FAIL][META] {e}")
        failed += len(meta_errs)

    for title, text, exp_mask, exp_spoof in TEST_CASES:
        orig, _, orig_tags = shape_to_text(font_path, rev, order, text, "-calt,-ss01,-ss02")
        hl, _, hl_tags = shape_to_text(font_path, rev, order, text, "+calt,-ss01,-ss02")
        masked, _, _ = shape_to_text(font_path, rev, order, text, "+calt,+ss01,-ss02")
        spoofed, _, _ = shape_to_text(font_path, rev, order, text, "+calt,+ss02,-ss01")
        # Verify standalone variants with ZERO --features flags (default calt!)
        standalone_mask, _, _ = shape_to_text(mask_path, rev_m, order_m, text, None)
        standalone_spoof, _, _ = shape_to_text(spoof_path, rev_s, order_s, text, None)

        ok_orig = orig == text and orig_tags == 0
        ok_mask = masked == exp_mask and standalone_mask == exp_mask
        ok_spoof = spoofed == exp_spoof and standalone_spoof == exp_spoof
        ok = ok_orig and ok_mask and ok_spoof

        if not ok:
            print(f"[FAIL] {title} (calt tagged glyphs: {hl_tags})")
            print(f"  ORIG : {orig}")
            print(f"  MASK : {standalone_mask}")
            if not ok_mask:
                print(f"  EXP M: {exp_mask}")
            print(f"  SPOOF: {standalone_spoof}")
            if not ok_spoof:
                print(f"  EXP S: {exp_spoof}")
            failed += 1
        else:
            passed += 1

    bench_str = ""
    if run_bench:
        batch = "\n".join(tc[1] for tc in TEST_CASES) + "\n"
        t0 = time.perf_counter()
        for _ in range(20):
            subprocess.run(
                ["hb-shape", str(spoof_path), "--no-positions"],
                input=batch, text=True, stdout=subprocess.DEVNULL, check=True
            )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        bench_str = f" | 20 batches: {elapsed_ms:.1f} ms"
    print(f"[{disp} {st_label}] Summary: {passed}/{passed + failed} passed (3 variants, metadata OK={not meta_errs}){bench_str}\n")
    return passed, failed


def main():
    args = sys.argv[1:]
    sel_families = [a for a in args if a in COMPILER_FAMILIES] or list(COMPILER_FAMILIES.keys())
    sel_styles = [a for a in args if a in COMPILER_STYLES] or list(COMPILER_STYLES.keys())
    unknown = [a for a in args if a not in COMPILER_FAMILIES and a not in COMPILER_STYLES]
    if unknown:
        print(f"Unknown argument(s): {unknown}. Use families {list(COMPILER_FAMILIES)} and/or styles {list(COMPILER_STYLES)}.")
        sys.exit(2)

    total_passed = 0
    total_failed = 0
    style_runs = 0
    for fk in sel_families:
        fam_styles = COMPILER_FAMILIES[fk]["styles"]
        for sk in sel_styles:
            if sk not in fam_styles:
                continue
            p, f = run_style_tests(fk, sk, run_bench=(sk == "regular"))
            total_passed += p
            total_failed += f
            style_runs += 1
    print(
        f"ALL FAMILIES TOTAL: {total_passed}/{total_passed + total_failed} passed across "
        f"{len(sel_families)} families / {style_runs} family-styles ({style_runs * 3} font variants)"
    )
    sys.exit(0 if total_failed == 0 else 1)


if __name__ == "__main__":
    main()
