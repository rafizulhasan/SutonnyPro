"""Audit every potential visual divergence between SutonnyPro and authentic SutonnyMJ."""

from __future__ import annotations

import uharfbuzz as hb
from fontTools.ttLib import TTFont

mj = TTFont("SutonnyMJ-Regular.ttf")
pro_blob = hb.Blob.from_file_path("dist/SutonnyPro-Regular.ttf")
pro_hb = hb.Font(hb.Face(pro_blob))


def shape_pro(text: str) -> list[tuple[str, int, int, int]]:
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    b.script = "Beng"
    hb.shape(pro_hb, b)
    return [(pro_hb.glyph_to_string(i.codepoint), p.x_offset, p.y_offset, p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]


tests = [
    # Pre-base i-kar + wide/narrow consonants & conjuncts
    "মফিজুর", "ফিজ", "বিজ্ঞান", "চিঠি", "কি", "ক্ষি", "ক্তি", "স্ত্রি", "শ্বি", "বিশ্ববিদ্যালয়",
    # Reph + vowel marks / phalas
    "কর্মী", "ধর্মীয়", "দীর্ঘ", "পর্যাপ্ত", "কার্য", "আশ্চর্য", "নির্ভর", "দুর্গা", "সূর্য",
    "পূর্ণিমা", "অর্থনীতি", "মূর্তি", "আশীর্বাদ", "কীর্তি", "সর্বত্র", "দুর্বল", "উত্তীর্ণ",
    # Chandrabindu + vowel marks
    "চাঁদ", "ছোঁয়া", "বাঁশি", "কুঁড়েঘর", "গুঁড়ো", "আঁখি", "উঁচু", "খোঁজ", "পঁচিশ", "ভুঁড়ি", "গোঁফ", "ছাঁচ",
    # O-kar / Au-kar (init vs mid-word)
    "মোহাম্মদ", "কোথায়", "ভোর", "গৌরব", "কৌশল", "দৌড়", "সৌন্দর্য", "আয়োজন", "ছোটো", "বড়ো",
    # Special conjuncts + u/uu/ri
    "জু", "জূ", "জৃ", "কু", "ফু", "চু", "তু", "গু", "শু", "হু", "হৃ", "রু", "রূ", "ড়ু", "ঢ়ু",
    "প্রু", "দ্রু", "শ্রু", "ভ্রু", "কিন্তু", "বস্তু", "যন্ত্রণা", "সান্ত্বনা", "উজ্জ্বল", "লক্ষ্মী",
    # Nukta + everything
    "আয়োজন", "বাড়ি", "বাড়ী", "গাঢ়", "ময়ূর", "আয়ু", "রুঢ়", "পড়াশোনা", "চড়ুই", "আষাঢ়", "পায়েস",
]

print("=== SHAPING AUDIT ===")
for w in tests:
    res = shape_pro(w)
    gnames = [r[0] for r in res]
    shifts = [(r[0], r[1], r[2]) for r in res if r[1] != 0 or r[2] != 0]
    warns = []
    if any("ikar." in g for g in gnames):
        warns.append("STRETCHED_IKAR")
    if any(g.endswith(".h") or g == "bn_virama" for g in gnames):
        warns.append("UNLIGATED")
    if any("nukta" in g for g in gnames):
        warns.append("DETACHED_NUKTA")
    if shifts:
        warns.append(f"GPOS_SHIFT={shifts}")
    if warns:
        print(f"  {w:16s} -> {gnames}  || {' | '.join(warns)}")
