"""Build SutonnyPro Unicode OpenType (.ttf) fonts directly from SutonnyMJ outlines.

Architecture:
  - Preserves 100% authentic SutonnyMJ vector outlines (zero curve distortion)
  - Full modern Bengali Unicode cmap + Bangla digits + danda/ddanda + Taka sign
  - Locked single-glyph nukta consonants (য়/ড়/ঢ়) via `nukt` in both `bng2` and `beng`
  - True `half` composite glyphs (`bn_<c>.h`) for every Bengali consonant so HarfBuzz &
    DirectWrite (MS Word) ALWAYS reorder pre-base matras (ি, ে, ৈ) before 2- & 3-consonant clusters
  - Full `blwf` (্র, ্ব, ্ম, ্ল, ্ন, ্ণ) + `pstf` (্য) + `rphf` (র্) + `init` (word-initial ে/ৈ)
  - Complete `pres` / `blws` conjunct, half-form, phala & vowel-ligature engine using 100% untouched SutonnyMJ outlines (including authentic `ি`-কার, `ঁ`, and `র্`)
  - GPOS `blwm` anchor positioning for fallback Nukta
  - Normalized vertical metrics (fixes SutonnyMJ positive hhea.descent bug)

Usage:
    python scripts/build_font.py                 # build Regular only
    python scripts/build_font.py --all           # build Regular, Bold, Italic, BoldItalic
    python scripts/build_font.py --styles Bold Italic
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
GLYPH_MAP = json.loads((ROOT / CFG["paths"]["data_dir"] / "glyph_map.json").read_text(encoding="utf-8"))

STYLE_META: dict[str, dict[str, Any]] = {
    "Regular": {
        "subfamily": "Regular",
        "ps_suffix": "Regular",
        "weight": 400,
        "fsSelection": 0x00C0,  # REGULAR | USE_TYPO_METRICS
        "macStyle": 0x00,
        "italicAngle": 0.0,
        "latin_donor": r"C:\Windows\Fonts\times.ttf",
    },
    "Bold": {
        "subfamily": "Bold",
        "ps_suffix": "Bold",
        "weight": 700,
        "fsSelection": 0x00A0,  # BOLD | USE_TYPO_METRICS
        "macStyle": 0x01,
        "italicAngle": 0.0,
        "latin_donor": r"C:\Windows\Fonts\timesbd.ttf",
    },
    "Italic": {
        "subfamily": "Italic",
        "ps_suffix": "Italic",
        "weight": 400,
        "fsSelection": 0x0081,  # ITALIC | USE_TYPO_METRICS
        "macStyle": 0x02,
        "italicAngle": -11.0,
        "latin_donor": r"C:\Windows\Fonts\timesi.ttf",
    },
    "BoldItalic": {
        "subfamily": "Bold Italic",
        "ps_suffix": "BoldItalic",
        "weight": 700,
        "fsSelection": 0x00A1,  # BOLD | ITALIC | USE_TYPO_METRICS
        "macStyle": 0x03,
        "italicAngle": -11.0,
        "latin_donor": r"C:\Windows\Fonts\timesbi.ttf",
    },
}

# Standard special characters & symbols to replace/supplement from style-matched
# serif donor (Times New Roman scaled x0.54 to match SutonnyMJ punctuation height/weight):
# - Replaces SutonnyMJ's broken `@` (which was a Bijoy circled Bengali '২')
# - Adds all ASCII punctuation & common symbols missing because Bijoy reused their slots
SPECIAL_SYMBOL_IMPORTS: list[tuple[str, int]] = [
    ("at", 0x0040),            # @ (replaces broken Bijoy circled '২')
    ("dollar", 0x0024),        # $ (৳ remains at U+09F3)
    ("ampersand", 0x0026),     # &
    ("backslash", 0x005C),     # \ (॥ remains at U+0965)
    ("asciicircum", 0x005E),   # ^
    ("underscore", 0x005F),    # _
    ("grave", 0x0060),         # `
    ("bar", 0x007C),           # | (। remains at U+0964)
    ("asciitilde", 0x007E),    # ~
    ("endash", 0x2013),        # –
    ("ellipsis", 0x2026),      # …
    ("bullet", 0x2022),        # •
    ("multiply", 0x00D7),      # ×
    ("divide", 0x00F7),        # ÷
    ("plusminus", 0x00B1),     # ±
    ("degree", 0x00B0),        # °
    ("copyright", 0x00A9),     # ©
    ("registered", 0x00AE),    # ®
    ("trademark", 0x2122),     # ™
    ("section", 0x00A7),       # §
    ("paragraph", 0x00B6),     # ¶
    ("Euro", 0x20AC),          # €
    ("sterling", 0x00A3),      # £
    ("yen", 0x00A5),           # ¥
    ("guillemotleft", 0x00AB), # «
    ("guillemotright", 0x00BB),# »
]

# ASCII digits 0-9 -> Bengali digit glyph names (used by SutonnyPro BAN variant)
ASCII_TO_BN_DIGITS: list[tuple[int, str]] = [
    (0x0030, "bn_zero"),
    (0x0031, "bn_one"),
    (0x0032, "bn_two"),
    (0x0033, "bn_three"),
    (0x0034, "bn_four"),
    (0x0035, "bn_five"),
    (0x0036, "bn_six"),
    (0x0037, "bn_seven"),
    (0x0038, "bn_eight"),
    (0x0039, "bn_nine"),
]

# Consonants that can form pre-base `half` forms (all consonants except ৎ; plus ক্ষ & জ্ঞ)
HALF_CONSONANTS: list[str] = [
    "bn_ka", "bn_kha", "bn_ga", "bn_gha", "bn_nga",
    "bn_ca", "bn_cha", "bn_ja", "bn_jha", "bn_nya",
    "bn_tta", "bn_ttha", "bn_dda", "bn_ddha", "bn_nna",
    "bn_ta", "bn_tha", "bn_da", "bn_dha", "bn_na",
    "bn_pa", "bn_pha", "bn_ba", "bn_bha", "bn_ma",
    "bn_ya", "bn_la", "bn_sha", "bn_ssa", "bn_sa", "bn_ha",
    "bn_rra", "bn_rha", "bn_yya",
    "bn_ka_ssa", "bn_ja_nya",
]

# Consonants whose `virama + C` becomes a below-base phala in `blwf`
BLWF_MAP: dict[str, str] = {
    "bn_ra": "bn_ra.blwf",
    "bn_ba": "bn_ba.blwf",
    "bn_ma": "bn_ma.blwf",
    "bn_la": "bn_la.blwf",
    "bn_na": "bn_na.blwf",
    "bn_nna": "bn_na.blwf_left",
}


def make_empty_glyph() -> Glyph:
    g = Glyph()
    g.numberOfContours = 0
    return g


def make_composite_glyph(components: list[tuple[str, int, int]]) -> Glyph:
    g = Glyph()
    g.numberOfContours = -1
    g.components = []
    for idx, (gname, dx, dy) in enumerate(components):
        comp = GlyphComponent()
        comp.glyphName = gname
        comp.x = int(dx)
        comp.y = int(dy)
        comp.flags = 0x0002  # ARGS_ARE_XY_VALUES
        if idx == 0:
            comp.flags |= 0x0200  # USE_MY_METRICS
        g.components.append(comp)
    return g


def extract_nukta_from_rra(glyf_table: Any) -> Glyph:
    """Extract the exact 12-point nukta dot contour from SutonnyMJ's ড় (bn_rra)."""
    rra = glyf_table["bn_rra"]
    coords, end_pts, flags = rra.getCoordinates(glyf_table)
    start = 0
    best_slice = None
    best_y = 10**9
    for ep in end_pts:
        ys = [coords[i][1] for i in range(start, ep + 1)]
        avg_y = sum(ys) / len(ys)
        if avg_y < best_y:
            best_y = avg_y
            best_slice = (start, ep)
        start = ep + 1
    assert best_slice is not None
    s, e = best_slice
    dot_coords = list(coords[s : e + 1])
    dot_flags = list(flags[s : e + 1])
    xs = [p[0] for p in dot_coords]
    cx = (min(xs) + max(xs)) / 2.0
    shift_x = int(round(-250 - cx))

    g = Glyph()
    g.numberOfContours = 1
    g.coordinates = type(coords)([(x + shift_x, y) for x, y in dot_coords])
    g.endPtsOfContours = [len(dot_coords) - 1]
    g.flags = type(flags)(dot_flags)
    g.program = copy.deepcopy(rra.program)
    g.program.fromBytecode(b"")
    g.recalcBounds(glyf_table)
    return g


