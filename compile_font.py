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

from fontTools.ttLib import TTFont, woff2
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.subset import Subsetter, Options
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph

REPO_DIR = Path(__file__).resolve().parent
VENDOR_DIR = REPO_DIR / "vendor"
OUT_DIR = REPO_DIR / "dist"
LIBERATION_DIR = Path("/usr/share/fonts/truetype/liberation")
FONT_VERSION = "0.8.0"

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

def strip_vn_accents(s):
    """Strip Vietnamese diacritics (preserving exact character length, mapping đ/Đ -> d/D)."""
    out = []
    for ch in unicodedata.normalize("NFD", s):
        if unicodedata.combining(ch):
            continue
        if ch == "đ":
            out.append("d")
        elif ch == "Đ":
            out.append("D")
        else:
            out.append(ch)
    return "".join(out)


# Tier 1 Vietnamese surnames: unambiguous accented surnames (original top 40 + safe extended + unambiguous minority surnames)
# Matched before any capitalized syllable (Title Case or ALL CAPS).
VN_SURNAMES = [
    # Original top 40
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ",
    "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý", "Đinh", "Đào", "Đoàn",
    "Trịnh", "Mai", "Trương", "Cao", "Lâm", "Lưu",
    "Tạ", "Phùng", "Lương", "Chu", "Tăng", "Quách", "Lại", "Nghiêm", "Thái",
    "Châu", "Tống", "Kiều", "Vương", "Triệu", "Khúc",
    # Safe extended Vietnamese surnames (+23)
    "Tôn", "Hà", "Mạc", "Thạch", "Khuất", "Diệp", "Bành", "Nhâm",
    "Sầm", "Khổng", "Doãn", "Đổng", "Lữ", "Lã", "Uông", "Tào",
    "Ngụy", "Nhữ", "Thiều", "Ưng", "Âu", "Chử", "Đới", "Khương",
    # Unambiguous ethnic minority surnames (+3)
    "Giàng", "Sùng", "Thào",
]

# Tier 2 guarded accented surnames: rarer surnames & minority surnames that double as common Vietnamese nouns/verbs
# (e.g. Quản Lý, Tiêu Chuẩn, Biện Pháp, Phí Dịch Vụ, Trình Duyệt, Đàm Phán, Nông Nghiệp, Tô Màu, Lò Nướng, Vàng Bạc).
# Only matched when followed by a known Vietnamese middle/given word (@SPACE_VNEXT / @SPACE_VNEXT_CAPS) or H'Mông "A"!
VN_SURNAMES_GUARDED = [
    "Quản", "Tiêu", "Biện", "Phí", "Trình", "Đàm", "Hứa", "Nông", "Tô",
    "Cấn", "Thân", "Đậu", "Tưởng", "Mẫn", "Trác", "Cù", "Lãnh", "Mạch",
    "Ninh", "Trầm", "Lục", "Kha", "Vòng",
    # Ethnic minority surnames that collide with everyday nouns
    "Lò", "Vàng", "Lầu", "Mùa", "Hạng", "Hờ", "Vừ",
]

# H'Mông / highland ethnic minority surnames that frequently take the single-letter middle name "A"
# (e.g. "Giàng A Páo", "Sùng A Phủ", "Thào A Páo", "Lầu A Sính", "Vàng A Tùng", "Mùa A Sùng", "Hạng A Tủa", "Vừ A Dính")
HMONG_A_SURNAMES = [
    "Giàng", "Sùng", "Thào", "Lầu", "Vàng", "Mùa", "Hạng", "Hờ", "Vừ",
    "Giang", "Sung", "Thao", "Lau", "Vang", "Mua", "Hang",
]

# Unaccented ASCII surnames that are unmistakably Vietnamese (zero English or Vietnamese UI word collisions)
ASCII_SURNAMES_DISTINCT = [
    "Nguyen", "Tran", "Pham", "Hoang", "Huynh", "Phan", "Bui", "Ngo",
    "Duong", "Doan", "Truong", "Phung", "Luong", "Quach", "Nghiem",
    "Chau", "Vuong", "Khuc", "Khuat", "Diep", "Khuong",
]

# Short, English-colliding, or unaccented-UI-colliding ASCII surnames
# (e.g. "Do", "Le", "Mac", "Ton", "Dang" [Dang Nhap], "Dinh" [Dinh Dang], "Luu" [Luu Tru], "Dao" [Dao Tao],
# "Lam" [Lam Viec], "Trinh" [Trinh Duyet], "Quan" [Quan Ly], "Tong" [Tong Cong], "Khong" [Khong Hop Le],
# "Thao" [Thao Tac], "Thieu" [Thieu Thong Tin], "Nguy" [Nguy Hiem], "Nhu" [Nhu Cau], "Kieu" [Kieu Du Lieu]).
# Only matched when the immediately following word is a known Vietnamese middle/given word!
ASCII_SURNAMES_GUARDED = [
    "Le", "Vu", "Vo", "Do", "Ho", "Ly", "Ta", "Mai", "Cao", "Chu", "Tang",
    "Lai", "Thai", "Ha", "To", "Ton", "Mac", "Dang", "Dinh", "Dao", "Trinh",
    "Lam", "Luu", "Dam", "Sam", "Can", "Phi", "Than", "Lu", "La", "Tao",
    "Man", "Ung", "Au", "Cu", "Doi", "Luc", "Kha", "Nong", "Hua", "Tieu",
    "Quan", "Dau", "Dong", "Tuong", "Trac", "Bien", "Lanh", "Mach", "Ninh",
    "Tram", "Vong", "Lo", "Vang", "Lau", "Mua", "Hang", "Giang", "Sung",
    "Tong", "Kieu", "Trieu", "Banh", "Nham", "Khong", "Uong", "Nguy",
    "Nhu", "Thieu", "Thao", "Thach",
]

# Common unaccented Vietnamese middle/given words used to validate ASCII_SURNAMES_GUARDED
# (strictly excluding English stopwords like An, To, Do, My, In, At, By, Of, No, On, Or, So and UI colliding "Ly")
ASCII_VN_NEXT_WORDS = [
    "Thi", "Van", "Minh", "Duc", "Quoc", "Gia", "Ngoc", "Thu", "Quang", "Huu",
    "Thanh", "Phuong", "Kim", "Bao", "Xuan", "Anh", "Thai", "Cong", "Dinh", "Nhat",
    "Khanh", "Hoai", "Thien", "Tan", "Trung", "Trong", "Dieu", "Bich", "Hai", "Lan",
    "Thao", "Tuyet", "Nhu", "Hoang", "Thuy", "Hong", "Tuan", "Viet", "Manh", "Tien",
    "Duy", "Chi", "Ha", "Hoa", "Dai", "Tri", "Ba", "Sy", "Si", "Dang", "Ngan",
    "Linh", "Tu", "Phuc", "Loc", "Tai", "Tam", "Son", "Huy", "Nam", "Vinh", "Hung",
    "Dung", "Cuong", "Kien", "Long", "Quan", "Tung", "Phong", "Thinh", "Thang",
    "Khoi", "Khoa", "Toan", "Dat", "Huong", "Trang", "Quynh", "Giang", "Hien",
    "Nhi", "Yen", "Khai", "Khang", "Nguyen", "Truong", "Thuong", "Nguyet", "Tram",
    "Uyen", "Hanh", "Phat", "Nhan", "Sang", "That", "Nu", "Phuoc", "Nghia", "Binh",
    "Tuyen", "Loan", "Oanh", "Vy", "Khue", "Chau", "Truc", "Cam", "The",
    "Vu", "Quyen", "Loi", "Lam", "Kiem", "Hiep", "Phu", "Hao",
]

# High-precision lowercase Vietnamese name support (3-4 syllable names like "nguyễn minh đức", "trần thị thu hà")
# Strictly limited to unambiguous accented lowercase surnames followed by a core lowercase Vietnamese middle name + given name,
# inhibited after lowercase geo/org prefixes ("đường nguyễn văn linh") and stopping before Vietnamese prose function words ("tại", "và", "đang"...).
VN_LOWER_SURNAMES = [
    "nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ",
    "đặng", "bùi", "đỗ", "ngô", "dương", "đinh", "trịnh", "trương",
    "phùng", "quách", "tống", "kiều", "vương", "khúc", "khuất", "giàng",
]
VN_LOWER_MIDDLES = [
    "thị", "văn", "minh", "đức", "quốc", "gia", "ngọc", "thu", "quang", "hữu",
    "thanh", "phương", "kim", "bảo", "xuân", "anh", "hoài", "thiên", "tấn",
    "trung", "trọng", "khánh", "diệu", "bích", "hải", "lan", "thảo", "tuyết",
    "như", "hoàng", "thúy", "hồng", "tuấn", "việt", "mạnh", "tiến", "duy",
    "thùy", "hà", "hòa", "thành", "vĩnh", "thất",
]
VN_LOWER_GEO_PREFIXES = [
    "đường", "phố", "ngõ", "hẻm", "quận", "huyện", "phường", "xã", "tỉnh",
    "trường", "cầu", "chợ", "chùa", "lăng", "ngân hàng", "cửa hàng", "nhà hàng",
    "công ty", "tập đoàn", "bảo tàng", "bệnh viện", "học viện", "thành phố", "tp.",
]
VN_LOWER_STOPWORDS = [
    "tại", "ở", "và", "của", "cho", "với", "là", "đã", "đang", "sẽ", "có",
    "không", "được", "trong", "khi", "từ", "đến", "về", "vào", "ra", "lên",
    "xuống", "đi", "để", "nên", "nhưng", "mà", "thì", "hay", "hoặc", "bị",
    "vừa", "cũng", "đều", "rất", "này", "đó", "kia", "sống", "làm", "học",
    "mua", "bán", "gửi", "gọi", "nhắn", "hỏi", "nói", "báo", "nhận", "trả",
    "hủy", "xem", "bằng", "theo", "trên", "dưới", "giữa", "sau", "trước",
    "cùng", "hơn", "nhất", "rồi", "vẫn", "chưa", "còn", "nhiều", "một", "hai",
]

