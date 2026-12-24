#!/usr/bin/env python3
"""
Lexrail OpenType Privacy Font Compiler
Compiles Vietnamese PII detection, negative-context inhibition (street/school/order traps),
visual highlighting (calt), solid-block masking (ss01 / standalone Mask), and Vietnamese
length-preserving spoofing (ss02 / standalone Spoof) directly into OpenType GSUB fonts (.ttf + .woff2).

Supported typeface families (all SIL Open Font License 1.1, 100% Vietnamese NFC coverage):
  - sans  : Lexrail Sans  (Neo-grotesque UI Sans, based on Inter — Regular/Medium/SemiBold/Bold/Italic)
  - viet  : Lexrail Viet  (Vietnamese Geometric Sans, based on Be Vietnam Pro — Regular/Medium/SemiBold/Bold/Italic)
  - serif : Lexrail Serif (Vietnamese Editorial/Legal Serif, based on Lora — Regular/Medium/SemiBold/Bold/Italic)
  - code  : Lexrail Code  (Modern Developer Monospace, based on JetBrains Mono — Regular/Medium/SemiBold/Bold/Italic)
  - mono  : Lexrail Mono  (Classic Monospace, based on Liberation Mono — Regular/Bold/Italic)

Zero JavaScript required at runtime — runs inside the browser/OS HarfBuzz/CoreText text shaper.
"""

from concurrent.futures import ProcessPoolExecutor, as_completed
import copy
import os
import sys
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.subset import Subsetter, Options
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph

REPO_DIR = Path(__file__).resolve().parent
VENDOR_DIR = REPO_DIR / "vendor"
OUT_DIR = REPO_DIR / "dist"
LIBERATION_DIR = Path("/usr/share/fonts/truetype/liberation")
FONT_VERSION = "0.7.0"

STYLES = {
    "regular":  {"tag": "Regular",  "label": "Regular",  "weight": 400, "italic": False, "ribbi": True},
    "medium":   {"tag": "Medium",   "label": "Medium",   "weight": 500, "italic": False, "ribbi": False},
    "semibold": {"tag": "SemiBold", "label": "SemiBold", "weight": 600, "italic": False, "ribbi": False},
    "bold":     {"tag": "Bold",     "label": "Bold",     "weight": 700, "italic": False, "ribbi": True},
    "italic":   {"tag": "Italic",   "label": "Italic",   "weight": 400, "italic": True,  "ribbi": True},
}

FAMILIES = {
    "sans": {
        "styles": {
            "regular":  str(VENDOR_DIR / "Inter-Regular.ttf"),
            "medium":   str(VENDOR_DIR / "Inter-Medium.ttf"),
            "semibold": str(VENDOR_DIR / "Inter-SemiBold.ttf"),
            "bold":     str(VENDOR_DIR / "Inter-Bold.ttf"),
            "italic":   str(VENDOR_DIR / "Inter-Italic.ttf"),
        },
        "display_family": "Lexrail Sans",
        "ps_prefix": "LexrailSans",
        "file_prefix": "LexrailSans",
        "keep_kern": True,
    },
    "viet": {
        "styles": {
            "regular":  str(VENDOR_DIR / "BeVietnamPro-Regular.ttf"),
            "medium":   str(VENDOR_DIR / "BeVietnamPro-Medium.ttf"),
            "semibold": str(VENDOR_DIR / "BeVietnamPro-SemiBold.ttf"),
            "bold":     str(VENDOR_DIR / "BeVietnamPro-Bold.ttf"),
            "italic":   str(VENDOR_DIR / "BeVietnamPro-Italic.ttf"),
        },
        "display_family": "Lexrail Viet",
        "ps_prefix": "LexrailViet",
        "file_prefix": "LexrailViet",
        "keep_kern": True,
    },
    "serif": {
        "styles": {
            "regular":  str(VENDOR_DIR / "Lora-Regular.ttf"),
            "medium":   str(VENDOR_DIR / "Lora-Medium.ttf"),
            "semibold": str(VENDOR_DIR / "Lora-SemiBold.ttf"),
            "bold":     str(VENDOR_DIR / "Lora-Bold.ttf"),
            "italic":   str(VENDOR_DIR / "Lora-Italic.ttf"),
        },
        "display_family": "Lexrail Serif",
        "ps_prefix": "LexrailSerif",
        "file_prefix": "LexrailSerif",
        "keep_kern": True,
    },
    "code": {
        "styles": {
            "regular":  str(VENDOR_DIR / "JetBrainsMono-Regular.ttf"),
            "medium":   str(VENDOR_DIR / "JetBrainsMono-Medium.ttf"),
            "semibold": str(VENDOR_DIR / "JetBrainsMono-SemiBold.ttf"),
            "bold":     str(VENDOR_DIR / "JetBrainsMono-Bold.ttf"),
            "italic":   str(VENDOR_DIR / "JetBrainsMono-Italic.ttf"),
        },
        "display_family": "Lexrail Code",
        "ps_prefix": "LexrailCode",
        "file_prefix": "LexrailCode",
        "keep_kern": False,
    },
    "mono": {
        "styles": {
            "regular": str(LIBERATION_DIR / "LiberationMono-Regular.ttf"),
            "bold":    str(LIBERATION_DIR / "LiberationMono-Bold.ttf"),
            "italic":  str(LIBERATION_DIR / "LiberationMono-Italic.ttf"),
        },
        "display_family": "Lexrail Mono",
        "ps_prefix": "LexrailMono",
        "file_prefix": "LexrailMono",
        "keep_kern": False,
    },
}

# Full Vietnamese NFC alphabet + ASCII printable + mask block
VN_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ"
VN_LOWER = "abcdefghijklmnopqrstuvwxyzàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
DIGITS = "0123456789"
ASCII_PRINT = "".join(chr(c) for c in range(0x20, 0x7F))
EXTRA_CHARS = "–—•█\u00A0"
SUBSET_TEXT = ASCII_PRINT + VN_UPPER + VN_LOWER + EXTRA_CHARS

EMAIL_LOCAL_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-"

# Top 40 Vietnamese surnames (~96% population coverage)
VN_SURNAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ",
    "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đinh", "Đào", "Đoàn",
    "Trịnh", "Mai", "Trương", "Cao", "Lâm", "Lưu",
    "Tạ", "Phùng", "Lương", "Chu", "Tăng", "Quách", "Lại", "Nghiêm", "Thái",
    "Châu", "Tống", "Kiều", "Vương", "Triệu", "Khúc"
]

# Geo / Organization prefixes that inhibit Name detection on following capitalized words
# Use explicit 2-word bigrams in all 3 standard Vietnamese casing forms (lower, Sentence, Title)
# so phrases like "Khách hàng Trần Quang Huy" are NEVER inhibited while "Bệnh Viện Nguyễn Tri Phương" IS!
GEO_ORG_INHIBITORS = [
    "đường", "Đường", "phố", "Phố", "ngõ", "Ngõ", "ngách", "hẻm", "Hẻm",
    "quận", "Quận", "huyện", "Huyện", "phường", "Phường", "xã", "Xã",
    "tỉnh", "Tỉnh", "trường", "Trường", "THPT", "THCS", "ĐH",
    "cầu", "Cầu", "chợ", "Chợ", "chùa", "Chùa", "lăng", "Lăng",
    "ngân hàng", "Ngân hàng", "Ngân Hàng",
    "cửa hàng", "Cửa hàng", "Cửa Hàng",
    "nhà hàng", "Nhà hàng", "Nhà Hàng",
    "công ty", "Công ty", "Công Ty",
    "tập đoàn", "Tập đoàn", "Tập Đoàn",
    "bảo tàng", "Bảo tàng", "Bảo Tàng",
    "bệnh viện", "Bệnh viện", "Bệnh Viện",
    "học viện", "Học viện", "Học Viện",
    "TNHH", "TP.", "Q.", "P.", "BV.", "TX."
]

