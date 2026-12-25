#!/usr/bin/env python3
"""
Lexrail Mono — Level 2 Font Hardening: Zero-Complete-Glyph Split-Stroke
========================================================================
Builds a hardened WOFF2/TTF where:
  1. Every glyph mapped in `cmap` is wiped to an EMPTY (0-contour) control glyph.
  2. Every renderable glyph is geometrically sliced along a per-glyph random diagonal line
     (boolean half-plane intersection under TrueType Non-Zero Winding Rule, preserving
     all inner holes like 0, 8, 9, g, Đ, ễ, ộ) into two fragments that overlap at the seam:
       - `f1`: advanceWidth = 0, lsb = f1.xMin
       - `f2`: advanceWidth = original advance, lsb = f2.xMin
     plus De Casteljau midpoint subdivision, ±1 UPEM micro-jitter, and contour rotation.
  3. A GSUB LookupType 2 (MultipleSubst: G -> [f1, f2]) is appended at the end of `calt`
     (or placed in `ccmp` when `keep_pii_rules=False`), so all Lexrail Mono Vietnamese PII
     rules (Mask / Spoof) still run intact on the empty control GIDs before fragments emit!
  4. `cmap` is cryptographically permuted into PUA (U+E000..U+E0FF), and the `post` table is
     stripped to Format 3.0 (ZERO glyph names leaked in the binary).

Security boundary (honest scope):
  - Defeats (0.0% recovery): exact `glyf` hash matching, structural bbox/contour matching,
    post-table name inspection, and isolated per-cmap-glyph rasterization/OCR.
  - Does NOT defeat (Analog Hole): an attacker who runs HarfBuzz/Chromium with `calt`/`ccmp`
    enabled (or parses GSUB LookupType 2 to merge [f1, f2]) and runs OCR/Vision on rendered output.
  - Never embed real sensitive production PII client-side expecting font obfuscation to protect it.
"""

import math
import secrets
from io import BytesIO
from pathlib import Path

import pathops
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen


def extract_contours_as_polygons(font: TTFont, gname: str, steps: int = 5):
    """Flatten a TrueType glyph's quadratic Bézier contours into closed polygon loops."""
    glyf = font["glyf"]
    g = glyf[gname]
    if g.numberOfContours == 0:
        return []
    coords, ends, flags = g.getCoordinates(glyf)
    if not coords:
        return []

    polys = []
    start = 0
    for end in ends:
        pts = [(float(coords[i][0]), float(coords[i][1])) for i in range(start, end + 1)]
        fl = [bool(flags[i] & 1) for i in range(start, end + 1)]
        start = end + 1
        if len(pts) < 2:
            continue

        expanded = []
        n = len(pts)
        for i in range(n):
            p0, on0 = pts[i], fl[i]
            p1, on1 = pts[(i + 1) % n], fl[(i + 1) % n]
            expanded.append((p0, on0))
            if not on0 and not on1:
                expanded.append((((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5), True))

        first_on = next((i for i, (_, on) in enumerate(expanded) if on), None)
        if first_on is None:
            mid = (
                (expanded[-1][0][0] + expanded[0][0][0]) * 0.5,
                (expanded[-1][0][1] + expanded[0][0][1]) * 0.5,
            )
            expanded.insert(0, (mid, True))
            first_on = 0
        expanded = expanded[first_on:] + expanded[:first_on]

        poly = []
        m = len(expanded)
        i = 0
        while i < m:
            p0, on0 = expanded[i]
            p1, on1 = expanded[(i + 1) % m]
            if on0 and on1:
                poly.append(p0)
                i += 1
            elif on0 and not on1:
                p2, _ = expanded[(i + 2) % m]
                for s in range(steps):
                    t = s / steps
                    mt = 1.0 - t
                    x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
                    y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
                    poly.append((x, y))
                i += 2
            else:
                i += 1
        if len(poly) >= 3:
            polys.append(poly)
    return polys


def clip_polygons_halfplane(polys, a: float, b: float, c: float):
    """Intersect a whole glyph (all contours, non-zero winding) with the half-plane a*x + b*y + c >= 0.

    This is a true boolean operation on the glyph as one shape. Clipping contour by contour
    (Sutherland-Hodgman) leaves zero-width bridges along the cut wherever the line crosses an open
    counter (N, g, u, y, n) or a hole (o, 0, 8). The +-1 UPEM jitter then opens those bridges
    into hairlines that show at display sizes.
    """
    shape = pathops.Path()
    pen = shape.getPen()
    for poly in polys:
        pen.moveTo(poly[0])
        for p in poly[1:]:
            pen.lineTo(p)
        pen.closePath()

    # Half-plane as a quad far larger than any glyph: (a, b) is the unit normal, (-b, a) runs along the cut
    far = 8192.0
    ox, oy = -a * c, -b * c
    half = pathops.Path()
    pen = half.getPen()
    pen.moveTo((ox - b * far, oy + a * far))
    pen.lineTo((ox + b * far, oy - a * far))
    pen.lineTo((ox + b * far + a * far, oy - a * far + b * far))
    pen.lineTo((ox - b * far + a * far, oy + a * far + b * far))
    pen.closePath()

    out = pathops.op(shape, half, pathops.PathOp.INTERSECTION, fix_winding=True, clockwise=True)
    return [[pt for _, pts in contour.segments for pt in pts] for contour in out.contours]


def polys_to_ttglyph(polys, rng):
    """Build a TrueType Glyph with De Casteljau midpoint insertion, ±1 UPEM jitter, and contour rotation."""
    pen = TTGlyphPen(None)
    valid = 0
    for poly in polys:
        if len(poly) < 3:
            continue
        pts = []
        n = len(poly)
        for i, (x, y) in enumerate(poly):
            jx = rng.randint(-1, 1)
            jy = rng.randint(-1, 1)
            pts.append((int(round(x)) + jx, int(round(y)) + jy))
            if rng.random() < 0.30:
                nx, ny = poly[(i + 1) % n]
                t = rng.uniform(0.3, 0.7)
                pts.append((int(round(x + t * (nx - x))), int(round(y + t * (ny - y)))))

        dedup = []
        for p in pts:
            if not dedup or dedup[-1] != p:
                dedup.append(p)
        if len(dedup) >= 2 and dedup[0] == dedup[-1]:
            dedup.pop()
        if len(dedup) < 3:
            continue
        rot = rng.randrange(len(dedup))
        dedup = dedup[rot:] + dedup[:rot]
        pen.moveTo(dedup[0])
        for p in dedup[1:]:
            pen.lineTo(p)
        pen.closePath()
        valid += 1
    return pen.glyph() if valid > 0 else Glyph()


def _build_fresh_gsub_ccmp(multi_map: dict):
    """Build a minimal GSUB table with ONLY `ccmp` MultipleSubst (used for Plain Anti-DOM mode)."""
    gsub_tbl = otTables.GSUB()
    gsub_tbl.Version = 0x00010000

    st = otTables.MultipleSubst()
    st.Format = 1
    st.mapping = multi_map
    lookup = otTables.Lookup()
    lookup.LookupType = 2
    lookup.LookupFlag = 0
    lookup.SubTable = [st]
    lookup.SubTableCount = 1

    gsub_tbl.LookupList = otTables.LookupList()
    gsub_tbl.LookupList.Lookup = [lookup]
    gsub_tbl.LookupList.LookupCount = 1

    feat = otTables.Feature()
    feat.FeatureParams = None
    feat.LookupListIndex = [0]
    feat.LookupCount = 1
    frec = otTables.FeatureRecord()
    frec.FeatureTag = "ccmp"
    frec.Feature = feat

    gsub_tbl.FeatureList = otTables.FeatureList()
    gsub_tbl.FeatureList.FeatureRecord = [frec]
    gsub_tbl.FeatureList.FeatureCount = 1

    def make_script(tag):
        lang = otTables.LangSys()
        lang.LookupOrder = None
        lang.ReqFeatureIndex = 0xFFFF
        lang.FeatureIndex = [0]
        lang.FeatureCount = 1
        sc = otTables.Script()
        sc.DefaultLangSys = lang
        sc.LangSysRecord = []
        sc.LangSysCount = 0
        srec = otTables.ScriptRecord()
        srec.ScriptTag = tag
        srec.Script = sc
        return srec

    gsub_tbl.ScriptList = otTables.ScriptList()
    gsub_tbl.ScriptList.ScriptRecord = [make_script("DFLT"), make_script("latn")]
    gsub_tbl.ScriptList.ScriptCount = 2
    return gsub_tbl


def harden_font_split_stroke(
    src_ttf: Path,
    keep_pii_rules: bool = True,
    scrub_family: str | None = None,
    flavor: str | None = "woff2",
):
    """
    Compile a Level 2 Zero-Complete-Glyph Split-Stroke font from a Lexrail Mono TTF.

    Args:
        src_ttf: Path to source TTF (LexrailMono.ttf, LexrailMono-Mask.ttf, or LexrailMono-Spoof.ttf).
        keep_pii_rules: If True, appends MultipleSubst at the end of `calt` after all PII lookups.
                        If False, replaces GSUB with a clean `ccmp`-only MultipleSubst (Plain text mode).
        scrub_family: Optional neutral family name to overwrite `name` records.
        flavor: Output format ("woff2" or None for raw TTF).

    Returns:
        (font_bytes, encode_fn, key_fingerprint, stats_dict)
    """
    rng = secrets.SystemRandom()
    font = TTFont(str(src_ttf))
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_order = list(font.getGlyphOrder())
    orig_cmap = dict(font.getBestCmap())

    if scrub_family:
        ps_name = "".join(ch for ch in scrub_family if ch.isalnum()) + "-Regular"
        for rec in font["name"].names:
            if rec.nameID in (1, 4):
                rec.string = scrub_family.encode(rec.getEncoding())
            elif rec.nameID == 6:
                rec.string = ps_name.encode(rec.getEncoding())
            elif rec.nameID == 3:
                rec.string = f"{ps_name}-1.0".encode(rec.getEncoding())

    # Identify all glyphs that can survive shaping and be rasterized
    base_glyph_set = set(orig_cmap.values())
    if keep_pii_rules:
        visible_targets = sorted(
            g for g in glyph_order
            if g not in ("space", "uni00A0", ".notdef")
            and (g in base_glyph_set or g.endswith(".safe") or g.endswith(".safe_num"))
        )
    else:
        visible_targets = sorted(base_glyph_set - {"space", "uni00A0", ".notdef"})

    multi_map = {}
    new_fragments = []
    for gname in visible_targets:
        polys = extract_contours_as_polygons(font, gname, steps=5)
        adv, _ = hmtx[gname]
        if not polys:
            continue

        all_pts = [p for poly in polys for p in poly]
        if min(p[0] for p in all_pts) == 0 and max(p[0] for p in all_pts) == adv:
            # Mask blocks fill the cell exactly: widen them a little so the jitter never opens a seam
            # between two neighbouring blocks
            bleed = adv * 0.015
            polys = [[(x - bleed if x == 0 else x + bleed if x == adv else x, y) for x, y in p] for p in polys]
        cx = sum(p[0] for p in all_pts) / len(all_pts)
        cy = sum(p[1] for p in all_pts) / len(all_pts)
        angle = rng.uniform(0.35, 2.75)
        a = math.cos(angle)
        b = math.sin(angle)
        c = -(a * cx + b * cy)
        seam_overlap = 8.0

        polys_a = [p for p in clip_polygons_halfplane(polys, a, b, c + seam_overlap) if len(p) >= 3]
        polys_b = [p for p in clip_polygons_halfplane(polys, -a, -b, -c + seam_overlap) if len(p) >= 3]

        f1_name = f"{gname}.f1"
        f2_name = f"{gname}.f2"
        g1 = polys_to_ttglyph(polys_a, rng)
        g2 = polys_to_ttglyph(polys_b, rng)
        glyf[f1_name] = g1
        glyf[f2_name] = g2
        g1.recalcBounds(glyf)
        g2.recalcBounds(glyf)
        hmtx[f1_name] = (0, g1.xMin if g1.numberOfContours != 0 else 0)
        hmtx[f2_name] = (adv, g2.xMin if g2.numberOfContours != 0 else 0)
        new_fragments.extend([f1_name, f2_name])
        multi_map[gname] = [f1_name, f2_name]

    # Shuffle fragment glyph order so f1/f2 are not adjacent in GID space
    rng.shuffle(new_fragments)
    glyph_order.extend(new_fragments)

    # Wipe ALL non-fragment glyphs to EMPTY (0-contour) control glyphs!
    for gname in glyph_order:
        if gname == ".notdef":
            continue
        if not (gname.endswith(".f1") or gname.endswith(".f2")):
            glyf[gname] = Glyph()

    font.setGlyphOrder(glyph_order)

    # Wire MultipleSubst lookup into GSUB
    if keep_pii_rules:
        gsub = font["GSUB"].table
        st = otTables.MultipleSubst()
        st.Format = 1
        st.mapping = multi_map
        lookup = otTables.Lookup()
        lookup.LookupType = 2
        lookup.LookupFlag = 0
        lookup.SubTable = [st]
        lookup.SubTableCount = 1

        new_idx = len(gsub.LookupList.Lookup)
        gsub.LookupList.Lookup.append(lookup)
        gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
        for frec in gsub.FeatureList.FeatureRecord:
            if frec.FeatureTag == "calt":
                frec.Feature.LookupListIndex.append(new_idx)
                frec.Feature.LookupCount = len(frec.Feature.LookupListIndex)
    else:
        font["GSUB"].table = _build_fresh_gsub_ccmp(multi_map)

    # Cryptographically permute `cmap` into Private Use Area (U+E000..U+E0FF)
    space_g = orig_cmap[0x20]
    cps = sorted(cp for cp in orig_cmap.keys() if cp != 0x20)
    pua_pool = [0xE000 + i for i in range(len(cps))]
    rng.shuffle(pua_pool)

    enc_map = {0x20: 0x20}
    new_cmap = {0x20: space_g}
    for cp, pua in zip(cps, pua_pool):
        enc_map[cp] = pua
        new_cmap[pua] = orig_cmap[cp]

    cmap_tables = []
    for pid, eid in [(0, 3), (3, 1)]:
        sub = CmapSubtable.newSubtable(4)
        sub.platformID = pid
        sub.platEncID = eid
        sub.language = 0
        sub.cmap = dict(new_cmap)
        cmap_tables.append(sub)
    font["cmap"].tables = cmap_tables

    # Strip ALL glyph names from `post` table (Format 3.0 -> zero glyph names leaked!)
    if "post" in font:
        font["post"].formatType = 3.0
        font["post"].extraNames = []
        font["post"].mapping = {}

    buf = BytesIO()
    if flavor:
        font.flavor = flavor
    font.save(buf)
    out_bytes = buf.getvalue()

    def encode(text: str) -> str:
        out = []
        for ch in text:
            if ch in ("\n", "\r", "\t"):
                out.append(ch)
            else:
                cp = ord(ch)
                assert cp in enc_map, f"Char {ch!r} (U+{cp:04X}) not in font cmap!"
                out.append(chr(enc_map[cp]))
        return "".join(out)

    fp = "".join(f"{(p - 0xE000) & 0xFF:02X}" for p in pua_pool[:4])
    stats = {
        "bytes": len(out_bytes),
        "sliced_glyphs": len(multi_map),
        "total_fragments": len(new_fragments),
        "cmap_entries": len(new_cmap),
        "post_format": font["post"].formatType if "post" in font else None,
    }
    return out_bytes, encode, fp, stats