# Person-role prefixes that turn a following org keyword into a PERSON reference instead of an org name
# e.g. "Chủ cửa hàng Lê Thị Hoa", "Giám đốc công ty Nguyễn Văn An", "Chủ tịch tập đoàn Phạm Minh Đức"
PERSON_ROLE_PREFIXES = [
    # Multi-word roles FIRST so "Chủ tịch" marks space after "tịch" rather than after "Chủ"
    "chủ tịch", "Chủ tịch", "Chủ Tịch", "CHỦ TỊCH",
    "chủ sở hữu", "Chủ sở hữu", "Chủ Sở Hữu", "CHỦ SỞ HỮU",
    "giám đốc", "Giám đốc", "Giám Đốc", "GIÁM ĐỐC",
    "quản lý", "Quản lý", "Quản Lý", "QUẢN LÝ",
    "nhân viên", "Nhân viên", "Nhân Viên", "NHÂN VIÊN",
    "trưởng phòng", "Trưởng phòng", "Trưởng Phòng", "TRƯỞNG PHÒNG",
    "phó phòng", "Phó phòng", "Phó Phòng", "PHÓ PHÒNG",
    "hiệu trưởng", "Hiệu trưởng", "Hiệu Trưởng", "HIỆU TRƯỞNG",
    "giáo viên", "Giáo viên", "Giáo Viên", "GIÁO VIÊN",
    "sinh viên", "Sinh viên", "Sinh Viên", "SINH VIÊN",
    "học sinh", "Học sinh", "Học Sinh", "HỌC SINH",
    "bác sĩ", "Bác sĩ", "Bác Sĩ", "BÁC SĨ",
    "bệnh nhân", "Bệnh nhân", "Bệnh Nhân", "BỆNH NHÂN",
    "kế toán", "Kế toán", "Kế Toán", "KẾ TOÁN",
    "đại diện", "Đại diện", "Đại Diện", "ĐẠI DIỆN",
    "bảo vệ", "Bảo vệ", "Bảo Vệ", "BẢO VỆ",
    "tài xế", "Tài xế", "Tài Xế", "TÀI XẾ",
    "khách hàng", "Khách hàng", "Khách Hàng", "KHÁCH HÀNG",
    "chủ", "Chủ", "CHỦ",
    # Unaccented equivalents
    "chu tich", "Chu tich", "Chu Tich", "CHU TICH",
    "giam doc", "Giam doc", "Giam Doc", "GIAM DOC",
    "quan ly", "Quan ly", "Quan Ly", "QUAN LY",
    "nhan vien", "Nhan vien", "Nhan Vien", "NHAN VIEN",
    "hieu truong", "Hieu truong", "Hieu Truong", "HIEU TRUONG",
    "bac si", "Bac si", "Bac Si", "BAC SI",
    "dai dien", "Dai dien", "Dai Dien", "DAI DIEN",
    "chu",
    "CEO", "CTO", "CFO", "COO",
]

# Organization keywords that should NOT inhibit a following person name when preceded by PERSON_ROLE_PREFIXES
ROLE_EXEMPT_ORG_KEYWORDS = [
    "ngân hàng", "Ngân hàng", "Ngân Hàng", "NGÂN HÀNG",
    "cửa hàng", "Cửa hàng", "Cửa Hàng", "CỬA HÀNG",
    "nhà hàng", "Nhà hàng", "Nhà Hàng", "NHÀ HÀNG",
    "công ty", "Công ty", "Công Ty", "CÔNG TY",
    "tập đoàn", "Tập đoàn", "Tập Đoàn", "TẬP ĐOÀN",
    "bệnh viện", "Bệnh viện", "Bệnh Viện", "BỆNH VIỆN",
    "học viện", "Học viện", "Học Viện", "HỌC VIỆN",
    "trường", "Trường", "TRƯỜNG",
    "ngan hang", "Ngan hang", "Ngan Hang", "NGAN HANG",
    "cua hang", "Cua hang", "Cua Hang", "CUA HANG",
    "nha hang", "Nha hang", "Nha Hang", "NHA HANG",
    "cong ty", "Cong ty", "Cong Ty", "CONG TY",
    "tap doan", "Tap doan", "Tap Doan", "TAP DOAN",
    "benh vien", "Benh vien", "Benh Vien", "BENH VIEN",
    "hoc vien", "Hoc vien", "Hoc Vien", "HOC VIEN",
    "truong",
]

# Geo / Organization prefixes that inhibit Name detection on following capitalized words
# Note: Unaccented Title/ALL CAPS "Duong", "Truong", "Quan", "Phuong" are intentionally omitted here because they
# collide with Vietnamese surnames ("Duong Van Tu", "Truong Van An", "Quan Van Minh"); lowercase forms
# ("duong", "truong", "quan", "phuong") and explicit school combos ("Truong THPT", "Truong DH") are preserved.
GEO_ORG_INHIBITORS = [
    "đường", "Đường", "ĐƯỜNG", "duong",
    "phố", "Phố", "PHỐ",
    "ngõ", "Ngõ", "NGÕ", "ngách", "hẻm", "Hẻm", "HẺM",
    "quận", "Quận", "QUẬN", "quan",
    "huyện", "Huyện", "HUYỆN", "huyen", "Huyen", "HUYEN",
    "phường", "Phường", "PHƯỜNG", "phuong",
    "xã", "Xã", "XÃ",
    "tỉnh", "Tỉnh", "TỈNH",
    "trường", "Trường", "TRƯỜNG", "truong",
    "Truong THPT", "Truong THCS", "Truong DH", "TRUONG THPT", "TRUONG THCS", "TRUONG DH",
    "THPT", "THCS", "ĐH",
    "cầu", "Cầu", "CẦU",
    "chợ", "Chợ", "CHỢ",
    "chùa", "Chùa", "CHÙA",
    "lăng", "Lăng", "LĂNG",
    "ngân hàng", "Ngân hàng", "Ngân Hàng", "NGÂN HÀNG", "ngan hang", "Ngan hang", "Ngan Hang", "NGAN HANG",
    "cửa hàng", "Cửa hàng", "Cửa Hàng", "CỬA HÀNG", "cua hang", "Cua hang", "Cua Hang", "CUA HANG",
    "nhà hàng", "Nhà hàng", "Nhà Hàng", "NHÀ HÀNG", "nha hang", "Nha hang", "Nha Hang", "NHA HANG",
    "công ty", "Công ty", "Công Ty", "CÔNG TY", "cong ty", "Cong ty", "Cong Ty", "CONG TY",
    "tập đoàn", "Tập đoàn", "Tập Đoàn", "TẬP ĐOÀN", "tap doan", "Tap doan", "Tap Doan", "TAP DOAN",
    "bảo tàng", "Bảo tàng", "Bảo Tàng", "BẢO TÀNG", "bao tang", "Bao tang", "Bao Tang", "BAO TANG",
    "bệnh viện", "Bệnh viện", "Bệnh Viện", "BỆNH VIỆN", "benh vien", "Benh vien", "Benh Vien", "BENH VIEN",
    "học viện", "Học viện", "Học Viện", "HỌC VIỆN", "hoc vien", "Hoc vien", "Hoc Vien", "HOC VIEN",
    "TNHH", "TP.", "Q.", "P.", "BV.", "TX."
]

# Geo words that also double as Vietnamese middle names when preceded by a surname/middle name
# (e.g. "Nguyễn Trường Giang", "Trần Trường Sơn")
GEO_MIDDLE_NAME_GUARDS = [
    "Trường", "TRƯỜNG",
]

# Phrases ending in "cầu" or "trường" that are NOT bridges/schools (must not inhibit a following person name)
GEO_INHIBITOR_EXCEPTIONS = [
    "yêu cầu", "Yêu cầu", "YÊU CẦU", "nhu cầu", "Nhu cầu", "NHU CẦU",
    "toàn cầu", "Toàn cầu", "Toàn Cầu", "TOÀN CẦU", "địa cầu",
    "thị trường", "Thị trường", "Thị Trường", "THỊ TRƯỜNG",
    "môi trường", "Môi trường", "MÔI TRƯỜNG", "hội trường", "Hội trường",
    "công trường", "Công trường", "chiến trường", "Chiến trường",
]

