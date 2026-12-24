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


DIST_DIR = Path(__file__).resolve().parent / "dist"
MASK_FONTS = {
    "mono": DIST_DIR / "LexrailMono-Mask.ttf",
    "sans": DIST_DIR / "LexrailSans-Mask.ttf",
    "viet": DIST_DIR / "LexrailViet-Mask.ttf",
}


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
    sel = [a for a in sys.argv[1:] if a in MASK_FONTS] or list(MASK_FONTS.keys())
    all_ok = True
    for fk in sel:
        if not scan_font(MASK_FONTS[fk]):
            all_ok = False
    if not all_ok:
        sys.exit(1)
    print(f"PASS: 0 leaked person names across {len(sel)} font families!")


if __name__ == "__main__":
    main()
