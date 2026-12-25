"""Verify all 57 ASCII & typographic special characters across all 4 SutonnyPro styles."""

from __future__ import annotations

import pathlib
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALL_SPECIALS = '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~–—‘’“”…•×÷±°©®™§¶€£¥«»৳।॥'


def main() -> None:
    for st in ["Regular", "Bold", "Italic", "BoldItalic"]:
        p = ROOT / "dist" / f"SutonnyPro-{st}.ttf"
        tt = TTFont(p)
        cm = tt.getBestCmap() or {}
        missing = [ch for ch in ALL_SPECIALS if ord(ch) not in cm]

        hbf = hb.Font(hb.Face(hb.Blob.from_file_path(str(p))))
        b = hb.Buffer()
        b.add_str("@টেস্ট " + ALL_SPECIALS)
        b.guess_segment_properties()
        hb.shape(hbf, b)
        gnames = [hbf.glyph_to_string(i.codepoint) for i in b.glyph_infos]
        nd = gnames.count(".notdef")
        print(f"{st:10s} | specials={len(ALL_SPECIALS)} | missing={missing} | notdef={nd} | @টেস্ট -> {gnames[:5]}")

    # Visual check of new '@' glyph in Regular
    tt = TTFont(ROOT / "dist" / "SutonnyPro-Regular.ttf")
    glyf = tt["glyf"]
    g = glyf["at"]
    g.recalcBounds(glyf)
    coords, end_pts, _ = g.getCoordinates(glyf)
    W, H = 30, 15
    s = min((W - 2) / max(g.xMax - g.xMin, 1), (H - 2) / max(g.yMax - g.yMin, 1))
    img = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(img)
    st_i = 0
    for ep in end_pts:
        pts = [
            (int((coords[i][0] - g.xMin) * s) + 1, int((g.yMax - coords[i][1]) * s) + 1)
            for i in range(st_i, ep + 1)
        ]
        if len(pts) >= 2:
            dr.polygon(pts, outline=255)
        st_i = ep + 1
    aw = tt["hmtx"].metrics["at"][0]
    print(f"\nNew SutonnyPro '@' (at) aw={aw} bb=({g.xMin},{g.yMin},{g.xMax},{g.yMax}):")
    for y in range(H):
        ln = "".join("#" if img.getpixel((x, y)) > 0 else " " for x in range(W))
        if ln.strip():
            print(ln)


if __name__ == "__main__":
    main()
