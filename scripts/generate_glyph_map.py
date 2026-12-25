"""Generate complete, verified 244-glyph mapping (data/glyph_map.json) for SutonnyPro.

Sources (referenced in-place, never duplicated):
  - audit/sutonny_audit.json
  - D:\All Apps Project\Sadhin\crates\sadhin-core\layouts\classic_ansi.json
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
AUDIT_PATH = ROOT / CFG["paths"]["audit_dir"] / "sutonny_audit.json"
ANSI_PATH = Path(CFG["external_references"]["classic_ansi_json"])
OUT_PATH = ROOT / CFG["paths"]["data_dir"] / "glyph_map.json"

# Canonical readable OpenType glyph names for Bengali Unicode characters
BN_CHAR_NAMES: dict[str, str] = {
    "অ": "a", "আ": "aa", "ই": "i", "ঈ": "ii", "উ": "u", "ঊ": "uu",
    "ঋ": "r", "এ": "e", "ঐ": "ai", "ও": "o", "ঔ": "au",
    "ক": "ka", "খ": "kha", "গ": "ga", "ঘ": "gha", "ঙ": "nga",
    "চ": "ca", "ছ": "cha", "জ": "ja", "ঝ": "jha", "ঞ": "nya",
    "ট": "tta", "ঠ": "ttha", "ড": "dda", "ঢ": "ddha", "ণ": "nna",
    "ত": "ta", "থ": "tha", "দ": "da", "ধ": "dha", "ন": "na",
    "প": "pa", "ফ": "pha", "ব": "ba", "ভ": "bha", "ম": "ma",
    "য": "ya", "র": "ra", "ল": "la", "শ": "sha", "ষ": "ssa",
    "স": "sa", "হ": "ha",
    "ড়": "rra", "ড়": "rra",
    "ঢ়": "rha", "ঢ়": "rha",
    "য়": "yya", "য়": "yya",
    "ৎ": "khandata",
    "ং": "anusvara", "ঃ": "visarga", "ঁ": "candrabindu",
    "া": "aakar", "ি": "ikar", "ী": "iikar", "ু": "ukar", "ূ": "uukar",
    "ৃ": "rkar", "ে": "ekar", "ৈ": "aikar", "ো": "okar", "ৌ": "aukar",
    "ৗ": "aulength", "্": "virama", "়": "nukta",
    "।": "danda", "॥": "ddanda",
}

# Explicit per-GID overrides for non-g2u glyphs, punctuation, Bangla digits, variants,
# half-forms, phalas, duplicates, and ornaments verified from audit + raster inspection.
EXPLICIT_BY_GID: dict[int, dict[str, Any]] = {
    0: {"target_name": ".notdef", "category": "control", "unicode_cp": None, "unicode_seq": "", "feature": "none", "notes": "Required .notdef glyph"},
    1: {"target_name": ".null", "category": "control", "unicode_cp": "U+0000", "unicode_seq": "", "feature": "none", "notes": "NUL control glyph"},
    2: {"target_name": "CR", "category": "control", "unicode_cp": "U+000D", "unicode_seq": "", "feature": "none", "notes": "Carriage return"},
    3: {"target_name": "space", "category": "space", "unicode_cp": "U+0020", "unicode_seq": " ", "feature": "cmap", "notes": "Word space"},
    4: {"target_name": "numbersign", "category": "punctuation", "unicode_cp": "U+0023", "unicode_seq": "#", "feature": "cmap", "notes": "Hash sign"},
    5: {"target_name": "bn_taka", "category": "currency_bn", "unicode_cp": "U+09F3", "unicode_seq": "৳", "feature": "cmap", "notes": "Bengali Rupee/Taka sign (drawn at $ in SutonnyMJ)"},
    6: {"target_name": "percent", "category": "punctuation", "unicode_cp": "U+0025", "unicode_seq": "%", "feature": "cmap", "notes": "Percent sign"},
    7: {"target_name": "bn_virama", "category": "virama", "unicode_cp": "U+09CD", "unicode_seq": "্", "feature": "cmap", "notes": "Bengali Hasanta / Virama (zero-width mark)"},
    8: {"target_name": "bn_tha.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্থ", "feature": "blwf", "notes": "Subjoined -tha used in ন্থ, স্থ etc."},
    9: {"target_name": "parenleft", "category": "punctuation", "unicode_cp": "U+0028", "unicode_seq": "(", "feature": "cmap", "notes": "Left parenthesis"},
    10: {"target_name": "parenright", "category": "punctuation", "unicode_cp": "U+0029", "unicode_seq": ")", "feature": "cmap", "notes": "Right parenthesis"},
    11: {"target_name": "asterisk", "category": "punctuation", "unicode_cp": "U+002A", "unicode_seq": "*", "feature": "cmap", "notes": "Asterisk"},
    12: {"target_name": "plus", "category": "punctuation", "unicode_cp": "U+002B", "unicode_seq": "+", "feature": "cmap", "notes": "Plus sign"},
    13: {"target_name": "comma", "category": "punctuation", "unicode_cp": "U+002C", "unicode_seq": ",", "feature": "cmap", "notes": "Comma"},
    14: {"target_name": "hyphen", "category": "punctuation", "unicode_cp": "U+002D", "unicode_seq": "-", "feature": "cmap", "notes": "Hyphen-minus"},
    15: {"target_name": "period", "category": "punctuation", "unicode_cp": "U+002E", "unicode_seq": ".", "feature": "cmap", "notes": "Full stop / decimal point"},
    16: {"target_name": "slash", "category": "punctuation", "unicode_cp": "U+002F", "unicode_seq": "/", "feature": "cmap", "notes": "Solidus / slash"},
    17: {"target_name": "bn_zero", "category": "digit_bn", "unicode_cp": "U+09E6", "unicode_seq": "০", "feature": "cmap", "notes": "Bengali digit zero"},
    18: {"target_name": "bn_one", "category": "digit_bn", "unicode_cp": "U+09E7", "unicode_seq": "১", "feature": "cmap", "notes": "Bengali digit one"},
    19: {"target_name": "bn_two", "category": "digit_bn", "unicode_cp": "U+09E8", "unicode_seq": "২", "feature": "cmap", "notes": "Bengali digit two"},
    20: {"target_name": "bn_three", "category": "digit_bn", "unicode_cp": "U+09E9", "unicode_seq": "৩", "feature": "cmap", "notes": "Bengali digit three"},
    21: {"target_name": "bn_four", "category": "digit_bn", "unicode_cp": "U+09EA", "unicode_seq": "৪", "feature": "cmap", "notes": "Bengali digit four"},
    22: {"target_name": "bn_five", "category": "digit_bn", "unicode_cp": "U+09EB", "unicode_seq": "৫", "feature": "cmap", "notes": "Bengali digit five"},
    23: {"target_name": "bn_six", "category": "digit_bn", "unicode_cp": "U+09EC", "unicode_seq": "৬", "feature": "cmap", "notes": "Bengali digit six"},
    24: {"target_name": "bn_seven", "category": "digit_bn", "unicode_cp": "U+09ED", "unicode_seq": "৭", "feature": "cmap", "notes": "Bengali digit seven"},
    25: {"target_name": "bn_eight", "category": "digit_bn", "unicode_cp": "U+09EE", "unicode_seq": "৮", "feature": "cmap", "notes": "Bengali digit eight"},
    26: {"target_name": "bn_nine", "category": "digit_bn", "unicode_cp": "U+09EF", "unicode_seq": "৯", "feature": "cmap", "notes": "Bengali digit nine"},
    27: {"target_name": "colon", "category": "punctuation", "unicode_cp": "U+003A", "unicode_seq": ":", "feature": "cmap", "notes": "Colon"},
    28: {"target_name": "semicolon", "category": "punctuation", "unicode_cp": "U+003B", "unicode_seq": ";", "feature": "cmap", "notes": "Semicolon"},
    29: {"target_name": "less", "category": "punctuation", "unicode_cp": "U+003C", "unicode_seq": "<", "feature": "cmap", "notes": "Less-than sign"},
    30: {"target_name": "equal", "category": "punctuation", "unicode_cp": "U+003D", "unicode_seq": "=", "feature": "cmap", "notes": "Equals sign"},
    31: {"target_name": "greater", "category": "punctuation", "unicode_cp": "U+003E", "unicode_seq": ">", "feature": "cmap", "notes": "Greater-than sign"},
    32: {"target_name": "question", "category": "punctuation", "unicode_cp": "U+003F", "unicode_seq": "?", "feature": "cmap", "notes": "Question mark"},
    33: {"target_name": "at", "category": "punctuation", "unicode_cp": "U+0040", "unicode_seq": "@", "feature": "cmap", "notes": "Commercial at"},
    60: {"target_name": "bracketleft", "category": "punctuation", "unicode_cp": "U+005B", "unicode_seq": "[", "feature": "cmap", "notes": "Left square bracket"},
    61: {"target_name": "bn_ddanda", "category": "punctuation", "unicode_cp": "U+0965", "unicode_seq": "॥", "feature": "cmap", "notes": "Devanagari/Bengali Double Danda (drawn at backslash in SutonnyMJ)"},
    62: {"target_name": "bracketright", "category": "punctuation", "unicode_cp": "U+005D", "unicode_seq": "]", "feature": "cmap", "notes": "Right square bracket"},
    63: {"target_name": "bn_ba.blwf_high", "category": "phala", "unicode_cp": None, "unicode_seq": "্ব", "feature": "blwf", "notes": "High ba-phala (ন্ব, ম্ব, শ্ব, স্ব)"},
    65: {"target_name": "bn_ta_ukar.blws", "category": "vowel_ligature", "unicode_cp": None, "unicode_seq": "্তু", "feature": "blws", "notes": "Subjoined -tu ligature (ন্তু, স্তু)"},
    80: {"target_name": "bn_rra", "category": "nukta_consonant", "unicode_cp": "U+09DC", "unicode_seq": "ড়", "feature": "nukt", "notes": "LOCKED single-glyph ড় (body + dot fused; target of nukt: ড + ় -> bn_rra)"},
    81: {"target_name": "bn_rha", "category": "nukta_consonant", "unicode_cp": "U+09DD", "unicode_seq": "ঢ়", "feature": "nukt", "notes": "LOCKED single-glyph ঢ় (body + dot fused; target of nukt: ঢ + ় -> bn_rha)"},
    82: {"target_name": "bn_yya", "category": "nukta_consonant", "unicode_cp": "U+09DF", "unicode_seq": "য়", "feature": "nukt", "notes": "LOCKED single-glyph য় (body + dot fused; target of nukt: য + ় -> bn_yya)"},
    86: {"target_name": "bn_candrabindu", "category": "sign", "unicode_cp": "U+0981", "unicode_seq": "ঁ", "feature": "cmap", "notes": "Chandrabindu (zero-width top mark; GPOS anchored)"},
    87: {"target_name": "bn_aakar", "category": "matra", "unicode_cp": "U+09BE", "unicode_seq": "া", "feature": "cmap", "notes": "Post-base Aa-kar"},
    88: {"target_name": "bn_ikar", "category": "matra", "unicode_cp": "U+09BF", "unicode_seq": "ি", "feature": "pres", "notes": "Pre-base I-kar (base form; width variants synthesized)"},
    89: {"target_name": "bn_iikar", "category": "matra", "unicode_cp": "U+09C0", "unicode_seq": "ী", "feature": "psts", "notes": "Post-base II-kar"},
    90: {"target_name": "bn_ukar", "category": "matra", "unicode_cp": "U+09C1", "unicode_seq": "ু", "feature": "blws", "notes": "Default below-base U-kar (standard offset)"},
    91: {"target_name": "bn_ukar.left", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ু", "feature": "blws", "notes": "Left-shifted U-kar (used with ক, ক্ষ, ক্ত, ক্ক, etc. - 70 rules)"},
    92: {"target_name": "braceleft", "category": "punctuation", "unicode_cp": "U+007B", "unicode_seq": "{", "feature": "cmap", "notes": "Left curly brace"},
    93: {"target_name": "bn_danda", "category": "punctuation", "unicode_cp": "U+0964", "unicode_seq": "।", "feature": "cmap", "notes": "Bengali Danda (full stop)"},
    94: {"target_name": "braceright", "category": "punctuation", "unicode_cp": "U+007D", "unicode_seq": "}", "feature": "cmap", "notes": "Right curly brace"},
    95: {"target_name": "bn_uukar", "category": "matra", "unicode_cp": "U+09C2", "unicode_seq": "ূ", "feature": "blws", "notes": "Default below-base UU-kar"},
    96: {"target_name": "bn_ba.blwf_low", "category": "phala", "unicode_cp": None, "unicode_seq": "্ব", "feature": "blwf", "notes": "Low ba-phala (ক্ব, ট্ব, ত্ব, ত্ত্ব, চ্ছ্ব, জ্জ্ব, স্ত্ব, ন্ত্ব)"},
    97: {"target_name": "bn_bha.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ভ", "feature": "blwf", "notes": "Subjoined -bha (দ্ভ, ম্ভ)"},
    98: {"target_name": "bn_bha_ra.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ভ্র", "feature": "blwf", "notes": "Subjoined -bhra (দ্ভ্র, ম্ভ্র)"},
    99: {"target_name": "bn_ma.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ম", "feature": "pstf", "notes": "Standard ma-phala (গ্ম, ট্ম, ত্ম, ধ্ম, ন্ম, ল্ম, শ্ম)"},
    100: {"target_name": "bn_uukar.post", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ূ", "feature": "psts", "notes": "Post-base attached UU-kar for ra-phala/ra (রু/রূ, খ্রূ, গ্রূ, দ্রূ, ত্রূ, প্রূ, শ্রূ)"},
    101: {"target_name": "bn_ma.blwf_high", "category": "phala", "unicode_cp": None, "unicode_seq": "্ম", "feature": "pstf", "notes": "High ma-phala after half-forms (ম্ম, ষ্ম, স্ম)"},
    102: {"target_name": "bn_ma.half", "category": "half_form", "unicode_cp": None, "unicode_seq": "ম্", "feature": "half", "notes": "Upper half-form of ম (ম্ন, ম্ল, ম্প, ম্ব, ম্ম, ম্ভ)"},
    103: {"target_name": "quotesingle", "category": "punctuation", "unicode_cp": "U+0027", "unicode_seq": "'", "feature": "cmap", "notes": "ASCII apostrophe"},
    104: {"target_name": "bn_ornament_left", "category": "ornament", "unicode_cp": None, "unicode_seq": "", "feature": "none", "notes": "Decorative left divider ornament (Bijoy legacy)"},
    105: {"target_name": "bn_ra.blwf_farleft", "category": "phala", "unicode_cp": None, "unicode_seq": "্র", "feature": "vatu", "notes": "Far-left ra-phala (ক্ত্র, ঙ্ক্র, চ্ছ্র, ছ্র, ন্ধ্র, ফ্র, স্ক্র)"},
    106: {"target_name": "bn_ka.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ক", "feature": "blwf", "notes": "Subjoined -ka (ষ্ক, স্ক)"},
    107: {"target_name": "bn_na.half_left", "category": "half_form", "unicode_cp": None, "unicode_seq": "ন্", "feature": "half", "notes": "Left half-form of ন (ন্ট, ন্দ, ন্দ্ব, ন্দ্র)"},
    108: {"target_name": "bn_ukar.deep", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ু", "feature": "blws", "notes": "Deep below-base U-kar for ড়ু/ঢ়ু (clears nukta dot cleanly!)"},
    109: {"target_name": "bn_ekar.init", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ে", "feature": "calt", "notes": "Word-initial E-kar (no left matra tail)"},
    110: {"target_name": "bn_ekar", "category": "matra", "unicode_cp": "U+09C7", "unicode_seq": "ে", "feature": "pres", "notes": "Default E-kar (mid-word with matra join)"},
    112: {"target_name": "bn_ka_ssa.dup", "category": "duplicate", "unicode_cp": None, "unicode_seq": "ক্ষ", "feature": "none", "notes": "Duplicate outline of ক্ষ (primary is GID 214)"},
    113: {"target_name": "bn_nga.half", "category": "half_form", "unicode_cp": None, "unicode_seq": "ঙ্", "feature": "half", "notes": "Left half-form of ঙ (ঙ্খ, ঙ্ঘ, ঙ্ম, ঙ্ক্ষ)"},
    114: {"target_name": "bn_uukar.left", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ূ", "feature": "blws", "notes": "Left-shifted UU-kar (কূ, ক্কূ, ক্ষূ, ক্তূ - 69 rules)"},
    115: {"target_name": "bn_rkar", "category": "matra", "unicode_cp": "U+09C3", "unicode_seq": "ৃ", "feature": "blws", "notes": "Default below-base Ri-kar"},
    116: {"target_name": "bn_ca.half", "category": "half_form", "unicode_cp": None, "unicode_seq": "চ্", "feature": "half", "notes": "Left half-form of চ (চ্চ, চ্ছ, চ্ছ্ব, চ্ছ্র)"},
    118: {"target_name": "bn_rkar.left", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ৃ", "feature": "blws", "notes": "Left-shifted Ri-kar (কৃ, ক্কৃ, ক্ষৃ, ক্তৃ - 67 rules)"},
    119: {"target_name": "bn_aikar", "category": "matra", "unicode_cp": "U+09C8", "unicode_seq": "ৈ", "feature": "pres", "notes": "Default Oi-kar (mid-word)"},
    120: {"target_name": "bn_ta_ra.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ত্র", "feature": "blwf", "notes": "Subjoined -tra (ন্ত্র, স্ত্র)"},
    121: {"target_name": "bn_da", "category": "consonant", "unicode_cp": "U+09A6", "unicode_seq": "দ", "feature": "cmap", "notes": "Bengali consonant Da"},
    123: {"target_name": "bn_aikar.init", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ৈ", "feature": "calt", "notes": "Word-initial Oi-kar (no left matra tail)"},
    124: {"target_name": "bn_da.half_left", "category": "half_form", "unicode_cp": None, "unicode_seq": "দ্", "feature": "half", "notes": "Left half-form of দ (দ্গ, দ্ঘ)"},
    125: {"target_name": "bn_sa.half", "category": "half_form", "unicode_cp": None, "unicode_seq": "স্", "feature": "half", "notes": "Upper half-form of স (স্র, স্ক, স্ত, স্থ, স্প, স্ব, স্ম, স্ন, স্ল)"},
    126: {"target_name": "bn_ya.pstf", "category": "phala", "unicode_cp": None, "unicode_seq": "্য", "feature": "pstf", "notes": "Post-base Ya-phala"},
    127: {"target_name": "bn_ga_ukar", "category": "vowel_ligature", "unicode_cp": None, "unicode_seq": "গু", "feature": "blws", "notes": "Custom SutonnyMJ ligature গু"},
    128: {"target_name": "bn_rra.narrow", "category": "nukta_consonant", "unicode_cp": None, "unicode_seq": "ড়", "feature": "calt", "notes": "Narrower alternate ড় (aw=511 vs 618, dot fused)"},
    130: {"target_name": "bn_ra.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্র", "feature": "vatu", "notes": "Default ra-phala (খ্র, ঘ্র, দ্র, ধ্র, ন্দ্র, ব্র, স্র)"},
    132: {"target_name": "bn_ka_ra.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ক্র", "feature": "blwf", "notes": "Subjoined -kra (ষ্ক্র, স্ক্র)"},
    134: {"target_name": "bn_ukar.post", "category": "matra_variant", "unicode_cp": None, "unicode_seq": "ু", "feature": "psts", "notes": "Post-base attached U-kar for ra/ra-phala (রু, খ্রু, গ্রু, দ্রু, ত্রু, প্রু, শ্রু)"},
    135: {"target_name": "bn_la.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ল", "feature": "blwf", "notes": "Standard la-phala (গ্ল, প্ল, ব্ল, ভ্ল, ম্ল, ল্ল, স্ল)"},
    136: {"target_name": "bn_na.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ন", "feature": "blwf", "notes": "Standard na-phala (গ্ন, ঘ্ন, ণ্ন, ত্ন, ন্ন, প্ন, ম্ন, শ্ন, স্ন)"},
    139: {"target_name": "bn_la.blwf_left", "category": "phala", "unicode_cp": None, "unicode_seq": "্ল", "feature": "blwf", "notes": "Left-shifted la-phala (ক্ল, ফ্ল, স্ক্ল, হ্ল)"},
    141: {"target_name": "bn_da.half_top", "category": "half_form", "unicode_cp": None, "unicode_seq": "দ্", "feature": "half", "notes": "Upper half-form of দ (দ্ভ, দ্ভ্র)"},
    148: {"target_name": "bn_ba.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ব", "feature": "blwf", "notes": "Default ba-phala (গ্ব, জ্ব, ণ্ব, ল্ব)"},
    153: {"target_name": "bn_ssa.half", "category": "half_form", "unicode_cp": None, "unicode_seq": "ষ্", "feature": "half", "notes": "Upper half-form of ষ (ষ্ক, ষ্ক্র, ষ্প, ষ্প্র, ষ্ম)"},
    158: {"target_name": "bn_rphf", "category": "phala", "unicode_cp": None, "unicode_seq": "র্", "feature": "rphf", "notes": "Reph (above-base zero-width mark; GPOS anchored)"},
    167: {"target_name": "bn_ornament_right", "category": "ornament", "unicode_cp": None, "unicode_seq": "", "feature": "none", "notes": "Decorative right divider ornament (mirror of GID 104)"},
    170: {"target_name": "bn_ta.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্ত", "feature": "blwf", "notes": "Subjoined -ta (ন্ত, স্ত)"},
    174: {"target_name": "emdash", "category": "punctuation", "unicode_cp": "U+2014", "unicode_seq": "—", "feature": "cmap", "notes": "Em dash"},
    175: {"target_name": "quotedblright", "category": "punctuation", "unicode_cp": "U+201D", "unicode_seq": "”", "feature": "cmap", "notes": "Right double quotation mark"},
    176: {"target_name": "quoteleft", "category": "punctuation", "unicode_cp": "U+2018", "unicode_seq": "‘", "feature": "cmap", "notes": "Left single quotation mark"},
    177: {"target_name": "bn_ra.blwf_high", "category": "phala", "unicode_cp": None, "unicode_seq": "্র", "feature": "vatu", "notes": "High ra-phala (গ্র, প্র, শ্র, ষ্প্র)"},
    178: {"target_name": "quotedblleft", "category": "punctuation", "unicode_cp": "U+201C", "unicode_seq": "“", "feature": "cmap", "notes": "Left double quotation mark"},
    179: {"target_name": "quoteright", "category": "punctuation", "unicode_cp": "U+2019", "unicode_seq": "’", "feature": "cmap", "notes": "Right single quotation mark"},
    180: {"target_name": "bn_aulength", "category": "matra", "unicode_cp": "U+09D7", "unicode_seq": "ৗ", "feature": "psts", "notes": "Bengali AU length mark"},
    186: {"target_name": "bn_ba.blwf_post", "category": "phala", "unicode_cp": None, "unicode_seq": "্ব", "feature": "pstf", "notes": "Post-attached ba-phala (ধ্ব, ব্ব, হ্ব)"},
    197: {"target_name": "bn_na.blwf_left", "category": "phala", "unicode_cp": None, "unicode_seq": "্ন", "feature": "blwf", "notes": "Left-shifted na/nna-phala (ক্ন, ক্ষ্ন, হ্ণ)"},
    200: {"target_name": "bn_sha_ukar", "category": "vowel_ligature", "unicode_cp": None, "unicode_seq": "শু", "feature": "blws", "notes": "Custom SutonnyMJ ligature শু"},
    208: {"target_name": "bn_na.half_top", "category": "half_form", "unicode_cp": None, "unicode_seq": "ন্", "feature": "half", "notes": "Upper half-form of ন (ন্ত, ন্তু, ন্ত্র, ন্থ, ন্ব)"},
    209: {"target_name": "bn_pa.blwf", "category": "phala", "unicode_cp": None, "unicode_seq": "্প", "feature": "blwf", "notes": "Subjoined -pa (ম্প, ম্প্ল, ষ্প, ষ্প্র, স্প, স্প্ল)"},
    210: {"target_name": "bn_ha_ukar", "category": "vowel_ligature", "unicode_cp": None, "unicode_seq": "হু", "feature": "blws", "notes": "Custom SutonnyMJ ligature হু"},
    211: {"target_name": "bn_ha_rkar", "category": "vowel_ligature", "unicode_cp": None, "unicode_seq": "হৃ", "feature": "blws", "notes": "Custom SutonnyMJ ligature হৃ"},
    224: {"target_name": "nbspace", "category": "space", "unicode_cp": "U+00A0", "unicode_seq": "\u00a0", "feature": "cmap", "notes": "Non-breaking space"},
    225: {"target_name": "bn_unused_225", "category": "duplicate", "unicode_cp": None, "unicode_seq": "", "feature": "none", "notes": "Unmapped legacy .notdef.10 (partial ণ্ট without top tick)"},
    226: {"target_name": "quotedbl", "category": "punctuation", "unicode_cp": "U+0022", "unicode_seq": "\"", "feature": "cmap", "notes": "ASCII double quote"},
    227: {"target_name": "exclam", "category": "punctuation", "unicode_cp": "U+0021", "unicode_seq": "!", "feature": "cmap", "notes": "Exclamation mark"},
}


def make_conjunct_name(uni_seq: str) -> str:
    parts = [BN_CHAR_NAMES.get(c, f"u{ord(c):04X}") for c in uni_seq if c != "্"]
    return "bn_" + "_".join(parts)


def classify_single_bn(ch: str) -> tuple[str, str]:
    cp = ord(ch)
    if 0x0985 <= cp <= 0x0994:
        return "vowel", "cmap"
    if ch in ("ড়", "ড়", "ঢ়", "ঢ়", "য়", "য়"):
        return "nukta_consonant", "nukt"
    if (0x0995 <= cp <= 0x09B9) or ch == "ৎ":
        return "consonant", "cmap"
    if ch in ("ং", "ঃ", "ঁ"):
        return "sign", "cmap"
    if 0x09BE <= cp <= 0x09CC or ch == "ৗ":
        return "matra", "cmap"
    return "symbol", "cmap"


def main() -> None:
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    ansi = json.loads(ANSI_PATH.read_text(encoding="utf-8"))
    g2u: dict[str, str] = ansi["glyph_to_unicode"]
    rules: dict[str, str] = ansi["rules"]

    reg = audit["styles"]["Regular"]
    glyphs_out: list[dict[str, Any]] = []
    ansi_cp_to_target: dict[int, str] = {}
    used_names: set[str] = set()

    for g in reg["glyphs"]:
        gid: int = g["gid"]
        src_name: str = g["name"]
        cps: list[int] = g["cp_ints"]
        src_cp = f"U+{cps[0]:04X}" if cps else None
        aw: int = g["advance_width"]
        lsb: int = g["lsb"]
        bbox: list[int] = g["bbox"]
        contours: int = g["contours"]

        if gid in EXPLICIT_BY_GID:
            spec = EXPLICIT_BY_GID[gid]
            tname = spec["target_name"]
            cat = spec["category"]
            ucp = spec["unicode_cp"]
            useq = spec["unicode_seq"]
            feat = spec["feature"]
            notes = spec["notes"]
        elif contours == 0:
            tname = f"unused_empty_{gid}"
            cat = "unused_empty"
            ucp = None
            useq = ""
            feat = "none"
            notes = f"Empty legacy slot ({src_name})"
        else:
            # Resolve via Sadhin glyph_to_unicode
            ch = chr(cps[0]) if cps else ""
            uni = g2u.get(ch, "")
            if len(uni) == 1:
                cat, feat = classify_single_bn(uni)
                # Normalize precomposed nukta if any
                ucp = f"U+{ord(uni):04X}"
                tname = "bn_" + BN_CHAR_NAMES.get(uni, f"u{ord(uni):04X}")
                useq = uni
                notes = f"Single Bengali {cat} ({uni})"
            elif len(uni) > 1:
                cat = "conjunct"
                ucp = None
                useq = uni
                tname = make_conjunct_name(uni)
                # akhn for core conjuncts (ক্ষ, জ্ঞ, and all 2/3-consonant ligatures)
                feat = "akhn" if uni in ("ক্ষ", "জ্ঞ") else "cjct"
                notes = f"SutonnyMJ fused conjunct ({uni})"
            else:
                raise RuntimeError(f"Unclassified non-empty glyph GID={gid} name={src_name} cp={src_cp}")

        if tname in used_names:
            raise RuntimeError(f"Duplicate target_name '{tname}' at GID={gid}")
        used_names.add(tname)

        if cps:
            ansi_cp_to_target[cps[0]] = tname

        glyphs_out.append({
            "gid": gid,
            "src_name": src_name,
            "src_cp": src_cp,
            "target_name": tname,
            "category": cat,
            "unicode_cp": ucp,
            "unicode_seq": useq,
            "opentype_feature": feat,
            "metrics": {
                "advance_width": aw,
                "lsb": lsb,
                "bbox": bbox,
                "contours": contours,
                "is_zero_width_mark": aw == 0 and contours > 0,
            },
            "notes": notes,
        })

    # Translate Sadhin's 423 ANSI contextual rules into Unicode -> SutonnyPro glyph sequence rules
    def ansi_str_to_uni(s: str) -> str:
        return "".join(g2u.get(c, c) for c in s)

    translated_rules: list[dict[str, Any]] = []
    skipped_rules = 0
    for lhs, rhs in rules.items():
        uni_in = ansi_str_to_uni(lhs)
        # Skip non-Bengali or legacy Bijoy typing shortcuts like "&v" -> "Av" or ornaments
        if not uni_in or any(c in (";", " ", "‘", "।") for c in uni_in) or uni_in.startswith("্"):
            skipped_rules += 1
            continue
        target_seq = [ansi_cp_to_target.get(ord(c)) for c in rhs]
        if any(t is None for t in target_seq):
            skipped_rules += 1
            continue
        translated_rules.append({
            "unicode": uni_in,
            "codepoints": [f"U+{ord(c):04X}" for c in uni_in],
            "glyphs": target_seq,
        })

    # Sort rules longest-first (for greedy GSUB matching order)
    translated_rules.sort(key=lambda r: (-len(r["unicode"]), r["unicode"]))

    # Synthesized glyphs to be assembled purely from SutonnyMJ's own vector contours during build
    synthesized_glyphs = [
        {
            "target_name": "bn_aa",
            "unicode_cp": "U+0986",
            "unicode_seq": "আ",
            "recipe": "composite(bn_a + bn_aakar)",
            "notes": "SutonnyMJ lacks standalone আ; assembled directly from অ + া outlines.",
        },
        {
            "target_name": "bn_nukta",
            "unicode_cp": "U+09BC",
            "unicode_seq": "়",
            "recipe": "extract_dot_contour(bn_rra)",
            "notes": "Zero-width combining nukta dot extracted from SutonnyMJ ড়; used as fallback and nukt input (য+়->bn_yya, ড+়->bn_rra, ঢ+়->bn_rha).",
        },
        {
            "target_name": "bn_okar",
            "unicode_cp": "U+09CB",
            "unicode_seq": "ো",
            "recipe": "split_matra(bn_ekar, bn_aakar)",
            "notes": "Mapped in cmap; HarfBuzz/Uniscribe Indic shapers decompose U+09CB into U+09C7 + U+09BE automatically.",
        },
        {
            "target_name": "bn_aukar",
            "unicode_cp": "U+09CC",
            "unicode_seq": "ৌ",
            "recipe": "split_matra(bn_ekar, bn_aulength)",
            "notes": "Mapped in cmap; HarfBuzz/Uniscribe Indic shapers decompose U+09CC into U+09C7 + U+09D7 automatically.",
        },
        {
            "target_name": "uni200C",
            "unicode_cp": "U+200C",
            "unicode_seq": "\u200c",
            "recipe": "empty_zero_width",
            "notes": "ZWNJ (Zero Width Non-Joiner) for explicit hasanta rendering.",
        },
        {
            "target_name": "uni200D",
            "unicode_cp": "U+200D",
            "unicode_seq": "\u200d",
            "recipe": "empty_zero_width",
            "notes": "ZWJ (Zero Width Joiner) required for র‍্যাব (র + ্ + ZWJ + য).",
        },
        {
            "target_name": "bn_ra_ukar",
            "unicode_cp": None,
            "unicode_seq": "রু",
            "recipe": "composite(bn_ra + bn_ukar.post)",
            "notes": "Attached রু ligature matching SutonnyMJ (i + æ).",
        },
        {
            "target_name": "bn_ra_uukar",
            "unicode_cp": None,
            "unicode_seq": "রূ",
            "recipe": "composite(bn_ra + bn_uukar.post)",
            "notes": "Attached রূ ligature matching SutonnyMJ (i + ƒ).",
        },
    ]

    cat_counts = dict(sorted(Counter(g["category"] for g in glyphs_out).items()))

    payload = {
        "schema_version": "1.0",
        "font_family": CFG["target_family_name"],
        "source_font": CFG["source_fonts"]["Regular"],
        "units_per_em": reg["units_per_em"],
        "summary": {
            "total_source_glyphs": len(glyphs_out),
            "mapped_cmap_from_source": sum(1 for g in glyphs_out if g["unicode_cp"] is not None),
            "synthesized_glyphs": len(synthesized_glyphs),
            "translated_contextual_rules": len(translated_rules),
            "skipped_legacy_shortcuts": skipped_rules,
            "categories": cat_counts,
        },
        "nukta_lock_rules": [
            {"input": ["bn_ya", "bn_nukta"], "output": "bn_yya", "unicode": "য় (U+09DF)", "feature": "nukt"},
            {"input": ["bn_dda", "bn_nukta"], "output": "bn_rra", "unicode": "ড় (U+09DC)", "feature": "nukt"},
            {"input": ["bn_ddha", "bn_nukta"], "output": "bn_rha", "unicode": "ঢ় (U+09DD)", "feature": "nukt"},
        ],
        "glyphs": glyphs_out,
        "synthesized_glyphs": synthesized_glyphs,
        "contextual_rules": translated_rules,
    }

    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {OUT_PATH} successfully!")
    print(f"Total source glyphs mapped: {len(glyphs_out)} / 244 (0 unclassified)")
    print(f"Direct Unicode cmap entries (source): {payload['summary']['mapped_cmap_from_source']}")
    print(f"Synthesized utility/variant glyphs  : {len(synthesized_glyphs)}")
    print(f"Contextual Bijoy->OpenType rules    : {len(translated_rules)} (skipped {skipped_rules} typing shortcuts)")
    print("Category breakdown:")
    for k, v in cat_counts.items():
        print(f"  {k:18s}: {v}")


if __name__ == "__main__":
    main()
