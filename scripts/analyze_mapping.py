"""Cross-reference SutonnyMJ-Regular's 244 glyphs against:
1. Sadhin's classic_ansi.json (glyph_to_unicode + rules)
2. Reference SutonnyOMJ.ttf geometry & OpenType GSUB/cmap (read-only)

Outputs a concise diagnostic report to stdout so we can craft a 100% verified data/glyph_map.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ANSI_PATH = Path(CFG["external_references"]["classic_ansi_json"])
OMJ_PATH = Path(r"C:\Windows\Fonts\SutonnyOMJ.ttf")
SRC_PATH = ROOT / CFG["source_fonts"]["Regular"]


def glyph_shape_signature(font: TTFont, gname: str) -> tuple[Any, ...]:
    """Translation- and uniform-scale-invariant geometric signature for matching outlines."""
    glyf = font["glyf"]
    g = glyf[gname]
    if g.numberOfContours == 0:
        return ("EMPTY",)
    coords, end_pts, flags = g.getCoordinates(glyf)
    if not coords:
        return ("EMPTY",)
    xs = [p[0] for p in coords]
    ys = [p[1] for p in coords]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    w = max(xmax - xmin, 1)
    h = max(ymax - ymin, 1)
    # Normalize points to 0..100 grid so UPM differences (1178 vs 2048) still match
    norm_pts = tuple(
        (round((x - xmin) * 100 / w), round((y - ymin) * 100 / h), int(f & 1))
        for (x, y), f in zip(coords, flags)
    )
    aspect = round(w * 10 / h)
    hval = hashlib.md5(repr((tuple(end_pts), norm_pts)).encode()).hexdigest()[:12]
    return (len(end_pts), len(coords), aspect, hval)


def load_omj_signatures(omj_path: Path) -> tuple[dict[tuple[Any, ...], list[str]], dict[str, list[int]]]:
    if not omj_path.exists():
        return {}, {}
    f = TTFont(omj_path)
    cmap = f.getBestCmap() or {}
    rev_cmap: dict[str, list[int]] = {}
    for cp, gn in cmap.items():
        rev_cmap.setdefault(gn, []).append(cp)

    sig_map: dict[tuple[Any, ...], list[str]] = {}
    for gn in f.getGlyphOrder():
        sig = glyph_shape_signature(f, gn)
        if sig != ("EMPTY",):
            sig_map.setdefault(sig, []).append(gn)
    return sig_map, rev_cmap


def main() -> None:
    ansi = json.loads(ANSI_PATH.read_text(encoding="utf-8"))
    g2u: dict[str, str] = ansi.get("glyph_to_unicode", {})
    rules: dict[str, str] = ansi.get("rules", {})

    # Reverse rules: output ANSI string -> list of input ANSI sequences
    rev_rules: dict[str, list[str]] = {}
    for lhs, rhs in rules.items():
        rev_rules.setdefault(rhs, []).append(lhs)

    omj_sigs, omj_rev_cmap = load_omj_signatures(OMJ_PATH)
    src = TTFont(SRC_PATH)
    cmap = src.getBestCmap() or {}
    rev_cmap: dict[str, list[int]] = {}
    for cp, gn in cmap.items():
        rev_cmap.setdefault(gn, []).append(cp)
    hmtx = src["hmtx"].metrics
    glyf = src["glyf"]

    matched_g2u = 0
    matched_omj = 0
    unidentified = []

    print(f"Total glyphs in {SRC_PATH.name}: {len(src.getGlyphOrder())}")
    print("GID | Name               | CP       | AW   | Cont | ANSI -> Sadhin Unicode       | OMJ Geom Match")
    print("-" * 105)
    for gid, gn in enumerate(src.getGlyphOrder()):
        cps = sorted(rev_cmap.get(gn, []))
        cp_str = ",".join(f"{c:04X}" for c in cps)
        aw, lsb = hmtx[gn]
        g = glyf[gn]
        ncont = g.numberOfContours

        sadhin_hits = []
        for c in cps:
            ch = chr(c)
            if ch in g2u:
                sadhin_hits.append(g2u[ch])
            elif ch in rev_rules:
                sadhin_hits.append("RULE:" + "|".join(rev_rules[ch][:2]))
        sadhin_str = " / ".join(dict.fromkeys(sadhin_hits))
        if sadhin_hits:
            matched_g2u += 1

        sig = glyph_shape_signature(src, gn)
        omj_hits = omj_sigs.get(sig, [])
        if omj_hits:
            matched_omj += 1
        omj_str = ",".join(omj_hits[:3])

        if not sadhin_hits and not omj_hits and ncont != 0:
            unidentified.append((gid, gn, cp_str, aw, ncont))

        print(f"{gid:3d} | {gn:18s} | {cp_str:8s} | {aw:4d} | {ncont:4d} | {sadhin_str:28s} | {omj_str}")

    print("-" * 105)
    print(f"Matched via Sadhin classic_ansi: {matched_g2u}")
    print(f"Matched via OMJ exact geometry : {matched_omj}")
    print(f"Still unidentified non-empty   : {len(unidentified)}")
    for item in unidentified:
        print("  UNID:", item)


if __name__ == "__main__":
    main()
