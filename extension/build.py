#!/usr/bin/env python3
"""
Build script for Lexrail ScreenShield (Manifest V3 Chrome/Edge extension).
1. Copies the 9 bundled Base .woff2 fonts from ../dist/ into extension/fonts/.
2. Generates crisp 16/32/48/128 PNG icons matching assets/favicon.svg (4x supersampled).
3. Packages a clean Chrome Web Store ZIP into ../dist-extension/.
"""

import json
import shutil
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

EXT_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXT_DIR.parent
DIST_FONTS_DIR = REPO_ROOT / "dist"
EXT_FONTS_DIR = EXT_DIR / "fonts"
EXT_ICONS_DIR = EXT_DIR / "icons"
ZIP_OUT_DIR = REPO_ROOT / "dist-extension"

BUNDLED_FONTS = [
    "LexrailSans.woff2",
    "LexrailSans-Medium.woff2",
    "LexrailSans-SemiBold.woff2",
    "LexrailSans-Bold.woff2",
    "LexrailSans-Italic.woff2",
    "LexrailViet.woff2",
    "LexrailViet-Bold.woff2",
    "LexrailCode.woff2",
    "LexrailCode-Bold.woff2",
]

ICON_SIZES = [16, 32, 48, 128]

# Exact geometric subpaths derived from assets/favicon.svg (viewBox -150 0 1024 1024, transform translate(108.6 153.6) scale(.7))
MARK_POLYGONS = [
    # Left-top + lower angled arm
    [
        (144.815, 162.917), (144.815, 650.0), (168.0, 661.0), (181.019, 658.46),
        (506.854, 470.339), (675.495, 540.192), (229.291, 797.808), (217.0, 801.0),
        (205.155, 797.808), (12.068, 686.329), (0.0, 665.427), (0.0, 283.597),
        (9.654, 264.288),
    ],
    # Bottom ribbon base
    [
        (0.0, 762.971), (205.155, 881.418), (217.0, 884.5), (229.291, 881.418),
        (724.077, 595.753), (724.077, 749.036), (712.009, 769.939), (277.563, 1020.766),
        (265.0, 1024.0), (253.427, 1020.766), (12.068, 881.418), (0.0, 860.515),
    ],
    # Upright pillar
    [
        (362.039, 0.0), (217.223, 108.612), (217.223, 561.16), (362.039, 452.548),
    ],
]

RUNTIME_PATHS = [
    "manifest.json",
    "background",
    "content",
    "popup",
    "fonts",
    "icons",
]

EXCLUDED_NAMES = {".DS_Store", "Thumbs.db", "__pycache__"}


def copy_fonts() -> list[Path]:
    EXT_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    # Remove any stale font files not in BUNDLED_FONTS
    for existing in EXT_FONTS_DIR.glob("*"):
        if existing.name not in BUNDLED_FONTS:
            existing.unlink()
    copied = []
    for name in BUNDLED_FONTS:
        src = DIST_FONTS_DIR / name
        if not src.exists():
            raise FileNotFoundError(f"Missing required base font: {src}")
        dst = EXT_FONTS_DIR / name
        shutil.copy2(src, dst)
        copied.append(dst)
    return copied


def render_icon(size: int) -> Path:
    scale_aa = 4
    canvas_sz = size * scale_aa
    img = Image.new("RGBA", (canvas_sz, canvas_sz), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    radius = int(round(canvas_sz * 0.21))
    # Deep navy rounded square (#050a24) with crisp subtle electric-blue border (#2f5bff)
    border_w = max(2, int(round(canvas_sz * 0.045)))
    draw.rounded_rectangle(
        [0, 0, canvas_sz - 1, canvas_sz - 1],
        radius=radius,
        fill="#050a24",
        outline="#2f5bff" if size >= 32 else "#1d3ab8",
        width=border_w,
    )

    # Subtle electric-blue corner accent badge in top-right (shield indicator)
    dot_r = canvas_sz * (0.12 if size <= 16 else 0.10)
    dot_cx = canvas_sz * 0.80
    dot_cy = canvas_sz * 0.20
    draw.ellipse(
        [dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r],
        fill="#2f5bff",
    )

    # Transform SVG viewBox (-150 0 1024 1024) + mark transform translate(108.6 153.6) scale(.7)
    def tx(x: float, y: float) -> tuple[float, float]:
        # Apply mark padding so it sits comfortably inside the rounded square
        mx = 108.6 + x * 0.72
        my = 148.0 + y * 0.72
        nx = (mx + 150.0) / 1024.0
        ny = my / 1024.0
        # Slight horizontal centering boost
        return (nx * canvas_sz * 0.96 + canvas_sz * 0.02, ny * canvas_sz * 0.94 + canvas_sz * 0.03)

    for poly in MARK_POLYGONS:
        pts = [tx(x, y) for x, y in poly]
        draw.polygon(pts, fill="#e6ebff")

    final = img.resize((size, size), Image.Resampling.LANCZOS)
    out = EXT_ICONS_DIR / f"icon-{size}.png"
    final.save(out, format="PNG", optimize=True)
    return out


def build_icons() -> list[Path]:
    EXT_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = []
    for sz in ICON_SIZES:
        p = render_icon(sz)
        with Image.open(p) as im:
            assert im.size == (sz, sz), f"Icon {p} size {im.size} != {(sz, sz)}"
        outputs.append(p)
    return outputs


def build_zip() -> Path:
    manifest = json.loads((EXT_DIR / "manifest.json").read_text(encoding="utf-8"))
    version = manifest["version"]
    ZIP_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_zip = ZIP_OUT_DIR / f"lexrail-screenshield-v{version}.zip"
    if out_zip.exists():
        out_zip.unlink()

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in RUNTIME_PATHS:
            target = EXT_DIR / rel
            if not target.exists():
                raise FileNotFoundError(f"Missing runtime path for ZIP: {target}")
            if target.is_file():
                zf.write(target, arcname=rel)
            else:
                for p in sorted(target.rglob("*")):
                    if not p.is_file():
                        continue
                    if any(part in EXCLUDED_NAMES for part in p.parts):
                        continue
                    if p.suffix in {".map", ".pyc", ".pyo"}:
                        continue
                    arcname = p.relative_to(EXT_DIR).as_posix()
                    zf.write(p, arcname=arcname)
    return out_zip


def main() -> None:
    fonts = copy_fonts()
    font_kb = sum(p.stat().st_size for p in fonts) / 1024
    print(f"Copied {len(fonts)} Base WOFF2 fonts ({font_kb:.1f} KB total) -> {EXT_FONTS_DIR}")

    icons = build_icons()
    print("Generated icons:", ", ".join(f"{p.name} ({p.stat().st_size} B)" for p in icons))

    zip_path = build_zip()
    print(f"Packaged CWS archive -> {zip_path} ({zip_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