def make_shifted_glyph(glyf_table: Any, src_name: str, dx: int, dy: int) -> Glyph:
    """Create a clean translated copy of a SutonnyMJ outline (preserves exact curves)."""
    base = glyf_table[src_name]
    g = copy.deepcopy(base)
    g.expand(glyf_table)
    coords, end_pts, flags = g.getCoordinates(glyf_table)
    g.coordinates = type(coords)([(x + dx, y + dy) for x, y in coords])
    g.program.fromBytecode(b"")
    g.recalcBounds(glyf_table)
    return g


def get_nukta_dot_bounds(glyf_table: Any, gname: str) -> tuple[int, int, int, int]:
    """Return (xMin, yMin, xMax, yMax) of the lowest (nukta dot) contour of ড় or ঢ়."""
    g = glyf_table[gname]
    coords, end_pts, _ = g.getCoordinates(glyf_table)
    start = 0
    best_y = 10**9
    best_bb = (0, 0, 0, 0)
    for ep in end_pts:
        xs = [coords[i][0] for i in range(start, ep + 1)]
        ys = [coords[i][1] for i in range(start, ep + 1)]
        avg_y = sum(ys) / len(ys)
        if avg_y < best_y:
            best_y = avg_y
            best_bb = (min(xs), min(ys), max(xs), max(ys))
        start = ep + 1
    return best_bb


def make_dot_centered_deep_uukar(
    glyf_table: Any, hmtx_table: dict[str, tuple[int, int]], base_name: str, gap_y: int = 12
) -> Glyph:
    """Place bn_uukar.left directly centered under the nukta dot of ড় or ঢ়."""
    aw = hmtx_table[base_name][0]
    dx0, dy0, dx1, dy1 = get_nukta_dot_bounds(glyf_table, base_name)
    dot_cx_rel = (dx0 + dx1) / 2.0 - aw  # dot center relative to mark pen origin (x = aw)

    src = glyf_table["bn_uukar.left"]
    src.recalcBounds(glyf_table)
    coords, _, _ = src.getCoordinates(glyf_table)
    # Use the upper head/loop of ূ-কার (top 45% of its height) as its optical anchor center
    head_y_cut = src.yMax - (src.yMax - src.yMin) * 0.45
    head_xs = [x for x, y in coords if y >= head_y_cut]
    head_cx = (min(head_xs) + max(head_xs)) / 2.0

    shift_x = int(round(dot_cx_rel - head_cx))
    target_ymax = dy0 - gap_y
    shift_y = int(round(target_ymax - src.yMax))
    return make_shifted_glyph(glyf_table, "bn_uukar.left", shift_x, shift_y)


def import_scaled_glyph(donor_font: TTFont, cp: int, scale: float) -> tuple[Glyph, tuple[int, int]]:
    """Extract a clean simple outline from donor_font for codepoint cp, scaled to target UPM."""
    donor_cmap = donor_font.getBestCmap() or {}
    dname = donor_cmap[cp]
    dglyf = donor_font["glyf"]
    base = copy.deepcopy(dglyf[dname])
    base.expand(dglyf)
    coords, end_pts, flags = base.getCoordinates(dglyf)
    scaled_coords = [(int(round(x * scale)), int(round(y * scale))) for x, y in coords]
    g = Glyph()
    g.numberOfContours = len(end_pts)
    g.coordinates = type(coords)(scaled_coords)
    g.endPtsOfContours = list(end_pts)
    g.flags = type(flags)(flags)
    g.program = copy.deepcopy(base.program)
    g.program.fromBytecode(b"")
    g.recalcBounds(dglyf)
    aw_raw, _ = donor_font["hmtx"].metrics[dname]
    aw = int(round(aw_raw * scale))
    lsb = g.xMin if g.numberOfContours != 0 else 0
    return g, (aw, lsb)


def compute_glyph_bounds(font: TTFont, gname: str) -> tuple[int, int, int, int]:
    glyf = font["glyf"]
    g = glyf[gname]
    if g.numberOfContours == 0:
        return (0, 0, 0, 0)
    g.recalcBounds(glyf)
    return (g.xMin, g.yMin, g.xMax, g.yMax)