# Common Vietnamese middle names (used to guard ambiguous static phrases like "Nguyễn Thị Hoàng Mai",
# "Phạm Thị Hạnh Phúc", "Lê Văn An Toàn", "Nguyễn Tiến Thành Công", "Lưu Hà Trường Giang",
# and accented forms also validate Tier 2 VN_SURNAMES_GUARDED like "Quản Trọng Nghĩa", "Đàm Vĩnh Hưng", "Lò Văn Sơn")
VN_MIDDLE_NAMES = [
    "Thị", "Văn", "Minh", "Đức", "Quốc", "Gia", "Ngọc", "Thu", "Quang", "Hữu",
    "Thanh", "Phương", "Kim", "Bảo", "Xuân", "Anh", "Thái", "Công", "Đình", "Nhật",
    "Khánh", "Hoài", "Thiên", "Tấn", "Trung", "Trọng", "Mỹ", "Diệu", "Bích", "Hải",
    "Lan", "Thảo", "Tuyết", "Như", "Hoàng", "Thúy", "Hồng", "Tuấn", "Việt",
    "Mạnh", "Tiến", "Duy", "Chí", "Thùy", "Hà", "Hòa", "Thành", "Đại",
    "Trí", "Bá", "Sỹ", "Sĩ", "Đăng", "Vũ", "Ngân", "Ánh", "Châu", "Trúc",
    "Cẩm", "Thế", "Nhân", "Khải", "Khang", "Linh", "Tú", "An", "Phúc", "Lộc",
    "Tài", "Tâm", "Sơn", "Huy", "Nam", "Vinh", "Hùng", "Dũng", "Cường", "Kiên",
    "Long", "Quân", "Tùng", "Phong", "Thịnh", "Thắng", "Khôi", "Khoa", "Toàn", "Đạt",
    "Thất", "Nữ", "Phước", "Vĩnh", "Vĩ", "Hương", "Quỳnh", "Hiền", "Yến", "Nguyên",
    "Trường", "Thương", "Nguyệt", "Trâm", "Uyên", "Hạnh", "Phát", "Nghĩa", "Bình",
    "Tuyền", "Hằng", "Hào", "Hiệp", "Lợi", "Quyền", "Khuê", "Phú",
]

# Single-letter accented Vietnamese given names (e.g. "Nguyễn Thị Như Ý", "chị Ý", "Nguyễn Á")
VN_SINGLE_NAME_CHARS = "ÝÁÍÚÊÔƠƯ"

# Static non-person capitalized phrases to mark .safe before name detection
# Note: All entries except ALWAYS_SAFE_PHRASES automatically skip .safe when preceded by a surname/honorific
# (so "Trần Hải Phòng", "Do Hai Phong", "TÔ THANH HOA", "Nguyễn Hà Nội", "Nguyễn Việt Nam" are masked as person names,
# while "tại Hải Phòng", "TP. Hồ Chí Minh", "Thái Lan", "Hà Nội", "Minh Bạch" stay safe!).
STATIC_SAFE_PHRASES = [
    "Hồ Chí Minh", "Hà Nội", "Việt Nam", "Hoàng Mai", "Đà Nẵng",
    "Hải Phòng", "Cần Thơ", "Bình Dương", "Đồng Nai", "Hòa Bình",
    "Hòa Phát", "Bạch Mai", "Giải Phóng", "Chương Dương",
    "Minh Bạch", "Bình Thường", "An Toàn", "Thành Công", "Công Khai",
    "Bảo Mật", "Tài Chính", "Công Nghệ", "Thông Tin", "Cộng Hòa",
    "Độc Lập", "Hạnh Phúc", "Chính Phủ", "Quốc Hội", "Ngân Hàng",
    # Additional provinces/regions/countries that start with surnames
    "Hà Giang", "Hà Tĩnh", "Hà Nam", "Hà Đông", "Hà Tiên",
    "Thái Bình", "Thái Nguyên", "Thái Lan", "Cao Bằng", "Lâm Đồng", "Ninh Bình", "Ninh Thuận",
    "Châu Âu", "Châu Á", "Châu Mỹ", "Châu Phi", "Thanh Hóa", "Bình Định", "Bình Thuận",
]

# Static phrases that double as real Vietnamese names after honorific, surname, OR middle name
AMBIGUOUS_PERSON_STATIC_PHRASES = {
    "Hoàng Mai", "Hòa Bình", "Bình Dương", "Hòa Phát", "Bạch Mai",
    "Minh Bạch", "Bình Thường", "An Toàn", "Thành Công", "Hạnh Phúc",
    "Hải Phòng", "Cần Thơ", "Đồng Nai", "Thái Bình", "Thái Nguyên",
    "Thanh Hóa", "Bình Định", "Bình Thuận", "Hà Giang", "Hà Nam",
    "Ninh Bình", "Lâm Đồng", "Cao Bằng",
}

# Phrases that are ALWAYS preserved safe even after a surname (never real person names)
ALWAYS_SAFE_PHRASES = {
    "Hồ Chí Minh", "Bảo Mật", "Tài Chính", "Công Nghệ", "Thông Tin",
    "Cộng Hòa", "Độc Lập", "Chính Phủ", "Quốc Hội", "Ngân Hàng", "Công Khai",
}

# 2-word geo/country/adjective phrases that stay safe standalone ("Châu Mỹ", "Thái Lan", "Nghiêm Trọng"),
# but never inhibit 3-syllable person names ("Châu Mỹ An", "Thái Lan Anh", "Nghiêm Trọng Nghĩa")!
TWO_WORD_GUARDED_PHRASES = {"Châu Mỹ", "Thái Lan", "Nghiêm Trọng"}

# Non-propagating UI / menu / heading phrases that start with a surname (Tier 1 or guarded)
# Marked .safe AFTER InhibitGeoOrgProp so they NEVER bleed into a following person name ("Hồ Sơ Nguyễn Văn An" -> safe + masked!),
# while preventing UI headings/menus ("QUAN TRỌNG", "Lương Cơ Bản", "Tiêu Chí", "Tong Cong", "ĐÀO TẠO NHÂN VIÊN", "Phạm Vi") from false-masking.
UI_SAFE_PHRASES = [
    "Quan Trọng", "Tiêu Chí",
    "Lương Cơ", "Lương Tháng", "Lương Cứng", "Lương Mềm", "Lương Thưởng",
    "Lương Hưu", "Lương Thực", "Lương Khởi", "Lương Tối", "Lương Net", "Lương Gross",
    "Tổng Cộng", "Tổng Quan", "Tổng Tiền", "Tổng Đài", "Tổng Hợp", "Tổng Kết", "Tổng Số", "Tổng Thể", "Tổng Giám",
    "Phạm Vi", "Phạm Pháp", "Phạm Luật", "Phạm Tội",
    "Nghiêm Cấm", "Nghiêm Ngặt", "Nghiêm Túc", "Nghiêm Trọng",
    "Đào Tạo", "Hồ Sơ", "Lý Do", "Lý Lịch", "Lý Thuyết", "Lý Tưởng",
    "Lưu Trữ", "Lưu Ý", "Lưu Lượng", "Lưu Hành", "Lưu Thông", "Lưu Lại", "Lưu Nháp", "Lưu Thay",
    "Đoàn Kết", "Đoàn Thể",
    "Tăng Trưởng", "Tăng Cường", "Tăng Tốc", "Tăng Giá", "Tăng Ca", "Tăng Dần", "Tăng Thêm",
    "Cao Cấp", "Cao Đẳng", "Cao Tốc", "Cao Điểm", "Cao Nhất",
    "Chu Kỳ", "Chu Trình", "Chu Đáo", "Chu Cấp", "Chu Vi",
    "Thái Độ", "Triệu Chứng", "Triệu Tập", "Triệu Đồng",
    "Tôn Giáo", "Tôn Trọng", "Tôn Vinh",
    "Lâm Sàng", "Lâm Nghiệp",
    "Quản Lý", "Quản Trị",
    "Xử Lý", "Đại Lý", "Hợp Lý", "Vật Lý", "Tâm Lý", "Pháp Lý", "Địa Lý", "Trợ Lý", "Bệnh Lý", "Nguyên Lý", "Đạo Lý",
    "Đăng Nhập", "Đăng Ký", "Đăng Xuất", "Đăng Tải",
    "Định Dạng", "Độ Dài", "Biện Minh", "Mặc Định",
    "Vũ Trụ", "Vũ Khí", "Kiều Hối", "Kiều Bào", "Châu Lục",
    "Nguyên Tắc", "Nguyên Liệu", "Nguyên Bản",
    "Hàng Hóa", "Hàng Hải", "Hạng Nhất",
    "Mùa Xuân", "Mùa Thu", "Mùa Hạ", "Mùa Đông",
]

# ALL CAPS non-name labels & Vietnamese function words that must stop ALL CAPS name propagation
CAPS_STOPWORDS = [
    "SĐT", "SDT", "CCCD", "CMND", "STK", "EMAIL", "TẠI", "TAI", "VÀ", "CỦA", "CUA",
    "CHO", "VỚI", "VOI", "LÀ", "ĐÃ", "ĐANG", "SỐNG", "GẦN", "Ở", "TỪ", "ĐẾN",
    "KHÔNG", "ĐƯỢC", "TRONG", "KHI", "VỪA", "MÃ", "SỐ", "NGÀY", "GỌI", "THẺ",
    "XE", "ĐƠN", "HÓA", "HỢP", "TP.", "VCB", "BIDV", "ACB", "THPT", "THCS",
    "TNHH", "VND", "VNĐ", "USD", "PDF", "SKU", "VIP",
]
CAPS_STOP_PHRASES = [
    "LIÊN HỆ", "ĐỊA CHỈ", "KHÁCH HÀNG", "LÀM VIỆC", "HỌC TẠI", "CHUYỂN KHOẢN",
    "ĐĂNG KÝ", "XÁC NHẬN", "NGÂN HÀNG", "CÔNG TY", "BỆNH VIỆN", "TẬP ĐOÀN",
    "CỬA HÀNG", "NHÀ HÀNG", "BÁC SĨ",
]

