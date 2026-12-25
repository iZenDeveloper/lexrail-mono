#!/usr/bin/env python3
"""
Exhaustive Bulk Vietnamese Name Coverage Scanner for LexrailMono-Mask.ttf
Tests 84,480+ generated 3-syllable Vietnamese full names (40 surnames x 48 middle names x 44 given names,
including single-letter "Ý", "Việt Nam", "Hoàng Mai", "Thành Công", "Hạnh Phúc", "An Toàn", "Trường Giang")
in a single high-speed HarfBuzz pipe and verifies 0 leaked characters!
"""

import subprocess
import sys
import time
from pathlib import Path
from fontTools.ttLib import TTFont

FONT_PATH = Path(__file__).resolve().parent / "dist" / "LexrailMono-Mask.ttf"

SURNAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ",
    "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đinh", "Đào", "Đoàn",
    "Trịnh", "Mai", "Trương", "Cao", "Lâm", "Lưu",
    "Tạ", "Phùng", "Lương", "Chu", "Tăng", "Quách", "Lại", "Nghiêm", "Thái",
    "Châu", "Tống", "Kiều", "Vương", "Triệu", "Khúc",
]

MIDDLES = [
    "Thị", "Văn", "Minh", "Đức", "Quốc", "Gia", "Ngọc", "Thu", "Quang", "Hữu",
    "Thanh", "Phương", "Kim", "Bảo", "Xuân", "Anh", "Thái", "Công", "Đình", "Nhật",
    "Khánh", "Hoài", "Thiên", "Tấn", "Trung", "Trọng", "Mỹ", "Diệu", "Bích", "Hải",
    "Lan", "Thảo", "Tuyết", "Như", "Hoàng", "Thúy", "Hồng", "Tuấn", "Việt", "Mạnh",
    "Tiến", "Duy", "Chí", "Thùy", "Hà", "Hòa", "Thành", "Đại",
]

GIVENS = [
    "An", "Anh", "Bảo", "Bình", "Chi", "Công", "Cường", "Dũng", "Duy", "Đạt",
    "Đức", "Giang", "Hà", "Hải", "Hạnh", "Hiền", "Hoa", "Hùng", "Huy", "Hương",
    "Khải", "Khang", "Khánh", "Khoa", "Khôi", "Kiên", "Lan", "Linh", "Long", "Mai",
    "Minh", "Nam", "Ngân", "Ngọc", "Nhi", "Phong", "Phúc", "Quân", "Sơn", "Thảo",
    "Toàn", "Trang", "Trường", "Ý",
]


from compile_font import FAMILIES as COMPILER_FAMILIES, STYLES as COMPILER_STYLES, font_file_stem

DIST_DIR = Path(__file__).resolve().parent / "dist"