def build_feature_code(font: TTFont) -> str:
    """Generate comprehensive Bengali OpenType GSUB + GPOS (.fea) code for SutonnyPro."""
    glyph_order = set(font.getGlyphOrder())
    hmtx = font["hmtx"].metrics
    rules = GLYPH_MAP["contextual_rules"]

    uni_to_gname: dict[str, str] = {}
    for entry in GLYPH_MAP["glyphs"]:
        if entry["unicode_cp"] and entry["unicode_seq"]:
            uni_to_gname[entry["unicode_seq"]] = entry["target_name"]
    uni_to_gname["আ"] = "bn_aa"
    uni_to_gname["়"] = "bn_nukta"
    uni_to_gname["ড়"] = "bn_rra"
    uni_to_gname["ঢ়"] = "bn_rha"
    uni_to_gname["য়"] = "bn_yya"

    # Extract EXACT full-context matra variant rules from glyph_map.json
    # (prevents shared phalas like bn_bha.blwf / bn_la.blwf_left / bn_ra.blwf_farleft
    # from triggering left/post matra shifts on unrelated conjuncts like ম্ভু, হ্লু, হ্ণু, হ্রু, ক্ত্রু!)
    matra_rule_map: dict[str, list[tuple[str, ...]]] = {
        "bn_ukar.post": [],
        "bn_uukar.post": [],
        "bn_ukar.left": [],
        "bn_uukar.left": [],
        "bn_rkar.left": [],
    }
    seen_matra_rules: set[tuple[tuple[str, ...], str]] = set()
    for r in rules:
        gseq = r["glyphs"]
        if len(gseq) >= 2 and gseq[-1] in matra_rule_map:
            prefix = tuple(gseq[:-1])
            target_m = gseq[-1]
            if all(g in glyph_order for g in prefix) and (prefix, target_m) not in seen_matra_rules:
                seen_matra_rules.add((prefix, target_m))
                matra_rule_map[target_m].append(prefix)

    # Split 1-glyph vs multi-glyph prefixes for compact & exact GSUB emission
    single_ukar_left = sorted({p[0] for p in matra_rule_map["bn_ukar.left"] if len(p) == 1})
    single_uukar_left = sorted({p[0] for p in matra_rule_map["bn_uukar.left"] if len(p) == 1})
    single_rkar_left = sorted({p[0] for p in matra_rule_map["bn_rkar.left"] if len(p) == 1})
    single_ukar_post = sorted({p[0] for p in matra_rule_map["bn_ukar.post"] if len(p) == 1})
    single_uukar_post = sorted({p[0] for p in matra_rule_map["bn_uukar.post"] if len(p) == 1})

    multi_matra_rules: list[tuple[tuple[str, ...], str, str]] = []
    matra_src_for = {
        "bn_ukar.post": "bn_ukar",
        "bn_uukar.post": "bn_uukar",
        "bn_ukar.left": "bn_ukar",
        "bn_uukar.left": "bn_uukar",
        "bn_rkar.left": "bn_rkar",
    }
    for target_m, prefixes in matra_rule_map.items():
        src_m = matra_src_for[target_m]
        for p in prefixes:
            if len(p) >= 2:
                multi_matra_rules.append((p, src_m, target_m))
    # Sort longest prefix first (3-glyph before 2-glyph)
    multi_matra_rules.sort(key=lambda item: (-len(item[0]), item[0], item[1]))

    # Collect all 1-glyph pure conjuncts (2-consonant) from glyph_map.json
    # Each 2-consonant conjunct C1 + ্ + C2 arrives in `pres` as:
    #   - [C1, BLWF_MAP[C2]] if C2 in BLWF_MAP (e.g., ক্র, ত্র, ভ্র, দ্ব, ক্ম, দ্ম, হ্ম, হ্ন)
    #   - [C1.h, C2]         otherwise (e.g., ক্ত, ক্স, ত্ত, জ্জ, ল্ক, ষ্ট, ষ্ঠ, ষ্ণ, ক্ষ? akhn)
    fused_rules: list[tuple[list[str], str]] = []
    matras = set("ুূৃ")
    for r in rules:
        u = r["unicode"]
        if any(c in matras for c in u) or len(r["glyphs"]) != 1:
            continue
        target = r["glyphs"][0]
        if target in ("bn_ka_ssa", "bn_ja_nya"):
            continue  # handled in akhn
        if target == "bn_ka_ssa_ma":
            continue  # handled explicitly below (bn_ka_ssa + bn_ma.blwf)
        in_glyphs = [uni_to_gname[c] for c in u if c in uni_to_gname]
        if len(in_glyphs) == 3 and in_glyphs[1] == "bn_virama" and target in glyph_order:
            c1, _, c2 = in_glyphs
            if c2 in BLWF_MAP:
                # Primary bng2/beng form when C2 is a blwf consonant
                fused_rules.append(([c1, BLWF_MAP[c2]], target))
                # Also if C1 became C1.h (when another consonant follows, e.g., দ্ভ? no, e.g. জ্জ্ব or ক্ত্র)
                if f"{c1}.h" in glyph_order:
                    fused_rules.append(([f"{c1}.h", c2], target))
            else:
                # Primary bng2/beng form after `half` ran on C1+virama
                if f"{c1}.h" in glyph_order:
                    fused_rules.append(([f"{c1}.h", c2], target))
            # Fallback if virama was preserved directly
            fused_rules.append(([c1, "bn_virama", c2], target))

    # Base & ligature glyph inventory for GPOS fallback nukta anchors
    base_and_lig_glyphs: list[str] = []
    for entry in GLYPH_MAP["glyphs"]:
        gn = entry["target_name"]
        cat = entry["category"]
        if gn not in glyph_order:
            continue
        if cat in ("consonant", "nukta_consonant", "conjunct", "vowel_ligature", "vowel"):
            base_and_lig_glyphs.append(gn)
    base_and_lig_glyphs.append("bn_aa")

    # GDEF classes
    mark_glyphs = sorted([
        "bn_virama", "bn_nukta",
        "bn_candrabindu", "bn_candrabindu.aakar", "bn_candrabindu.aulength",
        "bn_rphf",
        "bn_ukar", "bn_ukar.left", "bn_ukar.deep", "bn_ukar.yaphala",
        "bn_uukar", "bn_uukar.left", "bn_uukar.deep_rra", "bn_uukar.deep_rha", "bn_uukar.yaphala",
        "bn_rkar", "bn_rkar.left", "bn_rkar.deep", "bn_rkar.yaphala",
    ])
    lig_glyphs = sorted([
        e["target_name"] for e in GLYPH_MAP["glyphs"]
        if e["category"] in ("conjunct", "vowel_ligature") and e["target_name"] in glyph_order
    ] + ["bn_aa"] + [f"{c}.h" for c in HALF_CONSONANTS if f"{c}.h" in glyph_order])
    base_glyphs = sorted([
        g for g in glyph_order
        if g not in mark_glyphs and g not in lig_glyphs and g not in (".notdef", ".null", "CR")
    ])

    # Fallback nukta anchor reference coords
    nukta_bb = compute_glyph_bounds(font, "bn_nukta")
    nk_cx = int(round((nukta_bb[0] + nukta_bb[2]) / 2.0))
    nk_y = 0

    lines: list[str] = []
    lines.append("# SutonnyPro OpenType Feature File (auto-generated by scripts/build_font.py)")
    lines.append("languagesystem DFLT dflt;")
    lines.append("languagesystem bng2 dflt;")
    lines.append("languagesystem beng dflt;")
    lines.append("")

    # GDEF
    lines.append("table GDEF {")
    lines.append(f"  GlyphClassDef [{' '.join(base_glyphs)}],")
    lines.append(f"                [{' '.join(lig_glyphs)}],")
    lines.append(f"                [{' '.join(mark_glyphs)}],")
    lines.append("                ;")
    lines.append("} GDEF;")
    lines.append("")

    # Classes
    lines.append(f"@UKAR_LEFT_SINGLE = [{' '.join(single_ukar_left)}];")
    lines.append(f"@UUKAR_LEFT_SINGLE = [{' '.join(single_uukar_left)}];")
    lines.append(f"@RKAR_LEFT_SINGLE = [{' '.join(single_rkar_left)}];")
    lines.append(f"@UKAR_POST_SINGLE = [{' '.join(single_ukar_post)}];")
    lines.append(f"@UUKAR_POST_SINGLE = [{' '.join(single_uukar_post)}];")
    lines.append("")

    # ------------------------------------------------------------------
    # PHASE 1: Basic Indic Shaping Lookups (pre-reordering)
    # ------------------------------------------------------------------

    # 1. NUKT: Permanently lock য়, ড়, ঢ়
    lines.append("lookup L_NUKT {")
    lines.append("  sub bn_ya bn_nukta by bn_yya;")
    lines.append("  sub bn_dda bn_nukta by bn_rra;")
    lines.append("  sub bn_ddha bn_nukta by bn_rha;")
    lines.append("} L_NUKT;")
    lines.append("")

    # 2. AKHN: Canonical Bengali akhands (ক্ষ, জ্ঞ)
    lines.append("lookup L_AKHN {")
    lines.append("  sub bn_ka bn_virama bn_ssa by bn_ka_ssa;")
    lines.append("  sub bn_ja bn_virama bn_nya by bn_ja_nya;")
    lines.append("} L_AKHN;")
    lines.append("")

    # 3. RPHF: Reph (র + ্ -> bn_rphf; auto-suppressed before ZWJ in র‍্যাব)
    lines.append("lookup L_RPHF {")
    lines.append("  sub bn_ra bn_virama by bn_rphf;")
    lines.append("} L_RPHF;")
    lines.append("")

    # 4. BLWF: Below-base phalas (্র, ্ব, ্ম, ্ল, ্ন, ্ণ)
    lines.append("lookup L_BLWF_BNG2 {")
    for c, blw in BLWF_MAP.items():
        lines.append(f"  sub bn_virama {c} by {blw};")
    lines.append("} L_BLWF_BNG2;")
    lines.append("")
    lines.append("lookup L_BLWF_BENG {")
    for c, blw in BLWF_MAP.items():
        lines.append(f"  sub {c} bn_virama by {blw};")
    lines.append("} L_BLWF_BENG;")
    lines.append("")

    # 5. HALF: Pre-base half forms for every Bengali consonant (ensures ি/ে/ৈ reorder before ALL clusters!)
    lines.append("lookup L_HALF {")
    for c in HALF_CONSONANTS:
        if f"{c}.h" in glyph_order:
            lines.append(f"  sub {c} bn_virama by {c}.h;")
    lines.append("} L_HALF;")
    lines.append("")

    # 6. PSTF: Ya-phala (্য)
    lines.append("lookup L_PSTF_BNG2 {")
    lines.append("  sub bn_virama bn_ya by bn_ya.pstf;")
    lines.append("} L_PSTF_BNG2;")
    lines.append("")
    lines.append("lookup L_PSTF_BENG {")
    lines.append("  sub bn_ya bn_virama by bn_ya.pstf;")
    lines.append("} L_PSTF_BENG;")
    lines.append("")

    # 7. INIT: Word-initial E-kar and Oi-kar
    lines.append("lookup L_INIT {")
    lines.append("  sub bn_ekar by bn_ekar.init;")
    lines.append("  sub bn_aikar by bn_aikar.init;")
    lines.append("} L_INIT;")
    lines.append("")

    # ------------------------------------------------------------------
    # PHASE 2: Post-reordering Conjunct, Half-form, Phala & Matra Engine
    # ------------------------------------------------------------------

    # 8. Fused single-glyph conjuncts (3-consonant & 2-consonant)
    lines.append("lookup L_CONJUNCTS_FUSED {")
    # 3-consonant fused ক্ষ্ম (arrives as bn_ka_ssa + bn_ma.blwf)
    lines.append("  sub bn_ka_ssa bn_ma.blwf by bn_ka_ssa_ma;")
    lines.append("  sub bn_ka_ssa.h bn_ma by bn_ka_ssa_ma;")
    lines.append("  sub bn_ka_ssa bn_virama bn_ma by bn_ka_ssa_ma;")
    emitted: set[tuple[str, ...]] = {
        ("bn_ka_ssa", "bn_ma.blwf"),
        ("bn_ka_ssa.h", "bn_ma"),
        ("bn_ka_ssa", "bn_virama", "bn_ma"),
    }
    for in_seq, target in sorted(fused_rules, key=lambda x: (-len(x[0]), x[0])):
        key = tuple(in_seq)
        if key in emitted:
            continue
        emitted.add(key)
        lines.append(f"  sub {' '.join(in_seq)} by {target};")
    lines.append("} L_CONJUNCTS_FUSED;")
    lines.append("")

    # 9. Replace virtual `C.h` (or base `C` before blwf) with authentic SutonnyMJ half-forms!
    lines.append("lookup L_TO_NGA_HALF { sub bn_nga.h by bn_nga.half; sub bn_nga by bn_nga.half; } L_TO_NGA_HALF;")
    lines.append("lookup L_TO_CA_HALF { sub bn_ca.h by bn_ca.half; } L_TO_CA_HALF;")
    lines.append("lookup L_TO_DA_HALF_L { sub bn_da.h by bn_da.half_left; } L_TO_DA_HALF_L;")
    lines.append("lookup L_TO_DA_HALF_T { sub bn_da.h by bn_da.half_top; } L_TO_DA_HALF_T;")
    lines.append("lookup L_TO_NA_HALF_L { sub bn_na.h by bn_na.half_left; } L_TO_NA_HALF_L;")
    lines.append("lookup L_TO_NA_HALF_T { sub bn_na.h by bn_na.half_top; sub bn_na by bn_na.half_top; } L_TO_NA_HALF_T;")
    lines.append("lookup L_TO_MA_HALF { sub bn_ma.h by bn_ma.half; sub bn_ma by bn_ma.half; } L_TO_MA_HALF;")
    lines.append("lookup L_TO_SSA_HALF { sub bn_ssa.h by bn_ssa.half; sub bn_ssa by bn_ssa.half; } L_TO_SSA_HALF;")
    lines.append("lookup L_TO_SA_HALF { sub bn_sa.h by bn_sa.half; sub bn_sa by bn_sa.half; } L_TO_SA_HALF;")
    lines.append("")

    lines.append("lookup L_CTX_HALF {")
    # ঙ + half: ঙ্খ, ঙ্ঘ, ঙ্ম (bn_nga + bn_ma.blwf or bn_nga.h + bn_ma), ঙ্ক্ষ
    lines.append("  sub bn_nga.h' lookup L_TO_NGA_HALF [bn_kha bn_gha bn_ma bn_ka_ssa];")
    lines.append("  sub bn_nga' lookup L_TO_NGA_HALF bn_ma.blwf;")
    # চ + half: চ্চ, চ্ছ, চ্ছ্ব, চ্ছ্র, চ্ঞ
    lines.append("  sub bn_ca.h' lookup L_TO_CA_HALF [bn_ca bn_cha bn_nya];")
    # দ + half: দ্গ, দ্ঘ (left), দ্ভ, দ্ভ্র (top)
    lines.append("  sub bn_da.h' lookup L_TO_DA_HALF_L [bn_ga bn_gha];")
    lines.append("  sub bn_da.h' lookup L_TO_DA_HALF_T [bn_bha bn_bha_ra];")
    # ন + half: ন্ট, ন্দ, ন্দ্ব, ন্দ্র (left), ন্ত, ন্ত্র, ন্ত্ব, ন্থ, ন্ব (top)
    lines.append("  sub bn_na.h' lookup L_TO_NA_HALF_L [bn_tta bn_da bn_da_ba];")
    lines.append("  sub bn_na.h' lookup L_TO_NA_HALF_T [bn_ta bn_ta_ra bn_tha bn_ba];")
    lines.append("  sub bn_na' lookup L_TO_NA_HALF_T bn_ba.blwf;")
    # ম + half: ম্প, ম্প্ল, ম্ভ, ম্ভ্র (from bn_ma.h) AND ম্ন, ম্ব, ম্ম, ম্র, ম্ল (from bn_ma + blwf)
    lines.append("  sub bn_ma.h' lookup L_TO_MA_HALF [bn_pa bn_bha bn_bha_ra bn_na bn_ba bn_ma bn_la];")
    lines.append("  sub bn_ma' lookup L_TO_MA_HALF [bn_na.blwf bn_ba.blwf bn_ma.blwf bn_ra.blwf bn_la.blwf];")
    # ষ + half: ষ্ক, ষ্ক্র, ষ্প, ষ্প্র (from bn_ssa.h) AND ষ্ম (from bn_ssa + bn_ma.blwf)
    lines.append("  sub bn_ssa.h' lookup L_TO_SSA_HALF [bn_ka bn_ka_ra bn_pa bn_ma];")
    lines.append("  sub bn_ssa' lookup L_TO_SSA_HALF bn_ma.blwf;")
    # স + half: স্ক, স্ক্র, স্ক্ল, স্ত, স্ত্ব, স্ত্র, স্থ, স্প, স্প্ল (from bn_sa.h) AND স্ন, স্ব, স্ম, স্র, স্ল (from bn_sa + blwf)
    lines.append("  sub bn_sa.h' lookup L_TO_SA_HALF [bn_ka bn_ka_ra bn_ta bn_ta_ra bn_tha bn_pa bn_na bn_ba bn_ma bn_la];")
    lines.append("  sub bn_sa' lookup L_TO_SA_HALF [bn_na.blwf bn_ba.blwf bn_ma.blwf bn_ra.blwf bn_la.blwf];")
    lines.append("} L_CTX_HALF;")
    lines.append("")

    # 10. Subjoined consonant forms right after SutonnyMJ half-forms
    lines.append("lookup L_SUB_AFTER_HALF_TA { sub bn_ta by bn_ta.blwf; sub bn_ta_ra by bn_ta_ra.blwf; sub bn_tha by bn_tha.blwf; sub bn_ba by bn_ba.blwf_high; sub bn_ba.blwf by bn_ba.blwf_high; } L_SUB_AFTER_HALF_TA;")
    lines.append("lookup L_SUB_AFTER_HALF_BHA { sub bn_bha by bn_bha.blwf; sub bn_bha_ra by bn_bha_ra.blwf; } L_SUB_AFTER_HALF_BHA;")
    lines.append("lookup L_SUB_AFTER_HALF_KA { sub bn_ka by bn_ka.blwf; sub bn_ka_ra by bn_ka_ra.blwf; } L_SUB_AFTER_HALF_KA;")
    lines.append("lookup L_SUB_AFTER_HALF_PA { sub bn_pa by bn_pa.blwf; } L_SUB_AFTER_HALF_PA;")
    lines.append("lookup L_SUB_AFTER_HALF_MA { sub bn_ma by bn_ma.blwf_high; sub bn_ma.blwf by bn_ma.blwf_high; } L_SUB_AFTER_HALF_MA;")
    lines.append("lookup L_SUB_AFTER_HALF_NGA_MA { sub bn_ma.blwf by bn_ma; } L_SUB_AFTER_HALF_NGA_MA;")
    lines.append("")
    lines.append("lookup L_CTX_SUB_AFTER_HALF {")
    # ঙ্ম uses bn_nga.half + full bn_ma!
    lines.append("  sub bn_nga.half bn_ma.blwf' lookup L_SUB_AFTER_HALF_NGA_MA;")
    lines.append("  sub [bn_na.half_top bn_sa.half] [bn_ta bn_ta_ra bn_tha bn_ba bn_ba.blwf]' lookup L_SUB_AFTER_HALF_TA;")
    lines.append("  sub [bn_da.half_top bn_ma.half] [bn_bha bn_bha_ra]' lookup L_SUB_AFTER_HALF_BHA;")
    lines.append("  sub [bn_ssa.half bn_sa.half] [bn_ka bn_ka_ra]' lookup L_SUB_AFTER_HALF_KA;")
    lines.append("  sub [bn_ma.half bn_ssa.half bn_sa.half] bn_pa' lookup L_SUB_AFTER_HALF_PA;")
    lines.append("  sub [bn_ma.half bn_ssa.half bn_sa.half] [bn_ma bn_ma.blwf]' lookup L_SUB_AFTER_HALF_MA;")
    lines.append("  sub bn_ma.half [bn_ba bn_ba.blwf]' lookup L_SUB_AFTER_HALF_TA;")
    lines.append("} L_CTX_SUB_AFTER_HALF;")
    lines.append("")

    # 11. Contextual phala variant selection (exact SutonnyMJ geometry per preceding base)
    lines.append("lookup L_PHALA_VARIANTS {")
    # ba-phala variants
    lines.append("  sub [bn_ka bn_cha bn_ja_ja bn_tta bn_ta bn_ta_ta bn_tha bn_ta.blwf] bn_ba.blwf' by bn_ba.blwf_low;")
    lines.append("  sub [bn_sha] bn_ba.blwf' by bn_ba.blwf_high;")
    lines.append("  sub [bn_dha bn_ba bn_ha] bn_ba.blwf' by bn_ba.blwf_post;")
    # la-phala left-shifted variant
    lines.append("  sub [bn_ka bn_pha bn_ka.blwf bn_ha] bn_la.blwf' by bn_la.blwf_left;")
    # na-phala left-shifted variant
    lines.append("  sub [bn_ka bn_ka_ssa bn_ha] bn_na.blwf' by bn_na.blwf_left;")
    # ra-phala variants (high & far-left)
    lines.append("  sub [bn_ga bn_pa bn_sha bn_pa.blwf] bn_ra.blwf' by bn_ra.blwf_high;")
    lines.append("  sub [bn_ka_ta bn_nga_ka bn_cha bn_na_dha bn_pha bn_la_pha bn_sa_pha bn_ha] bn_ra.blwf' by bn_ra.blwf_farleft;")
    lines.append("} L_PHALA_VARIANTS;")
    lines.append("")

    # 12. Ya-phala + below-base matra alignment (must run BEFORE vowel ligatures & matra variants!)
    lines.append("lookup L_MATRA_YAPHALA {")
    lines.append("  sub bn_ukar' bn_ya.pstf by bn_ukar.yaphala;")
    lines.append("  sub bn_uukar' bn_ya.pstf by bn_uukar.yaphala;")
    lines.append("  sub bn_rkar' bn_ya.pstf by bn_rkar.yaphala;")
    lines.append("} L_MATRA_YAPHALA;")
    lines.append("")

    # 13. Vowel ligatures (গু, শু, হু, হৃ, ন্তু, স্তু)
    lines.append("lookup L_VOWEL_LIG {")
    lines.append("  sub bn_ga bn_ukar by bn_ga_ukar;")
    lines.append("  sub bn_sha bn_ukar by bn_sha_ukar;")
    lines.append("  sub bn_ha bn_ukar by bn_ha_ukar;")
    lines.append("  sub bn_ha bn_rkar by bn_ha_rkar;")
    lines.append("  sub bn_ta.blwf bn_ukar by bn_ta_ukar.blws;")
    lines.append("} L_VOWEL_LIG;")
    lines.append("")

    # 14. Exact full-context below/post matra variants (longest prefix first)
    lines.append("lookup L_MATRA_VARIANTS {")
    lines.append("  # Nukta-safe deep u/uu/ri-kar for ড় and ঢ় (centered directly below nukta dot)")
    lines.append("  sub [bn_rra bn_rha] bn_ukar' by bn_ukar.deep;")
    lines.append("  sub bn_rra bn_uukar' by bn_uukar.deep_rra;")
    lines.append("  sub bn_rha bn_uukar' by bn_uukar.deep_rha;")
    lines.append("  sub [bn_rra bn_rha] bn_rkar' by bn_rkar.deep;")
    lines.append("  # Exact 3-glyph and 2-glyph conjunct contexts from SutonnyMJ")
    for prefix, src_m, target_m in multi_matra_rules:
        lines.append(f"  sub {' '.join(prefix)} {src_m}' by {target_m};")
    lines.append("  # Exact 1-glyph base contexts from SutonnyMJ")
    lines.append("  sub @UKAR_POST_SINGLE bn_ukar' by bn_ukar.post;")
    lines.append("  sub @UUKAR_POST_SINGLE bn_uukar' by bn_uukar.post;")
    lines.append("  sub @UKAR_LEFT_SINGLE bn_ukar' by bn_ukar.left;")
    lines.append("  sub @UUKAR_LEFT_SINGLE bn_uukar' by bn_uukar.left;")
    lines.append("  sub @RKAR_LEFT_SINGLE bn_rkar' by bn_rkar.left;")
    lines.append("} L_MATRA_VARIANTS;")
    lines.append("")

    # 15. Above-base Chandrabindu alignment over Aa-kar / O-kar / Au-kar (চাঁদ, ছোঁয়া, বাঁশি, পৌঁছে)
    lines.append("lookup L_ABVS_CB {")
    lines.append("  sub bn_aakar bn_candrabindu' by bn_candrabindu.aakar;")
    lines.append("  sub bn_aulength bn_candrabindu' by bn_candrabindu.aulength;")
    lines.append("} L_ABVS_CB;")
    lines.append("")

    # ------------------------------------------------------------------
    # FEATURE ASSIGNMENTS (both bng2 and beng)
    # ------------------------------------------------------------------
    lines.append("feature nukt {")
    lines.append("  script bng2; lookup L_NUKT;")
    lines.append("  script beng; lookup L_NUKT;")
    lines.append("} nukt;")
    lines.append("")

    lines.append("feature akhn {")
    lines.append("  script bng2; lookup L_AKHN;")
    lines.append("  script beng; lookup L_AKHN;")
    lines.append("} akhn;")
    lines.append("")

    lines.append("feature rphf {")
    lines.append("  script bng2; lookup L_RPHF;")
    lines.append("  script beng; lookup L_RPHF;")
    lines.append("} rphf;")
    lines.append("")

    lines.append("feature blwf {")
    lines.append("  script bng2; lookup L_BLWF_BNG2;")
    lines.append("  script beng; lookup L_BLWF_BENG;")
    lines.append("} blwf;")
    lines.append("")

    lines.append("feature half {")
    lines.append("  script bng2; lookup L_HALF;")
    lines.append("  script beng; lookup L_HALF;")
    lines.append("} half;")
    lines.append("")

    lines.append("feature pstf {")
    lines.append("  script bng2; lookup L_PSTF_BNG2;")
    lines.append("  script beng; lookup L_PSTF_BENG;")
    lines.append("} pstf;")
    lines.append("")

    lines.append("feature init {")
    lines.append("  script bng2; lookup L_INIT;")
    lines.append("  script beng; lookup L_INIT;")
    lines.append("} init;")
    lines.append("")

    lines.append("feature pres {")
    for sc in ("bng2", "beng"):
        lines.append(f"  script {sc};")
        lines.append("    lookup L_CONJUNCTS_FUSED;")
        lines.append("    lookup L_CTX_HALF;")
        lines.append("    lookup L_CTX_SUB_AFTER_HALF;")
        lines.append("    lookup L_PHALA_VARIANTS;")
    lines.append("} pres;")
    lines.append("")

    lines.append("feature abvs {")
    lines.append("  script bng2; lookup L_ABVS_CB;")
    lines.append("  script beng; lookup L_ABVS_CB;")
    lines.append("} abvs;")
    lines.append("")

    lines.append("feature blws {")
    for sc in ("bng2", "beng"):
        lines.append(f"  script {sc};")
        lines.append("    lookup L_MATRA_YAPHALA;")
        lines.append("    lookup L_VOWEL_LIG;")
        lines.append("    lookup L_MATRA_VARIANTS;")
    lines.append("} blws;")
    lines.append("")

    # ------------------------------------------------------------------
    # GPOS: Keep SutonnyMJ's native hand-tuned (0,0) positioning for ঁ and র্,
    # and anchor fallback bn_nukta cleanly under any arbitrary consonant.
    # ------------------------------------------------------------------
    lines.append(f"markClass bn_nukta <anchor {nk_cx} {nk_y}> @MC_BOT_NUKTA;")
    lines.append("")

    lines.append("lookup L_BLWM_NUKTA {")
    for gn in sorted(set(base_and_lig_glyphs)):
        if gn not in glyph_order:
            continue
        xMin, yMin, xMax, yMax = compute_glyph_bounds(font, gn)
        ax = int(round((xMin + xMax) * 0.5)) if xMax > xMin else 250
        ay = min(0, yMin - 10)
        lines.append(f"  pos base {gn} <anchor {ax} {ay}> mark @MC_BOT_NUKTA;")
    lines.append("} L_BLWM_NUKTA;")
    lines.append("")

    lines.append("feature blwm {")
    lines.append("  script bng2; lookup L_BLWM_NUKTA;")
    lines.append("  script beng; lookup L_BLWM_NUKTA;")
    lines.append("} blwm;")
    lines.append("")

    return "\n".join(lines)