# Phrases ending in "cầu" or "trường" that are NOT bridges/schools (must not inhibit a following person name)
GEO_INHIBITOR_EXCEPTIONS = [
    "yêu cầu", "Yêu cầu", "nhu cầu", "Nhu cầu",
    "toàn cầu", "Toàn cầu", "Toàn Cầu", "địa cầu",
    "thị trường", "Thị trường", "Thị Trường",
    "môi trường", "Môi trường", "hội trường", "Hội trường",
    "công trường", "Công trường", "chiến trường",
]

# Common Vietnamese middle names (used to guard ambiguous static phrases like "Nguyễn Thị Hoàng Mai",
# "Phạm Thị Hạnh Phúc", "Lê Văn An Toàn", "Nguyễn Tiến Thành Công", "Lưu Hà Trường Giang")
VN_MIDDLE_NAMES = [
    "Thị", "Văn", "Minh", "Đức", "Quốc", "Gia", "Ngọc", "Thu", "Quang", "Hữu",
    "Thanh", "Phương", "Kim", "Bảo", "Xuân", "Anh", "Thái", "Công", "Đình", "Nhật",
    "Khánh", "Hoài", "Thiên", "Tấn", "Trung", "Trọng", "Mỹ", "Diệu", "Bích", "Hải",
    "Lan", "Thảo", "Tuyết", "Như", "Hoàng", "Thúy", "Hồng", "Tuấn", "Việt",
    "Mạnh", "Tiến", "Duy", "Chí", "Thùy", "Hà", "Hòa", "Thành", "Đại",
    "Trí", "Bá", "Sỹ", "Sĩ", "Đăng", "Vũ", "Ngân", "Ánh", "Châu", "Trúc",
    "Cẩm", "Thế", "Nhân", "Khải", "Khang", "Linh", "Tú", "An", "Phúc", "Lộc",
    "Tài", "Tâm", "Sơn", "Huy", "Nam", "Vinh", "Hùng", "Dũng", "Cường", "Kiên",
    "Long", "Quân", "Tùng", "Phong", "Thịnh", "Thắng", "Khôi", "Khoa", "Toàn", "Đạt"
]

# Single-letter accented Vietnamese given names (e.g. "Nguyễn Thị Như Ý", "chị Ý", "Nguyễn Á")
VN_SINGLE_NAME_CHARS = "ÝÁÍÚÊÔƠƯ"

# Static non-person capitalized phrases to mark .safe before name detection
# Note: "Hoàng Long" removed (common person name; "công ty Hoàng Long" is handled by GEO_ORG_INHIBITORS)
STATIC_SAFE_PHRASES = [
    "Hồ Chí Minh", "Hà Nội", "Việt Nam", "Hoàng Mai", "Đà Nẵng",
    "Hải Phòng", "Cần Thơ", "Bình Dương", "Đồng Nai", "Hòa Bình",
    "Hòa Phát", "Bạch Mai", "Giải Phóng", "Chương Dương",
    "Minh Bạch", "Bình Thường", "An Toàn", "Thành Công", "Công Khai",
    "Bảo Mật", "Tài Chính", "Công Nghệ", "Thông Tin", "Cộng Hòa",
    "Độc Lập", "Hạnh Phúc", "Chính Phủ", "Quốc Hội", "Ngân Hàng"
]

# Static phrases that double as real Vietnamese names when preceded by an honorific, surname, or middle name
AMBIGUOUS_PERSON_STATIC_PHRASES = {
    "Hoàng Mai", "Hòa Bình", "Bình Dương", "Hòa Phát", "Bạch Mai",
    "Minh Bạch", "Bình Thường", "An Toàn", "Thành Công", "Hạnh Phúc"
}

# Static phrases that only become person names immediately after a surname or honorific (e.g. "Nguyễn Việt Nam")
SURNAME_ONLY_STATIC_PHRASES = {
    "Việt Nam",
}

# Positive honorifics before 1-2 syllable given names (lowercase & Title Case)
HONORIFIC_PREFIXES = [
    "anh", "Anh", "chị", "Chị", "ông", "Ông", "bà", "Bà",
    "em", "Em", "chú", "cô", "bác", "BS.", "TS."
]

# Non-PII number prefixes that inhibit CCCD/Phone/Card detection
# Use explicit multi-word phrases for "đơn" so "Hủy đơn 0987.654.321" still masks the phone number,
# and include "số" variants like "Hóa đơn số 079094012839"!
NON_PII_NUM_PREFIXES = [
    "mã đơn số", "Mã đơn số", "mã đơn", "Mã đơn", "Mã Đơn",
    "vận đơn số", "Vận đơn số", "vận đơn", "Vận đơn", "Vận Đơn",
    "hóa đơn số", "Hóa đơn số", "Hóa Đơn số", "Hóa Đơn Số",
    "hóa đơn", "Hóa đơn", "Hóa Đơn",
    "số đơn", "Số đơn", "Số Đơn",
    "đơn hàng số", "Đơn hàng số", "đơn hàng", "Đơn hàng", "Đơn Hàng",
    "hợp đồng số", "Hợp đồng số", "biên lai số", "Biên lai số",
    "chứng từ số", "Chứng từ số",
    "SKU", "GD", "lô", "mã", "Mã"
]

# Order-like prefixes that may also precede a customer's 10-digit mobile phone ("Đơn hàng: 0987654321")
ORDER_MOBILE_GUARD_PREFIXES = {
    "đơn hàng", "Đơn hàng", "Đơn Hàng",
}

# Bank account prefixes
BANK_PREFIXES = [
    "STK", "TK", "VCB", "MB", "BIDV", "ACB", "TPBank", "VPBank",
    "Techcombank", "VietinBank", "Vietcombank", "Sacombank", "Agribank"
]

# Official Vietnam 3-digit mobile prefixes + Hanoi/HCMC landline
VN_PHONE_PREFIXES = [
    "032", "033", "034", "035", "036", "037", "038", "039",
    "052", "055", "056", "058", "059",
    "070", "076", "077", "078", "079",
    "081", "082", "083", "084", "085", "086", "087", "088", "089",
    "090", "091", "092", "093", "094", "096", "097", "098", "099"
]