# Positive honorifics before 1-2 syllable given names (lowercase & Title Case)
HONORIFIC_PREFIXES = [
    "anh", "Anh", "chị", "Chị", "ông", "Ông", "bà", "Bà",
    "em", "Em", "chú", "cô", "bác", "BS.", "TS."
]

# Unambiguous ALL CAPS Vietnamese honorifics
CAPS_HONORIFIC_PREFIXES = [
    "CHỊ", "ÔNG", "BÀ", "CHÚ", "BS.", "TS."
]

# Non-PII number prefixes that inhibit CCCD/Phone/Card detection
# Use explicit multi-word phrases for "đơn" so "Hủy đơn 0987.654.321" still masks the phone number,
# and include "số" variants like "Hóa đơn số 079094012839"!
NON_PII_NUM_PREFIXES = [
    "mã đơn số", "Mã đơn số", "MÃ ĐƠN SỐ", "mã đơn", "Mã đơn", "Mã Đơn", "MÃ ĐƠN", "Ma don",
    "vận đơn số", "Vận đơn số", "vận đơn", "Vận đơn", "Vận Đơn", "VẬN ĐƠN",
    "hóa đơn số", "Hóa đơn số", "Hóa Đơn số", "Hóa Đơn Số", "HÓA ĐƠN SỐ", "Hoa don so",
    "hóa đơn", "Hóa đơn", "Hóa Đơn", "HÓA ĐƠN",
    "số đơn", "Số đơn", "Số Đơn", "SỐ ĐƠN",
    "đơn hàng số", "Đơn hàng số", "đơn hàng", "Đơn hàng", "Đơn Hàng", "ĐƠN HÀNG", "Don hang",
    "hợp đồng số", "Hợp đồng số", "HỢP ĐỒNG SỐ", "biên lai số", "Biên lai số",
    "chứng từ số", "Chứng từ số",
    "SKU", "GD", "lô", "mã", "Mã"
]