def rebuild_name_table(font: TTFont, family: str, style_key: str, version: str) -> None:
    meta = STYLE_META[style_key]
    subfamily = meta["subfamily"]
    full_name = family if style_key == "Regular" else f"{family} {subfamily}"
    ps_name = f"{family.replace(' ', '')}-{meta['ps_suffix']}"
    unique_id = f"{version};SPRO;{ps_name}"

    name_table = newTable("name")
    name_table.names = []

    records = {
        0: f"Copyright (c) 2026 {family} Unicode Project (Private Build)",
        1: family,
        2: subfamily,
        3: unique_id,
        4: full_name,
        5: f"Version {version}",
        6: ps_name,
        16: family,
        17: subfamily,
    }
    for nid, text in records.items():
        name_table.setName(text, nid, 3, 1, 0x0409)
        name_table.setName(text, nid, 1, 0, 0)

    font["name"] = name_table


def rebuild_cmap_table(font: TTFont, cp_to_gname: dict[int, str]) -> None:
    cmap_table = newTable("cmap")
    cmap_table.tableVersion = 0
    cmap_table.tables = []

    for platform_id, plat_enc_id in [(0, 3), (3, 1)]:
        sub4 = CmapSubtable.newSubtable(4)
        sub4.platformID = platform_id
        sub4.platEncID = plat_enc_id
        sub4.language = 0
        sub4.cmap = {cp: gn for cp, gn in cp_to_gname.items() if cp <= 0xFFFF}
        cmap_table.tables.append(sub4)

    for platform_id, plat_enc_id in [(0, 4), (3, 10)]:
        sub12 = CmapSubtable.newSubtable(12)
        sub12.platformID = platform_id
        sub12.platEncID = plat_enc_id
        sub12.language = 0
        sub12.cmap = dict(cp_to_gname)
        cmap_table.tables.append(sub12)

    font["cmap"] = cmap_table