# Length-preserving Vietnamese syllable swaps for ss02 Spoof mode (exact same character count!)
SPOOF_WORD_MAP = {
    # Surnames (exact length match)
    "Nguyễn": "Trương", "Trương": "Nghiêm", "Nghiêm": "Nguyễn",
    "Trần": "Phạm", "Phạm": "Đặng", "Đặng": "Đoàn", "Đoàn": "Phan", "Phan": "Đinh", "Đinh": "Trần",
    "Hoàng": "Huỳnh", "Huỳnh": "Dương", "Dương": "Lương", "Lương": "Phùng", "Phùng": "Trịnh", "Trịnh": "Hoàng",
    "Quách": "Triệu", "Triệu": "Vương", "Vương": "Quách",
    "Lê": "Vũ", "Vũ": "Đỗ", "Đỗ": "Hồ", "Hồ": "Lý", "Lý": "Võ", "Võ": "Tạ", "Tạ": "Lê",
    "Ngô": "Bùi", "Bùi": "Đào", "Đào": "Mai", "Mai": "Cao", "Cao": "Lâm", "Lâm": "Lưu", "Lưu": "Chu", "Chu": "Ngô",
    "Thái": "Châu", "Châu": "Tống", "Tống": "Kiều", "Kiều": "Thái",
    # Common middle & given names (exact length match)
    "Văn": "Đức", "Đức": "Bảo", "Bảo": "Hải", "Hải": "Huy", "Huy": "Đạt", "Đạt": "Nam", "Nam": "Sơn", "Sơn": "Văn",
    "Thị": "Thu", "Thu": "Kim", "Kim": "Lan", "Lan": "Hoa", "Hoa": "Chi", "Chi": "Nhi", "Nhi": "Thị",
    "Anh": "Hân", "Hân": "Lộc", "Lộc": "Phú", "Phú": "Tài", "Tài": "Tâm", "Tâm": "Trí", "Trí": "Vân", "Vân": "Anh",
    "Gia": "Hữu", "Hữu": "Duy", "Duy": "Tân", "Tân": "Yến", "Yến": "Gia",
    "Minh": "Tuấn", "Tuấn": "Dũng", "Dũng": "Hùng", "Hùng": "Khoa", "Khoa": "Khôi", "Khôi": "Kiên", "Kiên": "Long", "Long": "Minh",
    "Ngọc": "Thảo", "Thảo": "Linh", "Linh": "Ngân", "Ngân": "Hiền", "Hiền": "Bích", "Bích": "Diệu", "Diệu": "Ngọc",
    "Bình": "Quân", "Quân": "Việt", "Việt": "Vinh", "Vinh": "Phúc", "Phúc": "Mạnh", "Mạnh": "Toàn", "Toàn": "Bình",
    "Quốc": "Công", "Công": "Đình", "Đình": "Nhật", "Nhật": "Xuân", "Xuân": "Tiến", "Tiến": "Thái", "Thái": "Quốc",
    "Trãi": "Khải", "Khải": "Tùng", "Tùng": "Phát", "Phát": "Nhân", "Nhân": "Sang", "Sang": "Trãi",
    "Thủy": "Uyên", "Uyên": "Tiên", "Tiên": "Trâm", "Trâm": "Hạnh", "Hạnh": "Thủy",
    "Quang": "Thanh", "Thanh": "Khánh", "Khánh": "Thành", "Thành": "Trọng", "Trọng": "Trung", "Trung": "Phong", "Phong": "Quang",
    "Hương": "Trang", "Trang": "Quỳnh", "Quỳnh": "Tuyết", "Tuyết": "Hương",
    "Cường": "Khang", "Khang": "Nghĩa", "Nghĩa": "Thắng", "Thắng": "Thịnh", "Thịnh": "Cường",
    "Giang": "Khang",
    "Phương": "Nguyên", "Nguyên": "Trường", "Trường": "Thương", "Thương": "Nguyệt", "Nguyệt": "Phương",
    "Hà": "An", "An": "My", "My": "Vy", "Vy": "Tú", "Tú": "Ly", "Ly": "Hà",
    "Như": "Kim", "Ý": "Á", "Á": "Ý"
}

DIGIT_SPOOF = {"0": "7", "1": "4", "2": "9", "3": "6", "4": "1", "5": "8", "6": "3", "7": "0", "8": "5", "9": "2"}


def clone_glyph_with_underline(font, src_name, dst_name, add_bar=False):
    """Clone a TrueType glyph (decomposing composites & adding a UPEM-scaled underline bar for calt highlight)."""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    src_g = glyf[src_name]
    adv, lsb = hmtx[src_name]

    if not add_bar:
        glyf[dst_name] = copy.deepcopy(src_g)
        hmtx[dst_name] = (adv, lsb)
        return

    upem = font["head"].unitsPerEm
    gset = font.getGlyphSet()
    # Always decompose composites before appending contours (TrueType forbids hybrid composite+contour glyphs)
    rec = DecomposingRecordingPen(gset)
    if src_g.numberOfContours != 0:
        gset[src_name].draw(rec)

    pen = TTGlyphPen(None)
    rec.replay(pen)

    # Crisp clockwise underline bar scaled to unitsPerEm, adapting cleanly to narrow proportional glyphs (i, l, .)
    margin = min(int(round(0.02 * upem)), max(0, int(round(0.12 * adv))))
    x0 = margin
    x1 = max(x0 + max(10, int(round(0.08 * upem))), adv - margin)
    y0 = int(round(-0.125 * upem))
    y1 = int(round(-0.070 * upem))
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()

    new_g = pen.glyph()
    new_g.recalcBounds(glyf)
    glyf[dst_name] = new_g
    new_lsb = new_g.xMin if new_g.numberOfContours > 0 else lsb
    hmtx[dst_name] = (adv, new_lsb)


def ensure_mask_glyph(font):
    """Ensure U+2588 (FULL BLOCK █) exists in the font; synthesize a clean solid redaction block if missing."""
    cmap = font.getBestCmap()
    if 0x2588 in cmap:
        return cmap[0x2588]

    upem = font["head"].unitsPerEm
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_order = list(font.getGlyphOrder())

    gname = "uni2588"
    adv = int(round(0.56 * upem))
    y0 = int(round(-0.14 * upem))
    y1 = int(round(0.78 * upem))

    # Clockwise TrueType outer contour spanning full advance width for seamless solid redaction bars
    pen = TTGlyphPen(None)
    pen.moveTo((0, y0))
    pen.lineTo((0, y1))
    pen.lineTo((adv, y1))
    pen.lineTo((adv, y0))
    pen.closePath()
    g = pen.glyph()
    g.recalcBounds(glyf)

    glyf[gname] = g
    hmtx[gname] = (adv, 0)
    if gname not in glyph_order:
        glyph_order.append(gname)
        font.setGlyphOrder(glyph_order)

    for sub in font["cmap"].tables:
        if sub.isUnicode():
            sub.cmap[0x2588] = gname
    return gname


def gname_seq(cmap, word, suffix="", space_tok="@SPACE"):
    return " ".join(space_tok if ch == " " else cmap[ord(ch)] + suffix for ch in word)


def font_file_stem(family, variant="default", style="regular"):
    """Return canonical output filename stem (backwards-compatible for Regular)."""
    file_pre = FAMILIES[family]["file_prefix"]
    var_suffix = "" if variant == "default" else f"-{variant.capitalize()}"
    style_suffix = "" if style == "regular" else f"-{STYLES[style]['tag']}"
    return f"{file_pre}{var_suffix}{style_suffix}"


