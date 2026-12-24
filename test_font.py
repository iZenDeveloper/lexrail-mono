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
]


FAMILIES = {
    "mono": ("Lexrail Mono", "LexrailMono"),
    "sans": ("Lexrail Sans", "LexrailSans"),
    "viet": ("Lexrail Viet", "LexrailViet"),
}


def run_family_tests(fam_key):
    disp, prefix = FAMILIES[fam_key]
    font_path = DIST_DIR / f"{prefix}.ttf"
    mask_path = DIST_DIR / f"{prefix}-Mask.ttf"
    spoof_path = DIST_DIR / f"{prefix}-Spoof.ttf"

    rev, order = build_reverse_cmap(font_path)
    rev_m, order_m = build_reverse_cmap(mask_path)
    rev_s, order_s = build_reverse_cmap(spoof_path)
    passed = 0
    failed = 0

    print(f"=== HarfBuzz Shaping Tests: {disp} ({prefix} — 3 variants) ===\n")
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

        status = "PASS" if ok else "FAIL"
        if not ok:
            print(f"[{status}] {title} (calt tagged glyphs: {hl_tags})")
            print(f"  ORIG : {orig}")
            print(f"  MASK : {standalone_mask}")
            if not ok_mask:
                print(f"  EXP M: {exp_mask}")
            print(f"  SPOOF: {standalone_spoof}")
            if not ok_spoof:
                print(f"  EXP S: {exp_spoof}")
            print()
        else:
            print(f"[{status}] {title} (calt tagged glyphs: {hl_tags})")

        if ok:
            passed += 1
        else:
            failed += 1

    batch = "\n".join(tc[1] for tc in TEST_CASES) + "\n"
    t0 = time.perf_counter()
    for _ in range(20):
        subprocess.run(
            ["hb-shape", str(spoof_path), "--no-positions"],
            input=batch, text=True, stdout=subprocess.DEVNULL, check=True
        )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    print(f"\n[{disp}] Summary: {passed}/{passed + failed} passed (all 3 variants) | 20 batches: {elapsed_ms:.1f} ms\n")
    return passed, failed


def main():
    sel = [a for a in sys.argv[1:] if a in FAMILIES] or list(FAMILIES.keys())
    total_passed = 0
    total_failed = 0
    for fk in sel:
        p, f = run_family_tests(fk)
        total_passed += p
        total_failed += f
    print(f"ALL FAMILIES TOTAL: {total_passed}/{total_passed + total_failed} passed across {len(sel)} families ({len(sel) * 3} font variants)")
    sys.exit(0 if total_failed == 0 else 1)


if __name__ == "__main__":
    main()