def compile_style(style_key: str, *, ban_variant: bool = False) -> Path:
    src_file = ROOT / CFG["source_fonts"][style_key]
    family = CFG["ban_family_name"] if ban_variant else CFG["target_family_name"]
    file_prefix = family.replace(" ", "")
    version = CFG["version"]
    meta = STYLE_META[style_key]

    font = TTFont(src_file)
    old_order = font.getGlyphOrder()
    old_glyf = font["glyf"]
    old_hmtx = font["hmtx"].metrics

    for drop_tag in ("LTSH", "VDMX", "hdmx", "GSUB", "GPOS", "GDEF"):
        if drop_tag in font:
            del font[drop_tag]

    new_order: list[str] = []
    new_glyf_dict: dict[str, Glyph] = {}
    new_hmtx: dict[str, tuple[int, int]] = {}
    cp_to_gname: dict[int, str] = {}

    for entry in GLYPH_MAP["glyphs"]:
        gid = entry["gid"]
        src_name = old_order[gid]
        tname = entry["target_name"]
        if entry["category"] == "unused_empty":
            continue

        new_order.append(tname)
        new_glyf_dict[tname] = copy.deepcopy(old_glyf[src_name])
        new_hmtx[tname] = old_hmtx[src_name]

        if entry["unicode_cp"]:
            cp = int(entry["unicode_cp"][2:], 16)
            cp_to_gname[cp] = tname

    font.setGlyphOrder(new_order)
    font["glyf"].glyphs = new_glyf_dict
    font["hmtx"].metrics = new_hmtx

    # Synthesize utility & variant glyphs purely from SutonnyMJ's own outlines
    aw_a = new_hmtx["bn_a"][0]
    aw_aakar = new_hmtx["bn_aakar"][0]
    aw_ekar = new_hmtx["bn_ekar"][0]
    aw_aulength = new_hmtx["bn_aulength"][0]
    aw_yaphala = new_hmtx["bn_ya.pstf"][0]

    synth_defs: list[tuple[str, Glyph, tuple[int, int] | None, int | None]] = [
        ("bn_aa", make_composite_glyph([("bn_a", 0, 0), ("bn_aakar", aw_a, 0)]), (aw_a + aw_aakar, new_hmtx["bn_a"][1]), 0x0986),
        ("bn_nukta", extract_nukta_from_rra(font["glyf"]), None, 0x09BC),
        ("bn_okar", make_composite_glyph([("bn_ekar", 0, 0), ("bn_aakar", aw_ekar, 0)]), (aw_ekar + aw_aakar, new_hmtx["bn_ekar"][1]), 0x09CB),
        ("bn_aukar", make_composite_glyph([("bn_ekar", 0, 0), ("bn_aulength", aw_ekar, 0)]), (aw_ekar + aw_aulength, new_hmtx["bn_ekar"][1]), 0x09CC),
        ("uni200C", make_empty_glyph(), (0, 0), 0x200C),
        ("uni200D", make_empty_glyph(), (0, 0), 0x200D),
        # Fix 1: Dot-centered deep uu-kar & ri-kar for ড়ূ/ঢ়ূ/ড়ৃ/ঢ়ৃ (per-base & per-style precision)
        ("bn_uukar.deep_rra", make_dot_centered_deep_uukar(font["glyf"], font["hmtx"].metrics, "bn_rra", gap_y=12), None, None),
        ("bn_uukar.deep_rha", make_dot_centered_deep_uukar(font["glyf"], font["hmtx"].metrics, "bn_rha", gap_y=16), None, None),
        ("bn_rkar.deep", make_shifted_glyph(font["glyf"], "bn_rkar.left", 0, -165), None, None),
        # Fix 2: Ya-phala-aligned u/uu/ri-kar (+aw_yaphala right shift to match SutonnyMJ)
        ("bn_ukar.yaphala", make_shifted_glyph(font["glyf"], "bn_ukar", aw_yaphala, 0), None, None),
        ("bn_uukar.yaphala", make_shifted_glyph(font["glyf"], "bn_uukar", aw_yaphala, 0), None, None),
        ("bn_rkar.yaphala", make_shifted_glyph(font["glyf"], "bn_rkar", aw_yaphala, 0), None, None),
        # Fix 3: Aa-kar / Au-length-aligned Chandrabindu (-aw left shift to match SutonnyMJ)
        ("bn_candrabindu.aakar", make_shifted_glyph(font["glyf"], "bn_candrabindu", -aw_aakar, 0), None, None),
        ("bn_candrabindu.aulength", make_shifted_glyph(font["glyf"], "bn_candrabindu", -aw_aulength, 0), None, None),
    ]

    for sname, sglyph, smetrics, scp in synth_defs:
        new_order.append(sname)
        font["glyf"].glyphs[sname] = sglyph
        if smetrics is None:
            sglyph.recalcBounds(font["glyf"])
            font["hmtx"].metrics[sname] = (0, sglyph.xMin)
        else:
            font["hmtx"].metrics[sname] = smetrics
        if scp is not None:
            cp_to_gname[scp] = sname

    # Import/replace standard special characters & symbols from style-matched serif donor
    donor_path = Path(meta["latin_donor"])
    if donor_path.exists():
        donor_font = TTFont(donor_path)
        donor_scale = 0.54  # Matches SutonnyMJ punctuation cap-height (~750-790) & stroke proportions
        for gname, cp in SPECIAL_SYMBOL_IMPORTS:
            iglyph, imetrics = import_scaled_glyph(donor_font, cp, donor_scale)
            if gname not in font["glyf"].glyphs:
                new_order.append(gname)
            font["glyf"].glyphs[gname] = iglyph
            font["hmtx"].metrics[gname] = imetrics
            cp_to_gname[cp] = gname

    # Synthesize composite `half` fallback glyphs (`bn_C.h = C + virama`) for every consonant
    # so `bng2` / `beng` ALWAYS moves pre-base matras (ি/ে/ৈ) before ALL 2- and 3-consonant clusters,
    # and any rare unligated cluster gracefully displays C + ্!
    for cname in HALF_CONSONANTS:
        if cname not in font["glyf"].glyphs:
            continue
        hname = f"{cname}.h"
        c_aw, c_lsb = font["hmtx"].metrics[cname]
        hglyph = make_composite_glyph([(cname, 0, 0), ("bn_virama", c_aw, 0)])
        new_order.append(hname)
        font["glyf"].glyphs[hname] = hglyph
        font["hmtx"].metrics[hname] = (c_aw, c_lsb)

    cp_to_gname.setdefault(0x09F0, "bn_ra")
    cp_to_gname.setdefault(0x09F1, "bn_ra")

    # BAN variant (NikoshBAN-style): map ASCII 0-9 (Numpad / T9) to Bengali digits ০-৯
    if ban_variant:
        for ascii_cp, bn_digit_glyph in ASCII_TO_BN_DIGITS:
            cp_to_gname[ascii_cp] = bn_digit_glyph

    font.setGlyphOrder(new_order)
    font["maxp"].numGlyphs = len(new_order)

    font["post"].formatType = 2.0
    font["post"].extraNames = []
    font["post"].mapping = {}
    font["post"].italicAngle = meta["italicAngle"]

    # Normalize vertical metrics (fixes SutonnyMJ positive hhea.descent = +296
    # and gives ample clipping headroom for deep nukta marks ড়ূ/ঢ়ূ/ড়ৃ/ঢ়ৃ)
    hhea = font["hhea"]
    hhea.ascent = 1020
    hhea.descent = -420
    hhea.lineGap = 0

    os2 = font["OS/2"]
    os2.version = 4
    os2.usWeightClass = meta["weight"]
    os2.fsSelection = meta["fsSelection"]
    os2.sTypoAscender = 1020
    os2.sTypoDescender = -420
    os2.sTypoLineGap = 0
    os2.usWinAscent = 1040
    os2.usWinDescent = 570
    os2.ulUnicodeRange1 = (1 << 0) | (1 << 1) | (1 << 16) | (1 << 31)
    os2.ulUnicodeRange2 = (1 << 1) | (1 << 3) | (1 << 6)
    os2.ulUnicodeRange3 = 0
    os2.ulUnicodeRange4 = 0
    os2.ulCodePageRange1 = 1
    os2.ulCodePageRange2 = 0
    os2.achVendID = "SPRO"

    head = font["head"]
    head.macStyle = meta["macStyle"]
    head.fontRevision = float(version)

    rebuild_name_table(font, family, style_key, version)
    rebuild_cmap_table(font, cp_to_gname)

    fea_code = build_feature_code(font)
    fea_dir = ROOT / CFG["paths"]["fea_dir"]
    fea_dir.mkdir(parents=True, exist_ok=True)
    base_prefix = CFG["target_family_name"].replace(" ", "")
    fea_path = fea_dir / f"{base_prefix}-{style_key}.fea"
    if not ban_variant or not fea_path.exists():
        fea_path.write_text(fea_code, encoding="utf-8")

    addOpenTypeFeaturesFromString(font, fea_code, filename=str(fea_path))

    dist_dir = ROOT / CFG["paths"]["dist_dir"]
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_ttf = dist_dir / f"{file_prefix}-{meta['ps_suffix']}.ttf"
    font.save(out_ttf)
    return out_ttf


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile SutonnyPro and SutonnyPro BAN Unicode OpenType TTF fonts.")
    parser.add_argument("--all", action="store_true", help="Compile all 4 styles (Regular, Bold, Italic, BoldItalic)")
    parser.add_argument("--styles", nargs="+", choices=list(STYLE_META.keys()), help="Specific styles to compile")
    parser.add_argument(
        "--variant",
        choices=["standard", "ban", "both"],
        default="both",
        help="Which font family variant(s) to compile (default: both)",
    )
    args = parser.parse_args()

    if args.all:
        styles = list(STYLE_META.keys())
    elif args.styles:
        styles = args.styles
    else:
        styles = ["Regular"]

    variants = (
        [False, True]
        if args.variant == "both"
        else ([True] if args.variant == "ban" else [False])
    )

    for is_ban in variants:
        for style in styles:
            out = compile_style(style, ban_variant=is_ban)
            tt = TTFont(out)
            print(
                f"[BUILT] {out.name:30s} | glyphs={len(tt.getGlyphOrder()):3d} | "
                f"cmap={len(tt.getBestCmap() or {}):3d} | size={out.stat().st_size:,} B | "
                f"tables={sorted(tt.keys())}"
            )


if __name__ == "__main__":
    main()