def scan_font(font_path):
    font = TTFont(str(font_path))
    cm = font.getBestCmap()
    mask_gid = font.getGlyphID(cm[ord("█")])
    space_gid = font.getGlyphID(cm[0x20])
    order = font.getGlyphOrder()
    allowed_names = {order[mask_gid], order[space_gid], f"gid{mask_gid}", f"gid{space_gid}"}

    names = [f"{s} {m} {g}" for s in SURNAMES for m in MIDDLES for g in GIVENS]
    extra = [f"{s} Việt Nam" for s in SURNAMES] + [
        "Nguyễn Thị Như Ý",
        "Nguyễn Tiến Thành Công",
        "Lưu Hà Trường Giang",
        "Nguyễn Thị Hoàng Mai",
        "Phạm Thị Hạnh Phúc",
        "Lê Văn An Toàn",
        "Nguyễn Mạnh Trường Sơn",
        "Trần Đại Hòa Bình",
        "NGUYỄN MINH ĐỨC",
        "TRẦN HẢI PHÒNG",
        "TÔN THẤT TÙNG",
        "Nguyen Minh Duc",
        "Le Thi Hoa",
        "Ton That Tung",
        "Tôn Thất Tùng",
        "Trần Hải Phòng",
        "Nguyễn Thị Hải Phòng",
        "Hà Anh Tuấn",
        "Mạc Văn Khoa",
        "Duong Van Tu",
        "DUONG VAN TU",
        "Truong Van An",
        "TRUONG VAN AN",
        "Quan Van Minh",
        "QUAN VAN MINH",
        "Quản Trọng Nghĩa",
        "Đàm Vĩnh Hưng",
        "Dang Van Lam",
        "Giàng A Páo",
        "GIÀNG A PÁO",
        "Lò Văn Sơn",
        "LÒ VĂN SƠN",
        "Sùng A Phủ",
        "Lầu A Sính",
        "Vàng A Tùng",
        "Mùa A Sùng",
        "Hạng A Tủa",
        "TÔ THANH HOA",
        "Tô Thanh Hoa",
        "Do Hai Phong",
        "DO HAI PHONG",
        "nguyễn minh đức",
        "trần thị thu hà",
        "lê văn an",
    ]
    all_names = names + extra
    print(f"Scanning {len(all_names):,} Vietnamese full names via hb-shape ({font_path.name})...")

    t0 = time.perf_counter()
    INTENTIONAL_SAFE = {"Hồ Chí Minh"}
    leaks = []
    preserved_safe = 0
    batch_size = 20000
    for i in range(0, len(all_names), batch_size):
        chunk = all_names[i : i + batch_size]
        out = subprocess.check_output(
            ["hb-shape", str(font_path), "--no-positions", "--no-clusters"],
            input="\n".join(chunk) + "\n",
            text=True,
        )
        lines = out.splitlines()
        assert len(lines) == len(chunk), f"Line count mismatch: {len(lines)} vs {len(chunk)}"
        for name, line in zip(chunk, lines):
            glyphs = line.strip("[]").split("|")
            if any(g not in allowed_names for g in glyphs):
                if name in INTENTIONAL_SAFE:
                    preserved_safe += 1
                else:
                    leaks.append((name, line))

    dt = time.perf_counter() - t0
    checked_people = len(all_names) - len(INTENTIONAL_SAFE)
    pct = 100.0 * (checked_people - len(leaks)) / checked_people
    print(
        f"  Done in {dt:.2f}s: {checked_people - len(leaks):,}/{checked_people:,} person names masked "
        f"({pct:.3f}%), intentional safe preserved={preserved_safe}/{len(INTENTIONAL_SAFE)}, leaks={len(leaks)}"
    )
    if leaks or preserved_safe != len(INTENTIONAL_SAFE):
        for name, line in leaks[:20]:
            print(f"  LEAK: {name!r} -> {line}")
        return False
    return True


def main():
    args = sys.argv[1:]
    all_styles_flag = "--all-styles" in args
    args = [a for a in args if a != "--all-styles"]
    sel_families = [a for a in args if a in COMPILER_FAMILIES] or list(COMPILER_FAMILIES.keys())
    sel_styles = [a for a in args if a in COMPILER_STYLES] or (list(COMPILER_STYLES.keys()) if all_styles_flag else ["regular"])
    unknown = [a for a in args if a not in COMPILER_FAMILIES and a not in COMPILER_STYLES]
    if unknown:
        print(f"Unknown argument(s): {unknown}. Use families {list(COMPILER_FAMILIES)}, styles {list(COMPILER_STYLES)}, or --all-styles.")
        sys.exit(2)

    all_ok = True
    scanned = 0
    for fk in sel_families:
        fam_styles = COMPILER_FAMILIES[fk]["styles"]
        for sk in sel_styles:
            if sk not in fam_styles:
                continue
            font_path = DIST_DIR / f"{font_file_stem(fk, 'mask', sk)}.ttf"
            if not scan_font(font_path):
                all_ok = False
            scanned += 1
    if not all_ok:
        sys.exit(1)
    print(f"PASS: 0 leaked person names across {scanned} Mask font file(s) ({len(sel_families)} families)!")


if __name__ == "__main__":
    main()