def set_font_metadata(font, family_name, ps_family, file_stem, style_key, version=FONT_VERSION):
    """
    Set OFL-compliant OpenType `name`, `OS/2`, and `head` style metadata so multi-weight families
    group properly on macOS/Windows/Linux/CSS while keeping legacy GDI RIBBI compatibility.
    """
    st = STYLES[style_key]
    style_tag = st["tag"]
    style_label = st["label"]
    is_ribbi = st["ribbi"]

    win_family = family_name if is_ribbi else f"{family_name} {style_label}"
    win_subfamily = style_label if is_ribbi else "Regular"
    full_name = family_name if style_key == "regular" else f"{family_name} {style_label}"
    ps_name = f"{ps_family}-{style_tag}"
    unique_id = f"{file_stem}-{version}"
    version_str = f"Version {version}"

    name_tbl = font["name"]
    # Strip any old typographic family/subfamily names (16, 17) so no base-font names leak through
    name_tbl.names = [r for r in name_tbl.names if r.nameID not in (16, 17)]

    id_map = {
        1: win_family,
        2: win_subfamily,
        3: unique_id,
        4: full_name,
        5: version_str,
        6: ps_name,
    }
    seen_ids = set()
    for rec in name_tbl.names:
        if rec.nameID in id_map:
            rec.string = id_map[rec.nameID].encode(rec.getEncoding())
            seen_ids.add(rec.nameID)
    # Ensure Windows Unicode BMP (3, 1, 0x409) records exist for all core IDs
    for nid, val in id_map.items():
        if name_tbl.getName(nid, 3, 1, 0x409) is None:
            name_tbl.setName(val, nid, 3, 1, 0x409)
    # Add Typographic Family/Subfamily (IDs 16/17) for non-RIBBI weights (Medium, SemiBold)
    if not is_ribbi:
        name_tbl.setName(family_name, 16, 3, 1, 0x409)
        name_tbl.setName(style_label, 17, 3, 1, 0x409)

    # Normalize OS/2 weight class & style bits and head.macStyle
    os2 = font["OS/2"]
    os2.usWeightClass = st["weight"]
    fs = os2.fsSelection & ~(0x01 | 0x20 | 0x40)  # Clear ITALIC, BOLD, REGULAR
    if st["italic"]:
        fs |= 0x01
    if st["weight"] >= 700:
        fs |= 0x20
    if not st["italic"] and st["weight"] < 700:
        fs |= 0x40
    os2.fsSelection = fs

    head = font["head"]
    mac = head.macStyle & ~(0x01 | 0x02)  # Clear BOLD, ITALIC
    if st["weight"] >= 700:
        mac |= 0x01
    if st["italic"]:
        mac |= 0x02
    head.macStyle = mac


