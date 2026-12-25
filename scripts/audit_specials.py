"""Check all existing punctuation metrics in SutonnyPro vs scaled Times New Roman reference."""

from __future__ import annotations

import pathlib
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
pro = TTFont(ROOT / "dist" / "SutonnyPro-Regular.ttf")
tnr = TTFont(r"C:\Windows\Fonts\times.ttf")

pro_cm = pro.getBestCmap() or {}
tnr_cm = tnr.getBestCmap() or {}

existing = list('!"#%()*+,-./:;<=>?@[]{}') + ["'", "\u2014", "\u2018", "\u2019", "\u201C", "\u201D"]
print("Existing punctuation in SutonnyPro vs Times New Roman (scaled x0.54):")
print("CH | PRO aw  lsb  rsb  yMin  yMax | TNR*0.54 aw  yMin  yMax")
print("-" * 64)
for ch in existing:
    cp = ord(ch)
    pg = pro_cm[cp]
    g = pro["glyf"][pg]; g.recalcBounds(pro["glyf"])
    aw, lsb = pro["hmtx"].metrics[pg]
    rsb = aw - g.xMax

    tg = tnr_cm.get(cp)
    tinfo = ""
    if tg:
        gt = tnr["glyf"][tg]; gt.recalcBounds(tnr["glyf"])
        taw = round(tnr["hmtx"].metrics[tg][0] * 0.54)
        ty0 = round(gt.yMin * 0.54)
        ty1 = round(gt.yMax * 0.54)
        tinfo = f"{taw:4d} {ty0:5d} {ty1:5d}"
    print(f"{ch:2s} | {aw:6d} {lsb:4d} {rsb:4d} {g.yMin:5d} {g.yMax:5d} | {tinfo}")