# Order-like prefixes that may also precede a customer's 10-digit mobile phone ("Đơn hàng: 0987654321")
ORDER_MOBILE_GUARD_PREFIXES = {
    "đơn hàng", "Đơn hàng", "Đơn Hàng", "ĐƠN HÀNG", "Don hang",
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
    # Extended & ethnic minority surnames (exact length match)
    "Tôn": "Bùi", "Mạc": "Cao", "Đàm": "Lâm", "Nông": "Đinh", "Doãn": "Phan",
    "Diệp": "Đặng", "Bành": "Trần", "Nhâm": "Đoàn", "Thạch": "Huỳnh", "Khuất": "Dương",
    "Khổng": "Lương", "Hứa": "Lưu", "Tô": "Vũ", "Quản": "Đoàn",
    "Giàng": "Dương", "Lò": "Vũ", "Sùng": "Đặng", "Lầu": "Bùi", "Thào": "Phạm",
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
    "Thất": "Khải", "Phòng": "Thành", "Vĩnh": "Tuấn", "Hưng": "Dũng", "Páo": "Sơn", "Phủ": "Hải",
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
    space_g = "@SPACE_ANY"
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
    #    - space.*      : temporary zero-contour context-carrying spaces (normalized back before output)
    vn_upper_gs = [cmap[ord(c)] for c in VN_UPPER]
    vn_lower_gs = [cmap[ord(c)] for c in VN_LOWER]
    vn_all_gs = vn_upper_gs + vn_lower_gs
    digit_gs = [cmap[ord(c)] for c in DIGITS]
    email_gs = [cmap[ord(c)] for c in EMAIL_LOCAL_CHARS]

    space_tag_suffixes = ("role", "sur", "mid", "vnext", "vnext_caps", "geo", "lsur", "lmid", "lgiven")
    for sp in space_gs:
        for suf in space_tag_suffixes:
            ensure_glyph(sp, f"{sp}.{suf}", add_bar=False)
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

    # Canonicalize GIDs 0..K in contiguous class planes so:
    #   1. Every GSUB class (@SPACE_ANY, @VN_UPPER, @VN_LOWER, @VN_ALL, @DIGIT, @ALL_PII, ...) compresses
    #      to a single 10-byte OpenType Format 2 Coverage RangeRecord (3x smaller TTF & faster compile!).
    #   2. Compiled raw binary GSUB bytes are bit-for-bit identical across all weights & families in the same group.
    for tbl_tag in ("glyf", "hmtx", "cmap", "post", "GPOS", "kern", "vmtx", "hdmx", "LTSH"):
        if tbl_tag in font:
            _ = font[tbl_tag]
    # Expand all composite glyphs BEFORE changing GID order so component GIDs resolve to glyph names!
    glyf_tbl = font["glyf"]
    for gname in font.getGlyphOrder():
        glyf_tbl[gname].expand(glyf_tbl)
    ordered_planes = [
        [".notdef"],
        space_gs,
        [f"{sp}.{suf}" for suf in space_tag_suffixes for sp in space_gs],
        vn_upper_gs,
        vn_lower_gs,
        digit_gs,
        sorted(set(cmap.values())),
        [f"{g}.safe" for g in vn_upper_gs],
        [f"{g}.safe_num" for g in digit_gs],
        [f"{g}.pii_num" for g in digit_gs],
        [f"{g}.pii_num_hd" for g in digit_gs],
        [f"{g}.pii_name" for g in vn_upper_gs],
        [f"{g}.pii_name" for g in vn_lower_gs],
        [f"{g}.pii_email" for g in email_gs + [at_g]],
    ]
    seen_canon = set()
    canon_list = []
    for plane in ordered_planes:
        for g in plane:
            if g not in seen_canon and g in existing:
                seen_canon.add(g)
                canon_list.append(g)
    canonical_prefix = tuple(canon_list)
    extra_glyphs = [g for g in glyph_order if g not in seen_canon]
    glyph_order = list(canonical_prefix) + extra_glyphs
    font.setGlyphOrder(glyph_order)

    # Re-sort GPOS kerning Coverage/PairSet tables to match new GID order (eliminates unsorted Coverage warnings)
    if "GPOS" in font and getattr(font["GPOS"].table, "LookupList", None):
        gid_of = font.getGlyphID
        for lk in font["GPOS"].table.LookupList.Lookup:
            for st in lk.SubTable:
                ext = st.ExtSubTable if lk.LookupType == 9 else st
                cov = getattr(ext, "Coverage", None)
                if cov is None or not getattr(cov, "glyphs", None):
                    continue
                order_idx = sorted(range(len(cov.glyphs)), key=lambda i: gid_of(cov.glyphs[i]))
                cov.glyphs = [cov.glyphs[i] for i in order_idx]
                if hasattr(ext, "PairSet") and ext.PairSet and len(ext.PairSet) == len(order_idx):
                    ext.PairSet = [ext.PairSet[i] for i in order_idx]
                    for ps in ext.PairSet:
                        if ps and getattr(ps, "PairValueRecord", None):
                            ps.PairValueRecord.sort(key=lambda r: gid_of(r.SecondGlyph))
                elif hasattr(ext, "Value") and isinstance(ext.Value, list) and len(ext.Value) == len(order_idx):
                    ext.Value = [ext.Value[i] for i in order_idx]

    print(f"Total glyphs after creating tagged planes: {len(glyph_order)}", flush=True)

    # 3. Generate Adobe OpenType Feature (.fea) code implementing the Vietnamese PII pipeline
    fea = []
    fea.append("languagesystem DFLT dflt;")
    fea.append("languagesystem latn dflt;")
    fea.append("languagesystem latn VIT ;")
    fea.append("")

    # Glyph Classes
    fea.append(f"@SPACE = [{' '.join(space_gs)}];")
    fea.append(f"@SPACE_ROLE = [{' '.join(sp + '.role' for sp in space_gs)}];")
    fea.append(f"@SPACE_SUR = [{' '.join(sp + '.sur' for sp in space_gs)}];")
    fea.append(f"@SPACE_MID = [{' '.join(sp + '.mid' for sp in space_gs)}];")
    fea.append(f"@SPACE_VNEXT = [{' '.join(sp + '.vnext' for sp in space_gs)}];")
    fea.append(f"@SPACE_VNEXT_CAPS = [{' '.join(sp + '.vnext_caps' for sp in space_gs)}];")
    fea.append(f"@SPACE_GEO = [{' '.join(sp + '.geo' for sp in space_gs)}];")
    fea.append(f"@SPACE_LSUR = [{' '.join(sp + '.lsur' for sp in space_gs)}];")
    fea.append(f"@SPACE_LMID = [{' '.join(sp + '.lmid' for sp in space_gs)}];")
    fea.append(f"@SPACE_LGIVEN = [{' '.join(sp + '.lgiven' for sp in space_gs)}];")
    fea.append("@SPACE_NON_GEO = [@SPACE @SPACE_ROLE @SPACE_SUR @SPACE_MID @SPACE_VNEXT @SPACE_VNEXT_CAPS];")
    fea.append("@SPACE_ANY = [@SPACE @SPACE_ROLE @SPACE_SUR @SPACE_MID @SPACE_VNEXT @SPACE_VNEXT_CAPS @SPACE_GEO @SPACE_LSUR @SPACE_LMID @SPACE_LGIVEN];")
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
    fea.append("lookup ToRoleSpace { sub @SPACE by @SPACE_ROLE; } ToRoleSpace;")
    fea.append("lookup ToSurSpace  { sub @SPACE by @SPACE_SUR; } ToSurSpace;")
    fea.append("lookup ToMidSpace  { sub @SPACE by @SPACE_MID; } ToMidSpace;")
    vnext_rules = " ".join(
        f"sub {sp} by {sp}.vnext; sub {sp}.role by {sp}.vnext; sub {sp}.sur by {sp}.vnext; sub {sp}.mid by {sp}.vnext;"
        for sp in space_gs
    )
    vnext_caps_rules = " ".join(
        f"sub {sp} by {sp}.vnext_caps; sub {sp}.role by {sp}.vnext_caps; sub {sp}.sur by {sp}.vnext_caps; sub {sp}.mid by {sp}.vnext_caps;"
        for sp in space_gs
    )
    geo_rules = " ".join(
        f"sub {sp} by {sp}.geo; sub {sp}.role by {sp}.geo; sub {sp}.sur by {sp}.geo; sub {sp}.mid by {sp}.geo; sub {sp}.vnext by {sp}.geo; sub {sp}.vnext_caps by {sp}.geo;"
        for sp in space_gs
    )
    lsur_rules = " ".join(
        f"sub {sp} by {sp}.lsur; sub {sp}.role by {sp}.lsur; sub {sp}.sur by {sp}.lsur; sub {sp}.mid by {sp}.lsur; sub {sp}.vnext by {sp}.lsur; sub {sp}.vnext_caps by {sp}.lsur;"
        for sp in space_gs
    )
    lgiven_rules = " ".join(
        f"sub {sp} by {sp}.lgiven; sub {sp}.role by {sp}.lgiven; sub {sp}.sur by {sp}.lgiven; sub {sp}.mid by {sp}.lgiven; sub {sp}.vnext by {sp}.lgiven; sub {sp}.vnext_caps by {sp}.lgiven;"
        for sp in space_gs
    )
    fea.append(f"lookup ToVNextSpace     {{ {vnext_rules} }} ToVNextSpace;")
    fea.append(f"lookup ToVNextCapsSpace {{ {vnext_caps_rules} }} ToVNextCapsSpace;")
    fea.append(f"lookup ToGeoSpace       {{ {geo_rules} }} ToGeoSpace;")
    fea.append(f"lookup ToLSurSpace      {{ {lsur_rules} }} ToLSurSpace;")
    fea.append("lookup ToLMidSpace      { sub @SPACE_LSUR by @SPACE_LMID; } ToLMidSpace;")
    fea.append(f"lookup ToLGivenSpace    {{ {lgiven_rules} }} ToLGivenSpace;")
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

    def keyed_space_rule(word, space_lookup):
        """Build a chain-context rule keyed on the word's first letter (not @SPACE) for O(1) bucket dispatch."""
        parts = []
        for ch in word:
            parts.append(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'")
        parts.append(f"@SPACE' lookup {space_lookup}")
        return " ".join(parts)

    def needs_left_boundary(word):
        """Only ALL CAPS or pure ASCII words can appear as suffixes inside longer words (e.g. ORPHAN, BINGO)."""
        return word.isupper() or word.isascii()

    # --- Phase 0: Tag context-carrying spaces (Role prefixes, Surnames/Honorifics, Middle names) ---
    fea.append("  lookup MarkRoleSpace {")
    for role in dict.fromkeys(PERSON_ROLE_PREFIXES):
        if needs_left_boundary(role):
            ign = " ".join(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'" for ch in role)
            fea.append(f"    ignore sub @VN_ALL {ign} @SPACE';")
        fea.append(f"    sub {keyed_space_rule(role, 'ToRoleSpace')};")
    fea.append("  } MarkRoleSpace;")

    sur_lead_words = list(dict.fromkeys(
        HONORIFIC_PREFIXES
        + CAPS_HONORIFIC_PREFIXES
        + VN_SURNAMES
        + [s.upper() for s in VN_SURNAMES]
        + VN_SURNAMES_GUARDED
        + [s.upper() for s in VN_SURNAMES_GUARDED]
        + ASCII_SURNAMES_DISTINCT
        + [s.upper() for s in ASCII_SURNAMES_DISTINCT]
        + ASCII_SURNAMES_GUARDED
        + [s.upper() for s in ASCII_SURNAMES_GUARDED]
    ))
    sur_lead_set = set(sur_lead_words)
    core_mid_names = VN_MIDDLE_NAMES[:35] + ["Hà", "Hòa", "Thành", "Tiến", "Mạnh", "Đại", "Thất"]
    mid_lead_words = list(dict.fromkeys(
        w for w in (
            VN_MIDDLE_NAMES
            + [m.upper() for m in core_mid_names]
            + [strip_vn_accents(m) for m in core_mid_names]
            + [strip_vn_accents(m).upper() for m in core_mid_names]
        )
        if w not in sur_lead_set
    ))
    fea.append("  lookup MarkPersonLeadSpace {")
    for w in sur_lead_words:
        if needs_left_boundary(w):
            ign = " ".join(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'" for ch in w)
            fea.append(f"    ignore sub @VN_ALL {ign} @SPACE';")
        fea.append(f"    sub {keyed_space_rule(w, 'ToSurSpace')};")
    for w in mid_lead_words:
        if needs_left_boundary(w):
            ign = " ".join(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'" for ch in w)
            fea.append(f"    ignore sub @VN_ALL {ign} @SPACE';")
        fea.append(f"    sub {keyed_space_rule(w, 'ToMidSpace')};")
    fea.append("  } MarkPersonLeadSpace;")

    # --- Phase 1a: Negative Context Inhibition (Geo/Org prefixes -> .safe) ---
    fea.append("  lookup InhibitGeoOrg1 {")
    for exc in GEO_INHIBITOR_EXCEPTIONS:
        fea.append(f"    ignore sub {gname_seq(cmap, exc, space_tok=space_g)} {space_g} @VN_UPPER';")
    # Person-role + org keyword ("Chủ cửa hàng Lê Thị Hoa", "Giám đốc công ty Nguyễn Văn An") -> do NOT inhibit!
    for org_kw in dict.fromkeys(ROLE_EXEMPT_ORG_KEYWORDS):
        fea.append(f"    ignore sub @SPACE_ROLE {gname_seq(cmap, org_kw, space_tok=space_g)} {space_g} @VN_UPPER';")
    # Unaccented "Chu cua hang" / "CHU CUA HANG" (kept separate from PERSON_ROLE_PREFIXES so surname "Chu" keeps @SPACE_SUR!)
    for chu_org in ("Chu cua hang", "Chu nha hang", "Chu cong ty", "Chu tap doan", "CHU CUA HANG", "CHU NHA HANG", "CHU CONG TY"):
        fea.append(f"    ignore sub {gname_seq(cmap, chu_org, space_tok=space_g)} {space_g} @VN_UPPER';")
    # Geo words that also double as common Vietnamese middle names ("Nguyễn Trường Giang", "Nguyen Phuong Anh")
    for gm in GEO_MIDDLE_NAME_GUARDS:
        fea.append(f"    ignore sub [@SPACE_SUR @SPACE_MID] {gname_seq(cmap, gm, space_tok=space_g)} {space_g} @VN_UPPER';")
    for kw in dict.fromkeys(GEO_ORG_INHIBITORS):
        seq = gname_seq(cmap, kw, space_tok=space_g)
        if needs_left_boundary(kw):
            fea.append(f"    ignore sub @VN_ALL {seq} {space_g} @VN_UPPER';")
        fea.append(f"    sub {seq} {space_g} @VN_UPPER' lookup ToSafeUpper;")
    fea.append("  } InhibitGeoOrg1;")

    # Static non-person phrases ("Hồ Chí Minh", "Hà Nội", "Hải Phòng", "Minh Bạch"...) in Title, ALL CAPS, and ASCII forms
    # All phrases except ALWAYS_SAFE_PHRASES skip .safe when preceded by a surname/honorific (or middle name for ambiguous ones),
    # so "Trần Hải Phòng", "Do Hai Phong", "TÔ THANH HOA", "Nguyễn Hà Nội", "Nguyễn Thị Hoàng Mai" ARE detected!
    fea.append("  lookup InhibitStaticPhrases {")
    seen_static = set()
    for base_phrase in STATIC_SAFE_PHRASES:
        variants_p = [
            base_phrase,
            base_phrase.upper(),
            strip_vn_accents(base_phrase),
            strip_vn_accents(base_phrase).upper(),
        ]
        for phrase in variants_p:
            if phrase in seen_static:
                continue
            seen_static.add(phrase)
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
            ign_seq = " ".join(ign_parts)
            if needs_left_boundary(phrase):
                fea.append(f"    ignore sub @VN_ALL {ign_seq};")
            if base_phrase in TWO_WORD_GUARDED_PHRASES:
                # Keep 2-word geo/country phrases ("Châu Mỹ", "Thái Lan") safe standalone,
                # but never inhibit 3-syllable person names like "Châu Mỹ An" / "Thái Lan Anh"!
                fea.append(f"    ignore sub {ign_seq} {space_g} @VN_UPPER;")
            if base_phrase in AMBIGUOUS_PERSON_STATIC_PHRASES:
                fea.append(f"    ignore sub [@SPACE_SUR @SPACE_MID] {ign_seq};")
            elif base_phrase not in ALWAYS_SAFE_PHRASES:
                fea.append(f"    ignore sub @SPACE_SUR {ign_seq};")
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
    # Global formatted-phone exemptions (4-3-3 and 3-3-4 with dot/dash/space; NOT 12-digit grouped CCCD!)
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @DIGIT;")
    fea.append(f"    ignore sub {g0}' @MOBILE_AFTER_84 @DIGIT {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT @DIGIT;")
    for kw in NON_PII_NUM_PREFIXES:
        seq = gname_seq(cmap, kw, space_tok=space_g)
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
    d2 = " ".join(["@DIGIT' lookup ToPiiNum"] * 2)
    d3 = " ".join(["@DIGIT' lookup ToPiiNum"] * 3)
    d4 = " ".join(["@DIGIT' lookup ToPiiNum"] * 4)
    d6 = " ".join(["@DIGIT' lookup ToPiiNum"] * 6)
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

    # All 36 official Vietnam mobile prefixes (with guards so 12-digit grouped CCCDs like 079 094 012839 aren't eaten)
    for pre in VN_PHONE_PREFIXES:
        p_hd = " ".join(f"{cmap[ord(c)]}' lookup ToPiiNumHd" for c in pre)
        p_ign = f"{cmap[ord(pre[0])]}' {cmap[ord(pre[1])]} {cmap[ord(pre[2])]}"
        # 4-3-3 dot/dash: 0987.654.321
        fea.append(f"    ignore sub {p_ign} @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} @DIGIT' lookup ToPiiNum @SEP_PHONE' {d3} @SEP_PHONE' {d3};")
        # 4-3-3 space: 0987 654 321
        fea.append(f"    ignore sub {p_ign} @DIGIT {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} @DIGIT' lookup ToPiiNum {space_g}' {d3} {space_g}' {d3};")
        # 3-3-4 dot/dash: 098-765-4321
        fea.append(f"    ignore sub {p_ign} @SEP_PHONE @DIGIT @DIGIT @DIGIT @SEP_PHONE @DIGIT @DIGIT @DIGIT @DIGIT @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} @SEP_PHONE' {d3} @SEP_PHONE' {d4};")
        # 3-3-4 space: 098 765 4321
        fea.append(f"    ignore sub {p_ign} {space_g} @DIGIT @DIGIT @DIGIT {space_g} @DIGIT @DIGIT @DIGIT @DIGIT @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} {space_g}' {d3} {space_g}' {d4};")
        # 10 contiguous digits (must NOT be followed by another digit — avoids eating 12-digit CCCD like 079094012839!)
        fea.append(f"    ignore sub {p_ign} {' '.join(['@DIGIT']*7)} @DIGIT_ANY;")
        fea.append(f"    sub {p_hd} {d7};")
    fea.append("  } DetectPhone;")

    # --- Phase 5: Vietnamese CCCD (12 digits: contiguous AND grouped 3-3-3-3, 3-3-6, 4-4-4, 6-6 with space/dot/dash) ---
    fea.append("  lookup DetectCCCD {")
    d8 = " ".join(["@DIGIT' lookup ToPiiNum"] * 8)
    cccd_hd3 = f"{g0}' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd @DIGIT' lookup ToPiiNumHd"
    cccd_hd4 = f"{cccd_hd3} @PROV_CENTURY' lookup ToPiiNumHd"
    # 3-3-3-3 space / sep: 079 094 012 839 | 079-094-012-839 | 079.094.012.839
    for sep_tok in (space_g, "@SEP_PHONE"):
        fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT {sep_tok} @PROV_CENTURY @DIGIT @DIGIT {sep_tok} @DIGIT @DIGIT @DIGIT {sep_tok} @DIGIT @DIGIT @DIGIT;")
        fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT {sep_tok} @PROV_CENTURY @DIGIT @DIGIT {sep_tok} @DIGIT @DIGIT @DIGIT {sep_tok} @DIGIT @DIGIT @DIGIT @DIGIT_ANY;")
        fea.append(f"    sub {cccd_hd3} {sep_tok}' @PROV_CENTURY' lookup ToPiiNumHd {d2} {sep_tok}' {d3} {sep_tok}' {d3};")
        # 3-3-6 space / sep: 079 094 012839
        fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT {sep_tok} @PROV_CENTURY @DIGIT @DIGIT {sep_tok} {' '.join(['@DIGIT']*6)};")
        fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT {sep_tok} @PROV_CENTURY @DIGIT @DIGIT {sep_tok} {' '.join(['@DIGIT']*6)} @DIGIT_ANY;")
        fea.append(f"    sub {cccd_hd3} {sep_tok}' @PROV_CENTURY' lookup ToPiiNumHd {d2} {sep_tok}' {d6};")
        # 4-4-4 space / sep: 0790 9401 2839
        fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT @PROV_CENTURY {sep_tok} {' '.join(['@DIGIT']*4)} {sep_tok} {' '.join(['@DIGIT']*4)};")
        fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT @PROV_CENTURY {sep_tok} {' '.join(['@DIGIT']*4)} {sep_tok} {' '.join(['@DIGIT']*4)} @DIGIT_ANY;")
        fea.append(f"    sub {cccd_hd4} {sep_tok}' {d4} {sep_tok}' {d4};")
        # 6-6 space / sep: 079094 012839
        fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT @PROV_CENTURY @DIGIT @DIGIT {sep_tok} {' '.join(['@DIGIT']*6)};")
        fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT @PROV_CENTURY @DIGIT @DIGIT {sep_tok} {' '.join(['@DIGIT']*6)} @DIGIT_ANY;")
        fea.append(f"    sub {cccd_hd4} {d2} {sep_tok}' {d6};")
    # 12 contiguous digits: 079094012839
    fea.append(f"    ignore sub @DIGIT_ANY {g0}' @DIGIT @DIGIT @PROV_CENTURY {' '.join(['@DIGIT']*8)};")
    fea.append(f"    ignore sub {g0}' @DIGIT @DIGIT @PROV_CENTURY {' '.join(['@DIGIT']*8)} @DIGIT_ANY;")
    fea.append(f"    sub {cccd_hd4} {d8};")
    fea.append("  } DetectCCCD;")

    # --- Phase 6: Vietnamese Bank Account (8-16 digits after STK / Bank keyword) ---
    fea.append("  lookup DetectBankSeed {")
    d6_plain = " ".join(["@DIGIT' lookup ToPiiNum"] * 6)
    for kw in BANK_PREFIXES:
        seq = gname_seq(cmap, kw, space_tok=space_g)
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

    # --- Phase 7b: ALL CAPS stopwords & non-propagating UI/menu safe phrases (runs AFTER DetectBankSeed & InhibitGeoOrgProp!) ---
    # Marking first letter(s) .safe here stops ALL CAPS name propagation at labels ("SĐT", "CCCD", "TẠI", "VÀ", "STK", "VCB")
    # and prevents UI headings/menus ("ĐÀO TẠO NHÂN VIÊN", "Quản Lý", "Hồ Sơ", "Lý Do", "Lưu Trữ") from false-masking,
    # without breaking DetectBankSeed ("STK VCB 001100...") or bleeding .safe into a following person name ("Hồ Sơ Nguyễn Văn An").
    def build_multiword_safe_rule(phrase):
        """Return (sub_body, ign_seq) marking the first letter of every capitalized word in phrase as .safe."""
        words = phrase.split(" ")
        tokens = []  # (glyph_or_space, mark_lookup)
        for wi, w in enumerate(words):
            for ci, ch in enumerate(w):
                tokens.append((cmap[ord(ch)], ci == 0 and ch in VN_UPPER))
            if wi < len(words) - 1:
                tokens.append((space_g, False))
        last_marked = max(i for i, (_, mk) in enumerate(tokens) if mk)
        parts = []
        for i, (tok, mk) in enumerate(tokens):
            if mk:
                parts.append(f"{tok}' lookup ToSafeUpper")
            elif i < last_marked:
                parts.append(f"{tok}'")
            else:
                parts.append(tok)
        ign_parts = [f"{tokens[0][0]}'"] + [tok for tok, _ in tokens[1:]]
        return " ".join(parts), " ".join(ign_parts)

    fea.append("  lookup InhibitCapsStopwords {")
    for phrase in CAPS_STOP_PHRASES:
        sub_body, ign_seq = build_multiword_safe_rule(phrase)
        fea.append(f"    ignore sub @VN_ALL {ign_seq};")
        fea.append(f"    ignore sub {ign_seq} @VN_ALL;")
        fea.append(f"    sub {sub_body};")
    for sw in CAPS_STOPWORDS:
        parts = [f"{cmap[ord(sw[0])]}' lookup ToSafeUpper"] + [cmap[ord(c)] for c in sw[1:]]
        ign_parts = [f"{cmap[ord(sw[0])]}'"] + [cmap[ord(c)] for c in sw[1:]]
        ign_seq = " ".join(ign_parts)
        fea.append(f"    ignore sub @VN_ALL {ign_seq};")
        fea.append(f"    ignore sub {ign_seq} @VN_ALL;")
        fea.append(f"    sub {' '.join(parts)};")
    fea.append("  } InhibitCapsStopwords;")

    fea.append("  lookup InhibitUiPhrases {")
    seen_ui = set()
    for base_phrase in UI_SAFE_PHRASES:
        for phrase in (
            base_phrase,
            base_phrase.upper(),
            strip_vn_accents(base_phrase),
            strip_vn_accents(base_phrase).upper(),
        ):
            if phrase in seen_ui:
                continue
            seen_ui.add(phrase)
            sub_body, ign_seq = build_multiword_safe_rule(phrase)
            fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE] {ign_seq};")
            fea.append(f"    ignore sub {ign_seq} @VN_ALL;")
            if base_phrase in TWO_WORD_GUARDED_PHRASES:
                fea.append(f"    ignore sub {ign_seq} {space_g} @VN_UPPER;")
            fea.append(f"    sub {sub_body};")
    fea.append("  } InhibitUiPhrases;")

    # --- Phase 8: Vietnamese Full Names (Tier 1 + Tier 2 Guarded + H'Mông A + ALL CAPS + Unaccented ASCII + Honorifics + Lowercase) ---
    # First tag spaces immediately preceding known Vietnamese middle/given words (accented non-ASCII middle names + vetted
    # unaccented ASCII_VN_NEXT_WORDS, strictly excluding English stopwords) so Tier 2 guarded surnames ("Quản", "Tiêu", "Phí",
    # "Trình", "Lò") and short/ambiguous ASCII surnames ("Le", "Do", "Dang", "Quan") match real Vietnamese names while
    # staying 100% safe on UI menus ("Quản Lý", "Tiêu Chuẩn", "Dang Nhap") and English ("Do Not", "Mac OS")!
    vn_next_ascii = list(dict.fromkeys(ASCII_VN_NEXT_WORDS))
    vn_next_acc = list(dict.fromkeys(w for w in VN_MIDDLE_NAMES if not w.isascii()))
    for lk_name, words_grp, target_lk, to_upper in (
        ("MarkVnNextTitleAscii", vn_next_ascii, "ToVNextSpace", False),
        ("MarkVnNextTitleAcc", vn_next_acc, "ToVNextSpace", False),
        ("MarkVnNextCapsAscii", vn_next_ascii, "ToVNextCapsSpace", True),
        ("MarkVnNextCapsAcc", vn_next_acc, "ToVNextCapsSpace", True),
    ):
        fea.append(f"  lookup {lk_name} {{")
        for w in words_grp:
            wt = w.upper() if to_upper else w
            wseq = gname_seq(cmap, wt, space_tok=space_g)
            fea.append(f"    ignore sub {space_g}' {wseq} @VN_ALL;")
            fea.append(f"    sub {space_g}' lookup {target_lk} {wseq};")
        fea.append(f"  }} {lk_name};")

    g_A = cmap[ord("A")]
    fea.append("  lookup DetectNameSurname {")
    emitted_sur_ign = set()

    def emit_sur_ign(word):
        if word in emitted_sur_ign:
            return
        emitted_sur_ign.add(word)
        ign = f"{cmap[ord(word[0])]}' " + " ".join(cmap[ord(c)] for c in word[1:])
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE] {ign};")

    # 1. Tier 1 unambiguous accented surnames (Title Case + ALL CAPS)
    for sur in VN_SURNAMES:
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        if sur.isascii():
            emit_sur_ign(sur)
        fea.append(f"    sub {tagged} {space_g} @VN_UPPER @VN_LOWER;")
        fea.append(f"    sub {tagged} {space_g} @VN_SINGLE_NAME;")
    for sur in VN_SURNAMES:
        sur_up = sur.upper()
        emit_sur_ign(sur_up)
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur_up)
        fea.append(f"    sub {tagged} {space_g} @VN_UPPER @VN_UPPER;")
        fea.append(f"    sub {tagged} {space_g} @VN_SINGLE_NAME;")

    # 2. Tier 2 guarded accented surnames ("Quản Trọng Nghĩa", "Đàm Vĩnh Hưng", "Lò Văn Sơn", "TÔ THANH HOA")
    for sur in dict.fromkeys(VN_SURNAMES_GUARDED):
        if sur in VN_SURNAMES:
            continue
        emit_sur_ign(sur)
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        fea.append(f"    sub {tagged} @SPACE_VNEXT;")
        sur_up = sur.upper()
        emit_sur_ign(sur_up)
        tagged_up = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur_up)
        fea.append(f"    sub {tagged_up} @SPACE_VNEXT_CAPS;")

    # 3. H'Mông / highland ethnic minority surnames with single-letter middle name "A" ("Giàng A Páo", "GIÀNG A PÁO", "Sùng A Phủ")
    for sur in dict.fromkeys(HMONG_A_SURNAMES):
        emit_sur_ign(sur)
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        fea.append(f"    sub {tagged} {space_g} {g_A} {space_g} @VN_UPPER @VN_LOWER;")
        sur_up = sur.upper()
        emit_sur_ign(sur_up)
        tagged_up = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur_up)
        fea.append(f"    sub {tagged_up} {space_g} {g_A} {space_g} @VN_UPPER @VN_UPPER;")

    # 4. Distinct unaccented ASCII surnames ("Nguyen Minh Duc", "Duong Van Tu", "Truong Van An", "DUONG VAN TU")
    vn_all_sur = set(VN_SURNAMES) | set(VN_SURNAMES_GUARDED)
    for sur in dict.fromkeys(ASCII_SURNAMES_DISTINCT):
        if sur in vn_all_sur:
            continue
        emit_sur_ign(sur)
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        fea.append(f"    sub {tagged} {space_g} @VN_UPPER @VN_LOWER;")
        sur_up = sur.upper()
        emit_sur_ign(sur_up)
        tagged_up = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur_up)
        fea.append(f"    sub {tagged_up} {space_g} @VN_UPPER @VN_UPPER;")

    # 5. Guarded short/ambiguous ASCII surnames ("Le Thi Hoa", "Do Hai Phong", "Ton That Tung", "Quan Van Minh", "Dang Van Lam")
    for sur in dict.fromkeys(ASCII_SURNAMES_GUARDED):
        if sur in vn_all_sur:
            continue
        emit_sur_ign(sur)
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        fea.append(f"    sub {tagged} @SPACE_VNEXT;")
        sur_up = sur.upper()
        emit_sur_ign(sur_up)
        tagged_up = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur_up)
        fea.append(f"    sub {tagged_up} @SPACE_VNEXT_CAPS;")
    fea.append("  } DetectNameSurname;")

    # Honorific + Capitalized Name ("anh Minh", "chị Hoa", "chị Ý", "CHỊ HOA", "ÔNG TÙNG")
    # Strict left-boundary guard prevents suffix matches inside longer words ("CÔNG TY", "THÔNG BÁO", "ĐỒNG Ý", "nhanh Minh")!
    fea.append("  lookup DetectNameHonorific {")
    for hon in HONORIFIC_PREFIXES:
        seq = gname_seq(cmap, hon, space_tok=space_g)
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {seq} {space_g} @VN_UPPER';")
        fea.append(f"    sub {seq} {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {seq} {space_g} @VN_SINGLE_NAME';")
        fea.append(f"    ignore sub {seq} {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
        fea.append(f"    sub {seq} {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    for hon in CAPS_HONORIFIC_PREFIXES:
        seq = gname_seq(cmap, hon, space_tok=space_g)
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {seq} {space_g} @VN_UPPER';")
        fea.append(f"    sub {seq} {space_g} @VN_UPPER' lookup ToPiiName @VN_UPPER;")
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {seq} {space_g} @VN_SINGLE_NAME';")
        fea.append(f"    ignore sub {seq} {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
        fea.append(f"    sub {seq} {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
    fea.append("  } DetectNameHonorific;")

    # --- Phase 8b: High-Precision Lowercase Vietnamese Full Names ("nguyễn minh đức", "trần thị thu hà") ---
    # Runs AFTER DetectNameSurname/DetectNameHonorific so its temporary space tags never interfere with uppercase detection.
    fea.append("  lookup MarkLowerGeoSpace {")
    for exc in ("yêu cầu", "nhu cầu", "toàn cầu", "địa cầu", "thị trường", "môi trường", "hội trường", "công trường", "chiến trường"):
        exc_m = " ".join(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'" for ch in exc)
        fea.append(f"    ignore sub {exc_m} @SPACE_NON_GEO';")
    for geo in dict.fromkeys(VN_LOWER_GEO_PREFIXES):
        geo_m = " ".join(f"{space_g}'" if ch == " " else f"{cmap[ord(ch)]}'" for ch in geo)
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {geo_m} @SPACE_NON_GEO';")
        fea.append(f"    sub {geo_m} @SPACE_NON_GEO' lookup ToGeoSpace @VN_LOWER;")
    fea.append("  } MarkLowerGeoSpace;")

    fea.append("  lookup MarkLowerStopSpace {")
    for sw in dict.fromkeys(VN_LOWER_STOPWORDS):
        wseq = gname_seq(cmap, sw, space_tok=space_g)
        fea.append(f"    ignore sub @SPACE_NON_GEO' {wseq} @VN_ALL;")
        fea.append(f"    sub @SPACE_NON_GEO' lookup ToGeoSpace {wseq};")
    fea.append("  } MarkLowerStopSpace;")

    fea.append("  lookup MarkLowerSurSpace {")
    vq_sur = " ".join(f"{cmap[ord(c)]}'" for c in "vương")
    vq_mid = " ".join(cmap[ord(c)] for c in "quốc")
    fea.append(f"    ignore sub {vq_sur} @SPACE_NON_GEO' {vq_mid};")
    hg_sur = " ".join(f"{cmap[ord(c)]}'" for c in "hoàng")
    hg_mid = " ".join(cmap[ord(c)] for c in "gia")
    fea.append(f"    ignore sub {hg_sur} @SPACE_NON_GEO' {hg_mid};")
    for sur in dict.fromkeys(VN_LOWER_SURNAMES):
        sur_m = " ".join(f"{cmap[ord(c)]}'" for c in sur)
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {sur_m} @SPACE_NON_GEO';")
        fea.append(f"    ignore sub [@SPACE_GEO @SPACE_LSUR] {sur_m} @SPACE_NON_GEO';")
        fea.append(f"    sub {sur_m} @SPACE_NON_GEO' lookup ToLSurSpace @VN_LOWER;")
    fea.append("  } MarkLowerSurSpace;")

    fea.append("  lookup MarkLowerMidSpace {")
    for mid in dict.fromkeys(VN_LOWER_MIDDLES):
        mid_m = " ".join(f"{cmap[ord(c)]}'" for c in mid)
        fea.append(f"    sub @SPACE_LSUR' lookup ToLMidSpace {mid_m} @SPACE_NON_GEO' lookup ToLGivenSpace @VN_LOWER @VN_LOWER;")
    fea.append("  } MarkLowerMidSpace;")

    fea.append("  lookup MarkLowerMidSpace2 {")
    for mid in dict.fromkeys(VN_LOWER_MIDDLES):
        mid_m = " ".join(f"{cmap[ord(c)]}'" for c in mid)
        fea.append(f"    sub @SPACE_LGIVEN {mid_m} @SPACE_NON_GEO' lookup ToLGivenSpace @VN_LOWER @VN_LOWER;")
    fea.append("  } MarkLowerMidSpace2;")

    fea.append("  lookup DetectNameLowercase {")
    for sur in dict.fromkeys(VN_LOWER_SURNAMES):
        ign = f"{cmap[ord(sur[0])]}' " + " ".join(cmap[ord(c)] for c in sur[1:])
        tagged = " ".join(f"{cmap[ord(c)]}' lookup ToPiiName" for c in sur)
        fea.append(f"    ignore sub [@VN_ALL @VN_UPPER_SAFE @VN_ALL_PII] {ign};")
        fea.append(f"    sub {tagged} @SPACE_LMID;")
    fea.append("  } DetectNameLowercase;")

    # Propagate .pii_name across current syllable (Title Case, ALL CAPS, or Lowercase), then hop across space (up to 4 syllables)
    # Note: Title Case words end in @VN_LOWER_PII so they NEVER hop into ALL CAPS acronyms (CCCD, SĐT, VCB, PDF);
    # ALL CAPS words end in @VN_UPPER_PII @VN_UPPER_PII so they hop cleanly across ALL CAPS name syllables;
    # Lowercase words ONLY hop across @SPACE_LMID / @SPACE_LGIVEN so they NEVER bleed into following lowercase prose!
    for idx in (1, 2, 3, 4):
        if idx > 1:
            fea.append(f"  lookup HopNameWord{idx} {{")
            fea.append(f"    sub @VN_ALL_PII {space_g} @VN_UPPER' lookup ToPiiName @VN_LOWER;")
            fea.append(f"    sub @VN_UPPER_PII @VN_UPPER_PII {space_g} @VN_UPPER' lookup ToPiiName @VN_UPPER;")
            if idx == 2:
                # H'Mông single-letter middle name "A" followed by capitalized given name ("Giàng A Páo", "GIÀNG A PÁO")
                fea.append(f"    sub @VN_ALL_PII {space_g} {g_A}' lookup ToPiiName {space_g} @VN_UPPER @VN_LOWER;")
                fea.append(f"    sub @VN_UPPER_PII @VN_UPPER_PII {space_g} {g_A}' lookup ToPiiName {space_g} @VN_UPPER @VN_UPPER;")
                # Lowercase middle name after lowercase surname ("nguyễn minh đức")
                fea.append("    sub @VN_LOWER_PII @SPACE_LMID @VN_LOWER' lookup ToPiiName;")
            elif idx == 3:
                # Hop from single-letter ALL CAPS "A.pii_name" into ALL CAPS given name ("GIÀNG A PÁO")
                fea.append(f"    sub @VN_UPPER_PII {space_g} {g_A}.pii_name {space_g} @VN_UPPER' lookup ToPiiName @VN_UPPER;")
                # Lowercase given name (or 2nd middle name) after lowercase middle name
                fea.append("    sub @VN_LOWER_PII @SPACE_LGIVEN @VN_LOWER' lookup ToPiiName;")
            elif idx == 4:
                # 4th syllable of 4-syllable lowercase name ("nguyễn thị thu hà")
                fea.append("    sub @VN_LOWER_PII @SPACE_LGIVEN @VN_LOWER' lookup ToPiiName;")
            fea.append(f"    ignore sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' [@VN_UPPER @VN_LOWER];")
            fea.append(f"    sub @VN_ALL_PII {space_g} @VN_SINGLE_NAME' lookup ToPiiName;")
            fea.append(f"  }} HopNameWord{idx};")
        fea.append(f"  lookup PropagateNameSyllable{idx} {{")
        fea.append("    sub @VN_ALL_PII @VN_LOWER' lookup ToPiiName;")
        fea.append("    sub @VN_UPPER_PII @VN_UPPER' lookup ToPiiName;")
        fea.append(f"  }} PropagateNameSyllable{idx};")

    # Normalize all temporary context-carrying space glyphs back to exact original space / NBSP
    fea.append("  lookup CleanupSpaces {")
    for sp in space_gs:
        for suf in space_tag_suffixes:
            fea.append(f"    sub {sp}.{suf} by {sp};")
    fea.append("  } CleanupSpaces;")

    # Expand SPOOF_WORD_MAP into Title Case accented, ALL CAPS accented, Title Case unaccented, and ALL CAPS unaccented
    expanded_spoof_map = {}
    for src, dst in SPOOF_WORD_MAP.items():
        if len(src) != len(dst):
            continue
        expanded_spoof_map[src] = dst
    for src, dst in list(SPOOF_WORD_MAP.items()):
        if len(src) != len(dst):
            continue
        expanded_spoof_map.setdefault(src.upper(), dst.upper())
        if len(src) > 1:
            a_src, a_dst = strip_vn_accents(src), strip_vn_accents(dst)
            if len(a_src) == len(a_dst):
                expanded_spoof_map.setdefault(a_src, a_dst)
                expanded_spoof_map.setdefault(a_src.upper(), a_dst.upper())

    # Pre-declare single-sub target lookups used by Spoof Vietnamese syllable swaps & Email domain/TLD swaps
    target_chars = sorted(set("".join(expanded_spoof_map.values())))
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
        for src, dst in sorted(expanded_spoof_map.items(), key=lambda kv: (-len(kv[0]), kv[0])):
            if len(src) != len(dst):
                continue
            ign_parts = [f"{cmap[ord(src[0])]}.pii_name'"] + [f"{cmap[ord(c)]}.pii_name" for c in src[1:]]
            lines.append(f"{indent}  ignore sub {' '.join(ign_parts)} @VN_ALL_PII;")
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

    # 4. Compile .fea into OpenType GSUB table (reusing compiled raw binary GSUB/GDEF bytes whenever
    # canonical GIDs 0..K and .fea text match — skips both feaLib AND otTables repack solver!)
    cache_key = (variant, canonical_prefix, fea_text)
    cached = _GSUB_CACHE.get(cache_key)
    if cached is not None:
        gsub_raw = DefaultTable("GSUB")
        gsub_raw.data = cached["GSUB"]
        font["GSUB"] = gsub_raw
        if cached["GDEF"] is not None:
            gdef_raw = DefaultTable("GDEF")
            gdef_raw.data = cached["GDEF"]
            font["GDEF"] = gdef_raw
        font.save(str(out_ttf))
    else:
        addOpenTypeFeaturesFromString(font, fea_text)
        font.save(str(out_ttf))
        saved = TTFont(str(out_ttf), lazy=True)
        _GSUB_CACHE[cache_key] = {
            "GSUB": saved.getTableData("GSUB"),
            "GDEF": saved.getTableData("GDEF") if "GDEF" in saved else None,
        }
        saved.close()

    ttf_size = out_ttf.stat().st_size

    # Save WOFF2 directly from the compiled TTF (0.05s instead of re-running GSUB compiler!)
    woff2.compress(str(out_ttf), str(out_woff2))
    woff2_size = out_woff2.stat().st_size

    tag = "cached" if cached is not None else "compiled"
    print(f"  [{tag:8s}] TTF: {out_ttf.name} ({ttf_size / 1024:.1f} KB) | WOFF2: {out_woff2.name} ({woff2_size / 1024:.1f} KB)", flush=True)
    return str(out_ttf), str(out_woff2)


_GSUB_CACHE = {}


def _build_group(group_tasks):
    results = []
    for fam_key, style_key, var_key, write_fea in group_tasks:
        results.append(build_font(variant=var_key, family=fam_key, style=style_key, write_fea=write_fea))
    return results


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

    # Group by variant (default / mask / spoof) so each parallel worker maximizes cross-family GSUB cache hits
    # (only 3 unique cmap glyph-name groups across all 5 families -> 9 total GSUB compiles for all 69 fonts!).
    groups = []
    total_tasks = 0
    for var_key in sel_variants:
        g = []
        for fam_key in sel_families:
            fam_styles = FAMILIES[fam_key]["styles"]
            for style_key in sel_styles:
                if style_key not in fam_styles:
                    continue
                w_fea = True if write_all_fea else (style_key == "regular")
                g.append((fam_key, style_key, var_key, w_fea))
        if g:
            groups.append(g)
            total_tasks += len(g)

    print(f"Compiling {total_tasks} Lexrail font variant(s) across {len(sel_families)} family/families ({len(groups)} variant workers)...", flush=True)
    if serial or len(groups) <= 1:
        for g in groups:
            _build_group(g)
    else:
        workers = min(os.cpu_count() or 2, len(groups))
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_build_group, g) for g in groups]
            for fut in as_completed(futs):
                fut.result()
    print(f"\nDone! Compiled {total_tasks} font variant(s) into {OUT_DIR}", flush=True)
