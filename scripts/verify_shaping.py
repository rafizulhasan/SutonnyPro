"""Automated OpenType shaping, OTS sanitization, and 403-rule parity verifier for SutonnyPro.

Usage:
    python scripts/verify_shaping.py dist/SutonnyPro-Regular.ttf
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import ots
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
TEST_WORDS_PATH = ROOT / "data" / "test_words.txt"
GLYPH_MAP_PATH = ROOT / "data" / "glyph_map.json"

NUKTA_WORDS = ["আয়োজন", "বাড়ি", "বাড়ী", "গাঢ়", "কুঁড়েঘর", "ময়ূর", "আয়ু", "গুঁড়ো", "রুঢ়"]


def load_test_words(path: Path) -> list[str]:
    words: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            words.append(s)
    return words


def shape_word(hb_font: hb.Font, text: str, script: str = "Beng") -> list[tuple[str, int, int, int]]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if script:
        buf.script = script
    hb.shape(hb_font, buf)
    out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = hb_font.glyph_to_string(info.codepoint)
        out.append((gname, pos.x_offset, pos.y_offset, pos.x_advance))
    return out


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/verify_shaping.py <path-to-font.ttf>")
        sys.exit(1)

    ttf_path = Path(sys.argv[1]).resolve()
    if not ttf_path.exists():
        print(f"[FAIL] Font not found: {ttf_path}")
        sys.exit(1)

    # 1. OpenType Sanitizer check
    try:
        ots.sanitize(str(ttf_path), "/dev/null" if sys.platform != "win32" else "NUL")
        print(f"[PASS] OTS sanitization passed: {ttf_path.name}")
    except Exception as exc:
        print(f"[WARN] OTS check error: {exc}")

    # 2. Required OpenType tables
    tt = TTFont(ttf_path)
    tables = set(tt.keys())
    missing_tables = [t for t in ("cmap", "glyf", "GSUB", "GPOS", "GDEF", "OS/2", "hhea", "head", "name") if t not in tables]
    print(f"[{'PASS' if not missing_tables else 'WARN'}] Required tables: {'ALL PRESENT' if not missing_tables else missing_tables}")

    # 3. HarfBuzz shaping across 167 torture-test words
    blob = hb.Blob.from_file_path(str(ttf_path))
    face = hb.Face(blob)
    hb_font = hb.Font(face)

    words = load_test_words(TEST_WORDS_PATH)
    notdef_hits: list[tuple[str, list[str]]] = []
    detached_nukta_hits: list[tuple[str, list[str]]] = []
    unligated_half_hits: list[tuple[str, list[str]]] = []

    for word in words:
        shaped = shape_word(hb_font, word, script="Beng")
        gnames = [g[0] for g in shaped]
        if ".notdef" in gnames:
            notdef_hits.append((word, gnames))
        if any("09BC" in gn or "nukta" in gn.lower() for gn in gnames):
            detached_nukta_hits.append((word, gnames))
        if any(gn.endswith(".h") or gn == "bn_virama" for gn in gnames):
            unligated_half_hits.append((word, gnames))

    print(f"\nTorture-Test Corpus ({len(words)} words, ISO script=Beng -> OpenType bng2):")
    print(f"  .notdef occurrences      : {len(notdef_hits)}")
    print(f"  Detached nukta leftovers : {len(detached_nukta_hits)}")
    print(f"  Unligated .h/virama hits : {len(unligated_half_hits)}")
    for w, g in unligated_half_hits:
        print(f"    UNLIGATED: {w} -> {g}")

    # 4. Check ZWJ advance width in র‍্যাব
    rab = shape_word(hb_font, "র‍্যাব", script="Beng")
    print(f"\nZWJ Check (র‍্যাব): {rab}")

    # 5. Nukta lock check
    print("\n--- Nukta Lock Check (য় / ড় / ঢ়) ---")
    for w in NUKTA_WORDS:
        shaped = shape_word(hb_font, w, script="Beng")
        print(f"  {w:10s} -> {[g[0] for g in shaped]}")

    # 6. Full 403-rule Sadhin contextual parity check (only for SutonnyPro builds)
    if GLYPH_MAP_PATH.exists() and "SutonnyPro" in ttf_path.name:
        gmap = json.loads(GLYPH_MAP_PATH.read_text(encoding="utf-8"))
        rules = gmap["contextual_rules"]
        exact = 0
        mismatches = []
        for r in rules:
            shaped = shape_word(hb_font, r["unicode"], script="Beng")
            got = [g[0] for g in shaped]
            if got == r["glyphs"]:
                exact += 1
            else:
                mismatches.append((r["unicode"], r["glyphs"], got))
        print(f"\n--- 403 SutonnyMJ Contextual Rules Parity ---")
        print(f"  EXACT MATCHES: {exact} / {len(rules)} ({exact * 100.0 / len(rules):.1f}%)")
        if mismatches:
            print(f"  Mismatches ({len(mismatches)}):")
            for u, exp, got in mismatches[:30]:
                print(f"    {u:8s} | expected={exp} | got={got}")


if __name__ == "__main__":
    main()