def build_font(variant="default", family="mono", style="regular", write_fea=None):
    """
    Build one variant & weight/style of a Lexrail privacy font family:
      - family  : 'sans', 'viet', 'serif', 'code', 'mono'
      - style   : 'regular', 'medium', 'semibold', 'bold', 'italic' (per family availability)
      - variant :
          'default' -> calt = Highlight underline, ss01 = Mask, ss02 = Spoof
          'mask'    -> calt = Auto Mask (████) immediately without needing ss01
          'spoof'   -> calt = Auto Spoof (Vietnamese fake names/numbers) immediately without needing ss02
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fam = FAMILIES[family]
    if style not in fam["styles"]:
        raise ValueError(f"Style '{style}' not available for family '{family}' (available: {list(fam['styles'])})")
    base_font_path = fam["styles"][style]
    disp = fam["display_family"]
    ps_pre = fam["ps_prefix"]

    variant_meta = {
        "default": (disp,            ps_pre),
        "mask":    (f"{disp} Mask",  f"{ps_pre}Mask"),
        "spoof":   (f"{disp} Spoof", f"{ps_pre}Spoof"),
    }
    family_name, ps_family = variant_meta[variant]
    file_stem = font_file_stem(family, variant, style)
    out_ttf = OUT_DIR / f"{file_stem}.ttf"
    out_woff2 = OUT_DIR / f"{file_stem}.woff2"
    out_fea = OUT_DIR / f"{file_stem}.fea"
    if write_fea is None:
        write_fea = (style == "regular")

    print(f"\n[{family.upper()}:{style.upper()}:{variant.upper()}] Loading base font: {base_font_path}")
    font = TTFont(base_font_path)

    # 1. Subset base font to ASCII + full Vietnamese NFC + mask block so WOFF2 stays ultra-compact
    options = Options()
    options.layout_features = ["kern"] if fam["keep_kern"] else []
    options.glyph_names = True    # Preserve readable .pii_* / .safe names
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 16, 17]
    subsetter = Subsetter(options=options)
    subsetter.populate(text=SUBSET_TEXT)
    subsetter.subset(font)

    drop_tables = ("GSUB", "GDEF") if fam["keep_kern"] else ("GSUB", "GPOS", "GDEF")
    for tbl in drop_tables:
        if tbl in font:
            del font[tbl]

    # Set distinct OFL-compliant font family/weight/style metadata
    set_font_metadata(font, family_name, ps_family, file_stem, style)

    mask_g = ensure_mask_glyph(font)
    cmap = font.getBestCmap()
    space_gs = list(dict.fromkeys([cmap[0x20], cmap.get(0xA0, cmap[0x20])]))
    space_g = "@SPACE"
    at_g = cmap[ord("@")]
    dot_g = cmap[ord(".")]
    dash_g = cmap[ord("-")]
    plus_g = cmap[ord("+")]
    lparen_g = cmap[ord("(")]
    rparen_g = cmap[ord(")")]

    glyph_order = list(font.getGlyphOrder())
    existing = set(glyph_order)

    def ensure_glyph(src_name, dst_name, add_bar=False):
        if dst_name not in existing:
            clone_glyph_with_underline(font, src_name, dst_name, add_bar=add_bar)
            glyph_order.append(dst_name)
            existing.add(dst_name)

    # 2. Create tagged glyph planes:
    #    - .safe        : visually identical uppercase letters inhibited from Name detection
    #    - .safe_num    : visually identical digits inhibited from Phone/CCCD/Card detection
    #    - .pii_name    : underlined Vietnamese letters (masked in ss01, spoofed in ss02)
    #    - .pii_num     : underlined digits (masked in ss01, digit-shifted in ss02)
    #    - .pii_num_hd  : underlined prefix digits (masked in ss01, preserved in ss02!)
    #    - .pii_email   : underlined email chars (masked in ss01, spoofed in ss02)
    vn_upper_gs = [cmap[ord(c)] for c in VN_UPPER]
    vn_lower_gs = [cmap[ord(c)] for c in VN_LOWER]
    vn_all_gs = vn_upper_gs + vn_lower_gs
    digit_gs = [cmap[ord(c)] for c in DIGITS]
    email_gs = [cmap[ord(c)] for c in EMAIL_LOCAL_CHARS]

    for g in vn_upper_gs:
        ensure_glyph(g, f"{g}.safe", add_bar=False)
    for g in digit_gs:
        ensure_glyph(g, f"{g}.safe_num", add_bar=False)
        ensure_glyph(g, f"{g}.pii_num", add_bar=True)
        ensure_glyph(g, f"{g}.pii_num_hd", add_bar=True)
    for g in vn_all_gs:
        ensure_glyph(g, f"{g}.pii_name", add_bar=True)
    for g in email_gs + [at_g]:
        ensure_glyph(g, f"{g}.pii_email", add_bar=True)

    font.setGlyphOrder(glyph_order)
    print(f"Total glyphs after creating tagged planes: {len(glyph_order)}")

    # 3. Generate Adobe OpenType Feature (.fea) code implementing the 5-phase Vietnamese PII pipeline
    fea = []
    fea.append("languagesystem DFLT dflt;")
    fea.append("languagesystem latn dflt;")
    fea.append("languagesystem latn VIT ;")
    fea.append("")

    # Glyph Classes
    fea.append(f"@SPACE = [{' '.join(space_gs)}];")
    fea.append(f"@VN_UPPER = [{' '.join(vn_upper_gs)}];")
    fea.append(f"@VN_SINGLE_NAME = [{' '.join(cmap[ord(c)] for c in VN_SINGLE_NAME_CHARS)}];")
    fea.append(f"@VN_UPPER_SAFE = [{' '.join(g + '.safe' for g in vn_upper_gs)}];")
    fea.append(f"@VN_LOWER = [{' '.join(vn_lower_gs)}];")
    fea.append(f"@VN_ALL = [{' '.join(vn_all_gs)}];")
    fea.append(f"@VN_ALL_PII = [{' '.join(g + '.pii_name' for g in vn_all_gs)}];")
    fea.append(f"@VN_UPPER_PII = [{' '.join(g + '.pii_name' for g in vn_upper_gs)}];")
    fea.append(f"@VN_LOWER_PII = [{' '.join(g + '.pii_name' for g in vn_lower_gs)}];")
    fea.append(f"@DIGIT = [{' '.join(digit_gs)}];")
    fea.append(f"@DIGIT_SAFE = [{' '.join(g + '.safe_num' for g in digit_gs)}];")
    fea.append(f"@DIGIT_PII = [{' '.join(g + '.pii_num' for g in digit_gs)}];")
    fea.append(f"@DIGIT_PII_HD = [{' '.join(g + '.pii_num_hd' for g in digit_gs)}];")
    fea.append(f"@DIGIT_ANY = [@DIGIT @DIGIT_SAFE @DIGIT_PII @DIGIT_PII_HD];")
    fea.append(f"@EMAIL_CH = [{' '.join(email_gs)}];")
    fea.append(f"@EMAIL_CH_PII = [{' '.join(g + '.pii_email' for g in email_gs)}];")
    fea.append(f"@EMAIL_ALL_PII = [@EMAIL_CH_PII {at_g}.pii_email];")
    fea.append(f"@SEP_PHONE = [{dot_g} {dash_g}];")
    fea.append(f"@PROV_CENTURY = [{' '.join(cmap[ord(c)] for c in '012345')}];")
    fea.append(f"@MOBILE_AFTER_84 = [{' '.join(cmap[ord(c)] for c in '35789')}];")
    fea.append(f"@ALL_PII = [@VN_ALL_PII @DIGIT_PII @DIGIT_PII_HD @EMAIL_ALL_PII];")
    fea.append("")

    # Helper single-substitution lookups invoked by contextual lookups
    fea.append("lookup ToSafeUpper { sub @VN_UPPER by @VN_UPPER_SAFE; } ToSafeUpper;")
    fea.append("lookup ToSafeNum   { sub @DIGIT by @DIGIT_SAFE; } ToSafeNum;")
    fea.append("lookup ToPiiName   { sub @VN_ALL by @VN_ALL_PII; } ToPiiName;")
    fea.append("lookup ToPiiNum    { sub @DIGIT by @DIGIT_PII; } ToPiiNum;")
    fea.append("lookup ToPiiNumHd  { sub @DIGIT by @DIGIT_PII_HD; } ToPiiNumHd;")
    fea.append("lookup ToPiiEmail  { sub @EMAIL_CH by @EMAIL_CH_PII; sub " + at_g + " by " + at_g + ".pii_email; } ToPiiEmail;")
    fea.append("")

    # =========================================================================
    # FEATURE: calt (Core PII Detection + Highlight Underline)
    # =========================================================================
    fea.append("feature calt {")

    # --- Phase 1a: Negative Context Inhibition (Geo/Org prefixes -> .safe) ---
    person_lead_prefixes = list(dict.fromkeys(HONORIFIC_PREFIXES + VN_SURNAMES + VN_MIDDLE_NAMES))
    fea.append("  lookup InhibitGeoOrg1 {")
    for exc in GEO_INHIBITOR_EXCEPTIONS:
        fea.append(f"    ignore sub {gname_seq(cmap, exc)} {space_g} @VN_UPPER';")
    # "Trường" is a very common Vietnamese middle/given name ("Nguyễn Trường Giang", "Trần Trường Sơn")
    truong_seq = gname_seq(cmap, "Trường")
    for pref in person_lead_prefixes:
        fea.append(f"    ignore sub {gname_seq(cmap, pref)} {space_g} {truong_seq} {space_g} @VN_UPPER';")
    for kw in GEO_ORG_INHIBITORS:
        seq = gname_seq(cmap, kw)
        fea.append(f"    sub {seq} {space_g} @VN_UPPER' lookup ToSafeUpper;")
    fea.append("  } InhibitGeoOrg1;")

    # Static non-person phrases ("Hồ Chí Minh", "Hà Nội", "Minh Bạch"...) -> mark first capital .safe
    # Skip inhibition when preceded by an honorific, surname, or middle name ("Nguyễn Thị Hoàng Mai", "Phạm Thị Hạnh Phúc")
    fea.append("  lookup InhibitStaticPhrases {")
    for phrase in STATIC_SAFE_PHRASES:
        words = phrase.split(" ")
        parts = []
        ign_parts = []
        for wi, w in enumerate(words):
            for ci, ch in enumerate(w):
                g = cmap[ord(ch)]
                if wi == 0 and ci == 0 and ch in VN_UPPER:
                    parts.append(f"{g}' lookup ToSafeUpper")
                    ign_parts.append(f"{g}'")
                else:
                    parts.append(g)
                    ign_parts.append(g)
            if wi < len(words) - 1:
                parts.append(space_g)
                ign_parts.append(space_g)
        if phrase in AMBIGUOUS_PERSON_STATIC_PHRASES:
            ign_seq = " ".join(ign_parts)
            for pref in person_lead_prefixes:
                fea.append(f"    ignore sub {gname_seq(cmap, pref)} {space_g} {ign_seq};")
        elif phrase in SURNAME_ONLY_STATIC_PHRASES:
            ign_seq = " ".join(ign_parts)
            for pref in list(dict.fromkeys(HONORIFIC_PREFIXES + VN_SURNAMES)):
                fea.append(f"    ignore sub {gname_seq(cmap, pref)} {space_g} {ign_seq};")
        fea.append(f"    sub {' '.join(parts)};")
    fea.append("  } InhibitStaticPhrases;")

    # Propagate .safe across multi-word street/org/static phrases (including ALL CAPS acronyms like THPT, THCS, TNHH)
    fea.append("  lookup InhibitGeoOrgProp {")
    for wlen in range(1, 7):
        body = " ".join(["@VN_ALL"] * wlen)
        fea.append(f"    sub @VN_UPPER_SAFE {body} {space_g} @VN_UPPER' lookup ToSafeUpper;")
    fea.append(f"    sub @VN_UPPER_SAFE {space_g} @VN_UPPER' lookup ToSafeUpper;")
    fea.append("  } InhibitGeoOrgProp;")

    # Inhibit non-PII numbers after "mã đơn", "hóa đơn số", "đơn hàng", "SKU", etc.
    # NEVER inhibit formatted Vietnam mobile phones (0987.654.321, 098-765-4321, 0987 654 321),
    # and after "đơn hàng", allow 10-digit mobile numbers (0[35789]xxxxxxxx) to be masked as phones!
    g0 = cmap[ord("0")]
    colon_g = cmap[ord(":")]
    fea.append("  lookup InhibitNonPiiNum {")
    # Global formatted-phone exemptions (4-3-3 and 3-3-4 with dot/dash/space)
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT @DIGIT;")
    for kw in NON_PII_NUM_PREFIXES:
        seq = gname_seq(cmap, kw)
        if kw in ORDER_MOBILE_GUARD_PREFIXES:
            # 11+ digit order IDs starting with 0[35789] -> safe; 10-digit contiguous mobile -> do NOT inhibit
            d9 = " ".join(["@DIGIT"] * 9)
            d8 = " ".join(["@DIGIT"] * 8)
            fea.append(f"    sub {seq} {space_g} {g0}' lookup ToSafeNum @MOBILE_AFTER_84 {d9};")
            fea.append(f"    sub {seq} {colon_g} {space_g} {g0}' lookup ToSafeNum @MOBILE_AFTER_84 {d9};")
            fea.append(f"    ignore sub {seq} {space_g} {g0}' @MOBILE_AFTER_84 {d8};")
            fea.append(f"    ignore sub {seq} {colon_g} {space_g} {g0}' @MOBILE_AFTER_84 {d8};")
        fea.append(f"    sub {seq} {space_g} @DIGIT' lookup ToSafeNum;")
        fea.append(f"    sub {seq} {colon_g} {space_g} @DIGIT' lookup ToSafeNum;")
    fea.append("  } InhibitNonPiiNum;")
    fea.append("  lookup InhibitNonPiiNumProp {")
    fea.append("    sub @DIGIT_SAFE @DIGIT' lookup ToSafeNum;")
    fea.append(f"    sub @DIGIT_SAFE {space_g} @DIGIT' lookup ToSafeNum;")
    fea.append(f"    sub @DIGIT_SAFE @SEP_PHONE @DIGIT' lookup ToSafeNum;")
    fea.append("  } InhibitNonPiiNumProp;")

    # --- Phase 2: Email Detection (bidirectional: 1 forward + 1 reverse chaining + trailing dot cleanup!) ---
    fea.append("  lookup DetectEmailSeed {")
    fea.append(f"    sub @EMAIL_CH' lookup ToPiiEmail {at_g}' lookup ToPiiEmail @EMAIL_CH' lookup ToPiiEmail;")
    fea.append("  } DetectEmailSeed;")
    fea.append("  lookup DetectEmailRight {")
    fea.append("    sub @EMAIL_CH_PII @EMAIL_CH' lookup ToPiiEmail;")
    fea.append("  } DetectEmailRight;")
    fea.append("  lookup DetectEmailLeft {")
    fea.append("    rsub @EMAIL_CH' @EMAIL_CH_PII by @EMAIL_CH_PII;")
    fea.append("  } DetectEmailLeft;")
    fea.append("  lookup CleanupEmailTrailingDot {")
    fea.append(f"    ignore sub {dot_g}.pii_email' @EMAIL_CH_PII;")
    fea.append(f"    sub {dot_g}.pii_email' by {dot_g};")
    fea.append("  } CleanupEmailTrailingDot;")

    # --- Phase 3: Payment Card (16 digits: Napas 9704, Visa 4xxx, Mastercard 51-55) ---
    fea.append("  lookup DetectCard {")
    g9, g7, g0, g4, g5 = cmap[ord('9')], cmap[ord('7')], cmap[ord('0')], cmap[ord('4')], cmap[ord('5')]
    card_heads = [
        f"{g9}' lookup ToPiiNumHd {g7}' lookup ToPiiNumHd {g0}' lookup ToPiiNumHd {g4}' lookup ToPiiNumHd",
        f"{g4}' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd",
        f"{g5}' lookup ToPiiNumHd [{cmap[ord('1')]} {cmap[ord('2')]} {cmap[ord('3')]} {cmap[ord('4')]} {cmap[ord('5')]}]' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd"
    ]
    d4 = " ".join(["@DIGIT' lookup ToPiiNum"] * 4)
    d12 = " ".join(["@DIGIT' lookup ToPiiNum"] * 12)
    for hd in card_heads:
        # 4-4-4-4 space separated (bare ' on separator keeps contiguous marked run!)
        fea.append(f"    sub {hd} {space_g}' {d4} {space_g}' {d4} {space_g}' {d4};")
        # 4-4-4-4 dash separated
        fea.append(f"    sub {hd} {dash_g}' {d4} {dash_g}' {d4} {dash_g}' {d4};")
        # 16 contiguous digits
        fea.append(f"    sub {hd} {d12};")
    fea.append("  } DetectCard;")

    # --- Phase 4: Vietnamese Phone Numbers (mobile 03x/05x/07x/08x/09x, +84, landline (024)/(028)) ---
    fea.append("  lookup DetectPhone {")
    d3 = " ".join(["@DIGIT' lookup ToPiiNum"] * 3)
    d4 = " ".join(["@DIGIT' lookup ToPiiNum"] * 4)
    d7 = " ".join(["@DIGIT' lookup ToPiiNum"] * 7)

    # +84 formats
    g8 = cmap[ord('8')]
    fea.append(f"    sub {plus_g} {g8}' lookup ToPiiNumHd {g4}' lookup ToPiiNumHd {space_g}' @MOBILE_AFTER_84' lookup ToPiiNumHd @DIGIT' lookup ToPiiNum @DIGIT' lookup ToPiiNum @SEP_PHONE' {d3} @SEP_PHONE' {d3};")
    fea.append(f"    sub {plus_g} {g8}' lookup ToPiiNumHd {g4}' lookup ToPiiNumHd {space_g}' @MOBILE_AFTER_84' lookup ToPiiNumHd @DIGIT' lookup ToPiiNum @DIGIT' lookup ToPiiNum {space_g}' {d3} {space_g}' {d3};")
    fea.append(f"    sub {plus_g} {g8}' lookup ToPiiNumHd {g4}' lookup ToPiiNumHd @MOBILE_AFTER_84' lookup ToPiiNumHd {' '.join(['@DIGIT\' lookup ToPiiNum']*8)};")

    # Landline (024) 3856-1234 / (028) 3822 9988
    g2 = cmap[ord('2')]
    for last_area in ('4', '8'):
        ga = cmap[ord(last_area)]
        fea.append(f"    sub {lparen_g} {g0}' lookup ToPiiNumHd {g2}' lookup ToPiiNumHd {ga}' lookup ToPiiNumHd {rparen_g}' {space_g}' {d4} @SEP_PHONE' {d4};")
        fea.append(f"    sub {lparen_g} {g0}' lookup ToPiiNumHd {g2}' lookup ToPiiNumHd {ga}' lookup ToPiiNumHd {rparen_g}' {space_g}' {d4} {space_g}' {d4};")

    # All 36 official Vietnam mobile prefixes
    for pre in VN_PHONE_PREFIXES:
        p_hd = " ".join(f"{cmap[ord(c)]}' lookup ToPiiNumHd" for c in pre)
        p_ign = f"{cmap[ord(pre[0])]}' {cmap[ord(pre[1])]} {cmap[ord(pre[2])]}"
        # 4-3-3 dot/dash: 0987.654.321
        fea.append(f"    sub {p_hd} @DIGIT' lookup ToPiiNum @SEP_PHONE' {d3} @SEP_PHONE' {d3};")
        # 4-3-3 space: 0987 654 321
        fea.append(f"    sub {p_hd} @DIGIT' lookup ToPiiNum {space_g}' {d3} {space_g}' {d3};")
        # 3-3-4 dot/dash: 098-765-4321
        fea.append(f"    sub {p_hd} @SEP_PHONE' {d3} @SEP_PHONE' {d4};")
        # 3-3-4 space: 098 765 4321
        fea.append(f"    sub {p_hd} {space_g}' {d3} {space_g}' {d4};")
        # 10 contiguous digits (must NOT be followed by another digit — avoids eating 12-digit CCCD like 079094012839!)
        fea.append(f"    ignore sub {p_ign} {' '.join(['@DIGIT']*7)} @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} {d7};")
    fea.append("  } DetectPhone;")

    # --- Phase 5: Vietnamese CCCD (12 digits: 0[0-9][0-9][0-5] + 8 digits) ---
    fea.append("  lookup DetectCCCD {")
    d8 = " ".join(["@DIGIT' lookup ToPiiNum"] * 8)
    fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT @PROV_CENTURY {' '.join(['@DIGIT']*8)};")
    fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT @PROV_CENTURY {' '.join(['@DIGIT']*8)} @DIGIT_ANY;")
    fea.append(f"    sub {g0}' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @PROV_CENTURY' lookup ToPiiNumHd {d8};")
    fea.append("  } DetectCCCD;")

    # --- Phase 6: Vietnamese Bank Account (8-16 digits after STK / Bank keyword) ---
    fea.append("  lookup DetectBankSeed {")
    d6_plain = " ".join(["@DIGIT' lookup ToPiiNum"] * 6)
    for kw in BANK_PREFIXES:
        seq = gname_seq(cmap, kw)
        fea.append(f"    sub {seq} {space_g} @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd {d6_plain};")
        fea.append(f"    sub {seq} {cmap[ord(':')]} {space_g} @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd {d6_plain};")
    fea.append("  } DetectBankSeed;")
    fea.append("  lookup DetectBankProp {")
    fea.append("    sub @DIGIT_PII @DIGIT' lookup ToPiiNum;")
    fea.append("  } DetectBankProp;")

    # --- Phase 7: Vietnamese License Plates (e.g. 29A-123.45, 51G-88888, 29B1-234.56) ---
    fea.append("  lookup DetectPlate {")
    g_nz = f"[{' '.join(cmap[ord(c)] for c in '123456789')}]"
    g_az = f"[{' '.join(cmap[ord(c)] for c in 'ABCDEFGHKLMNPSTUVXYZ')}]"
    fea.append(f"    sub {g_nz} @DIGIT {g_az} {dash_g} {d3} {dot_g}' @DIGIT' lookup ToPiiNum @DIGIT' lookup ToPiiNum;")
    fea.append(f"    sub {g_nz} @DIGIT {g_az} @DIGIT {dash_g} {d3} {dot_g}' @DIGIT' lookup ToPiiNum @DIGIT' lookup ToPiiNum;")
    fea.append(f"    sub {g_nz} @DIGIT {g_az} {dash_g} {d4} @DIGIT' lookup ToPiiNum;")
    fea.append("  } DetectPlate;")

    # --- Phase 8: Vietnamese Full Names (40 Surnames + 1..3 Capitalized Syllables + Single-letter Ý/Á + Honorifics) ---
    fea.append("  lookup DetectNameSurname {")
    for sur in VN_SURNAMES:
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        # Only trigger when followed by space + capitalized Vietnamese word (not .safe!) or single-letter name (Ý, Á...)
        fea.append(f"    sub {tagged} {space_g} @VN_UPPER @VN_LOWER;")
        fea.append(f"    sub {tagged} {space_g} @VN_SINGLE_NAME;")
    fea.append("  } DetectNameSurname;")

    # Honorific + Capitalized Name ("anh Minh", "chị Hoa", "chị Ý")
    fea.append("  lookup DetectNameHonorific {")
    for hon in HONORIFIC_PREFIXES:
        seq = gname_seq(cmap, hon)
        fea.append(f"    sub {seq} {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
        fea.append(f"    ignore sub {seq} {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
        fea.append(f"    sub {seq} {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    fea.append("  } DetectNameHonorific;")

    # Propagate .pii_name across current syllable, then hop across space to next capitalized syllable (up to 4-syllable full names, incl. single-letter Ý/Á!)
    fea.append("  lookup PropagateNameSyllable1 {")
    fea.append("    sub @VN_ALL_PII @VN_LOWER' lookup ToPiiName;")
    fea.append("  } PropagateNameSyllable1;")
    fea.append("  lookup HopNameWord2 {")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
    fea.append(f"    ignore sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    fea.append("  } HopNameWord2;")
    fea.append("  lookup PropagateNameSyllable2 {")
    fea.append("    sub @VN_ALL_PII @VN_LOWER' lookup ToPiiName;")
    fea.append("  } PropagateNameSyllable2;")
    fea.append("  lookup HopNameWord3 {")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
    fea.append(f"    ignore sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    fea.append("  } HopNameWord3;")
    fea.append("  lookup PropagateNameSyllable3 {")
    fea.append("    sub @VN_ALL_PII @VN_LOWER' lookup ToPiiName;")
    fea.append("  } PropagateNameSyllable3;")
    fea.append("  lookup HopNameWord4 {")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
    fea.append(f"    ignore sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
    fea.append(f"    sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    fea.append("  } HopNameWord4;")
    fea.append("  lookup PropagateNameSyllable4 {")
    fea.append("    sub @VN_ALL_PII @VN_LOWER' lookup ToPiiName;")
    fea.append("  } PropagateNameSyllable4;")

    # Pre-declare single-sub target lookups used by Spoof Vietnamese syllable swaps & Email domain/TLD swaps
    target_chars = sorted(set("".join(SPOOF_WORD_MAP.values())))
    for ch in target_chars:
        g_dst = cmap[ord(ch)]
        fea.append(f"lookup To_{g_dst} {{ sub @VN_ALL_PII by {g_dst}; }} To_{g_dst};")

    EMAIL_DOMAIN_SWAPS = {
        "gmail": "yahoo", "yahoo": "gmail",
        "icloud": "proton", "proton": "icloud",
        "outlook": "hotmail", "hotmail": "outlook",
        "fpt": "vtc", "vtc": "fpt",
        "vnpt": "vina", "vina": "vnpt",
        "viettel": "mobifon", "mobifon": "viettel",
        "congty": "vnmail", "vnmail": "congty",
        "vcb": "acb", "acb": "vcb",
        "bidv": "mbvn", "mbvn": "bidv",
    }
    EMAIL_TLDS = [
        "com.vn", "edu.vn", "gov.vn", "org.vn", "net.vn",
        "vn", "com", "net", "org", "edu", "gov", "io", "co", "ai", "dev", "app", "info", "biz",
    ]
    email_target_chars = sorted(set("".join(EMAIL_DOMAIN_SWAPS.values()) + "".join(EMAIL_TLDS)))
    for ch in email_target_chars:
        g_dst = cmap[ord(ch)]
        fea.append(f"lookup To_em_{g_dst} {{ sub @EMAIL_CH_PII by {g_dst}; }} To_em_{g_dst};")
    fea.append("")

    # Phonetic class-preserving email letter map (vowels->vowels, consonants->common consonants)
    EMAIL_CHAR_SPOOF = {
        "a": "e", "e": "i", "i": "o", "o": "u", "u": "a", "y": "i",
        "b": "d", "d": "g", "g": "h", "h": "k", "k": "l", "l": "m",
        "m": "n", "n": "p", "p": "r", "r": "s", "s": "t", "t": "v",
        "v": "c", "c": "b",
        "f": "p", "j": "k", "q": "t", "w": "v", "x": "s", "z": "n",
    }

    # Helper builder for Mask and Spoof lookup bodies (reused in calt for standalone variants and ss01/ss02 for default)
    def append_mask_lookup(lines, indent="  "):
        lines.append(f"{indent}lookup ApplyMaskBlock {{")
        lines.append(f"{indent}  sub @ALL_PII by {mask_g};")
        lines.append(f"{indent}}} ApplyMaskBlock;")

    def append_spoof_lookups(lines, indent="  "):
        lines.append(f"{indent}lookup SpoofVNSyllables {{")
        for src, dst in sorted(SPOOF_WORD_MAP.items(), key=lambda kv: (-len(kv[0]), kv[0])):
            if len(src) != len(dst):
                continue
            ign_parts = [f"{cmap[ord(src[0])]}.pii_name'"] + [f"{cmap[ord(c)]}.pii_name" for c in src[1:]]
            lines.append(f"{indent}  ignore sub {' '.join(ign_parts)} @VN_LOWER_PII;")
            parts = []
            for s_ch, d_ch in zip(src, dst):
                s_g = cmap[ord(s_ch)] + ".pii_name"
                d_g = cmap[ord(d_ch)]
                parts.append(f"{s_g}' lookup To_{d_g}")
            lines.append(f"{indent}  sub {' '.join(parts)};")
        lines.append(f"{indent}}} SpoofVNSyllables;")

        # Swap common email domains (exact-length) and preserve authentic TLDs (.vn, .com, .com.vn, etc.)
        lines.append(f"{indent}lookup SpoofEmailDomains {{")
        for src, dst in EMAIL_DOMAIN_SWAPS.items():
            if len(src) != len(dst):
                continue
            parts = []
            for s_ch, d_ch in zip(src, dst):
                s_g = cmap[ord(s_ch)] + ".pii_email"
                d_g = cmap[ord(d_ch)]
                parts.append(f"{s_g}' lookup To_em_{d_g}")
            lines.append(f"{indent}  sub {at_g}.pii_email {' '.join(parts)} {dot_g}.pii_email;")
        for tld in EMAIL_TLDS:
            ign_parts = [f"{cmap[ord(tld[0])]}.pii_email'"] + [f"{cmap[ord(c)]}.pii_email" for c in tld[1:]]
            lines.append(f"{indent}  ignore sub {dot_g}.pii_email {' '.join(ign_parts)} @EMAIL_CH_PII;")
            parts = [f"{cmap[ord(c)]}.pii_email' lookup To_em_{cmap[ord(c)]}" for c in tld]
            lines.append(f"{indent}  sub {dot_g}.pii_email {' '.join(parts)};")
        lines.append(f"{indent}}} SpoofEmailDomains;")

        lines.append(f"{indent}lookup SpoofFallbackLetters {{")
        for d in DIGITS:
            dg = cmap[ord(d)]
            sg = cmap[ord(DIGIT_SPOOF[d])]
            lines.append(f"{indent}  sub {dg}.pii_num_hd by {dg};")
            lines.append(f"{indent}  sub {dg}.pii_num by {sg};")
        upper_rot = VN_UPPER[3:] + VN_UPPER[:3]
        lower_rot = VN_LOWER[3:] + VN_LOWER[:3]
        for a, b in zip(VN_UPPER, upper_rot):
            lines.append(f"{indent}  sub {cmap[ord(a)]}.pii_name by {cmap[ord(b)]};")
        for a, b in zip(VN_LOWER, lower_rot):
            lines.append(f"{indent}  sub {cmap[ord(a)]}.pii_name by {cmap[ord(b)]};")
        lines.append(f"{indent}  sub {at_g}.pii_email by {at_g};")
        lines.append(f"{indent}  sub {dot_g}.pii_email by {dot_g};")
        lines.append(f"{indent}  sub {dash_g}.pii_email by {dash_g};")
        lines.append(f"{indent}  sub {cmap[ord('_')]}.pii_email by {cmap[ord('_')]};")
        for ch, dst_ch in EMAIL_CHAR_SPOOF.items():
            lines.append(f"{indent}  sub {cmap[ord(ch)]}.pii_email by {cmap[ord(dst_ch)]};")
            lines.append(f"{indent}  sub {cmap[ord(ch.upper())]}.pii_email by {cmap[ord(dst_ch.upper())]};")
        for d in DIGITS:
            lines.append(f"{indent}  sub {cmap[ord(d)]}.pii_email by {cmap[ord(DIGIT_SPOOF[d])]};")
        lines.append(f"{indent}}} SpoofFallbackLetters;")

    # For standalone 'mask' / 'spoof' fonts, execute Mask / Spoof right inside default `calt`!
    if variant == "mask":
        append_mask_lookup(fea)
    elif variant == "spoof":
        append_spoof_lookups(fea)

    fea.append("} calt;")
    fea.append("")

    # For default multi-mode font, expose ss01 (Mask) and ss02 (Spoof) as selectable CSS stylistic sets
    if variant == "default":
        fea.append("feature ss01 {")
        append_mask_lookup(fea)
        fea.append("} ss01;")
        fea.append("")
        fea.append("feature ss02 {")
        append_spoof_lookups(fea)
        fea.append("} ss02;")

    # Move the To_* single-sub definitions BEFORE `feature calt {` so feaLib resolves them when referenced inside calt!
    fea_text = "\n".join(fea) + "\n"
    # Extract To_* lines and place them right before `feature calt {`
    to_lines = [ln for ln in fea if ln.startswith("lookup To_")]
    other_lines = [ln for ln in fea if not ln.startswith("lookup To_")]
    calt_idx = other_lines.index("feature calt {")
    ordered_lines = other_lines[:calt_idx] + to_lines + [""] + other_lines[calt_idx:]
    fea_text = "\n".join(ordered_lines) + "\n"

    if write_fea:
        out_fea.write_text(fea_text, encoding="utf-8")
        print(f"Generated OpenType feature file: {out_fea} ({len(fea_text):,} chars)")

    # 4. Compile .fea into OpenType GSUB table
    addOpenTypeFeaturesFromString(font, fea_text)

    # Save TTF
    font.save(str(out_ttf))
    ttf_size = out_ttf.stat().st_size

    # Save WOFF2 (Brotli-compressed web font)
    font.flavor = "woff2"
    font.save(str(out_woff2))
    woff2_size = out_woff2.stat().st_size

    print(f"  TTF:   {out_ttf.name} ({ttf_size / 1024:.1f} KB) | WOFF2: {out_woff2.name} ({woff2_size / 1024:.1f} KB)")
    return str(out_ttf), str(out_woff2)


def _build_task(task):
    fam_key, style_key, var_key, write_fea = task
    return build_font(variant=var_key, family=fam_key, style=style_key, write_fea=write_fea)


if __name__ == "__main__":
    all_families = list(FAMILIES.keys())
    all_styles = list(STYLES.keys())
    all_variants = ["default", "mask", "spoof"]

    args = []
    write_all_fea = False
    serial = False
    for a in sys.argv[1:]:
        if a == "--all-fea":
            write_all_fea = True
        elif a == "--serial":
            serial = True
        else:
            args.append(a)

    sel_families = [a for a in args if a in FAMILIES] or all_families
    sel_styles = [a for a in args if a in STYLES] or all_styles
    sel_variants = [a for a in args if a in all_variants] or all_variants
    unknown = [a for a in args if a not in FAMILIES and a not in STYLES and a not in all_variants]
    if unknown:
        print(
            f"Unknown argument(s): {unknown}.\n"
            f"Use families {all_families}, styles {all_styles}, variants {all_variants}, "
            f"or flags [--all-fea] [--serial]."
        )
        sys.exit(2)

    tasks = []
    for fam_key in sel_families:
        fam_styles = FAMILIES[fam_key]["styles"]
        for style_key in sel_styles:
            if style_key not in fam_styles:
                continue
            for var_key in sel_variants:
                w_fea = True if write_all_fea else (style_key == "regular")
                tasks.append((fam_key, style_key, var_key, w_fea))

    print(f"Compiling {len(tasks)} Lexrail font variant(s) across {len(sel_families)} family/families...")
    if serial or len(tasks) <= 2:
        for t in tasks:
            _build_task(t)
    else:
        workers = min(os.cpu_count() or 2, 6, len(tasks))
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_build_task, t) for t in tasks]
            for fut in as_completed(futs):
                fut.result()
    print(f"\nDone! Compiled {len(tasks)} font variant(s) into {OUT_DIR}")
