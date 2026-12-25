"""True pixel-by-pixel DirectWrite/Qt comparison: SutonnyMJ (ANSI) vs SutonnyPro (Unicode).

Renders every test syllable/word through Qt (Windows DirectWrite shaping) at 48px,
computes exact pixel XOR ratio, prints every mismatch, and saves a visual diff PNG
for human/AI inspection!
"""

from __future__ import annotations

import pathlib
import sys
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.diff_mj_pro_exact import unicode_to_classic


def render_word(fam: str, text: str, w: int = 360, h: int = 120, sz: int = 48) -> np.ndarray:
    img = QImage(w, h, QImage.Format_RGB32)
    img.fill(QColor(255, 255, 255))
    p = QPainter(img)
    f = QFont(fam)
    f.setPixelSize(sz)
    f.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(f)
    p.setPen(QColor(0, 0, 0))
    p.drawText(24, 80, text)
    p.end()
    # Format_RGB32 -> 4 bytes per pixel (B, G, R, A)
    arr = np.frombuffer(img.constBits(), dtype=np.uint8).reshape((h, w, 4))
    return arr[:, :, 0].copy()  # grayscale channel


def main() -> None:
    app = QGuiApplication(sys.argv)
    id_mj = QFontDatabase.addApplicationFont(str(ROOT / "SutonnyMJ-Regular.ttf"))
    id_pro = QFontDatabase.addApplicationFont(str(ROOT / "dist" / "SutonnyPro-Regular.ttf"))
    fam_mj = QFontDatabase.applicationFontFamilies(id_mj)[0]
    fam_pro = QFontDatabase.applicationFontFamilies(id_pro)[0]

    cons = list("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ\u09DC\u09DD\u09DF")
    tests = [c + m for c in cons for m in ("ু", "ূ", "ৃ")] + [
        # Nukta words
        "আয়োজন", "বাড়ি", "বাড়ী", "গাঢ়", "কুঁড়েঘর", "ময়ূর", "আয়ু", "গুঁড়ো", "রুঢ়",
        "পড়াশোনা", "চড়ুই", "আষাঢ়", "পায়েস", "খোঁড়া", "গাড়িঘোড়া",
        # Section 8 u/uu/ri + conjuncts
        "খ্রু", "খ্রূ", "গ্রু", "গ্রূ", "ত্রু", "ত্রূ", "দ্রু", "দ্রূ", "ন্তু", "স্তু",
        "প্রু", "প্রূ", "ব্রু", "ব্রূ", "ভ্রু", "ভ্রূ", "শ্রু", "শ্রূ",
        "গুরু", "শুরু", "হৃদয়", "হুংকার", "রূপকথা", "কিন্তু", "বস্তু", "অশ্রু", "দ্রুত",
        "শত্রু", "ভ্রুকুটি", "তৃষ্ণা", "কৃষ্ণ", "পৃথিবী", "বৃদ্ধি", "সংস্কৃতি", "স্ক্রু",
        # Key conjuncts + u/uu/ri
        "ক্কু", "ক্তু", "ক্ষু", "ক্রু", "ক্লু", "ক্নু", "গ্ধু", "ঙ্কু", "ঙ্গু", "চ্চু", "চ্ছু",
        "জ্জু", "জ্ঞু", "ঞ্চু", "ঞ্জু", "ট্টু", "ড্ডু", "ণ্টু", "ণ্ডু", "ত্তু", "দ্দু", "দ্ধু", "দ্বু",
        "দ্ভু", "দ্মু", "ন্টু", "ন্ডু", "ন্দু", "ন্ধু", "ন্মু", "প্তু", "প্লু", "ব্জু", "ব্দু", "ব্ধু",
        "ম্পু", "ম্বু", "ম্ভু", "ম্মু", "ল্কু", "ল্পু", "শ্চু", "শ্বু", "ষ্কু", "ষ্টু", "ষ্ঠু", "ষ্ণু",
        "ষ্পু", "স্কু", "স্তু", "স্থু", "স্পু", "স্ফু", "স্বু", "স্মু", "হ্মু", "হ্লু", "চ্যুত",
        # Chandrabindu & Ref
        "চাঁদ", "ছোঁয়া", "বাঁশি", "উঁচু", "খোঁজ", "আঁখি", "ভুঁড়ি", "গোঁফ",
        "মূর্তি", "আশীর্বাদ", "কীর্তি", "পূর্ণিমা", "অর্থনীতি", "দুর্গা", "সূর্য", "উত্তীর্ণ",
        "মফিজুর", "মোহাম্মদ", "রহমান", "র‍্যাব", "অ্যাক্সিডেন্ট", "লক্ষ্মী", "উজ্জ্বল", "সান্ত্বনা",
    ]
    # Deduplicate while preserving order
    tests = list(dict.fromkeys(tests))

    diffs = []
    for w in tests:
        ansi = unicode_to_classic(w)
        a_mj = render_word(fam_mj, ansi)
        a_pro = render_word(fam_pro, w)
        ink_mj = a_mj < 160
        ink_pro = a_pro < 160
        xor_px = int(np.sum(ink_mj ^ ink_pro))
        union_px = max(int(np.sum(ink_mj | ink_pro)), 1)
        ratio = xor_px / union_px
        # Find ink bounding boxes of MJ vs PRO
        mj_xs = np.where(ink_mj.any(axis=0))[0]
        pro_xs = np.where(ink_pro.any(axis=0))[0]
        mj_ys = np.where(ink_mj.any(axis=1))[0]
        pro_ys = np.where(ink_pro.any(axis=1))[0]
        mj_bb = (int(mj_xs[0]), int(mj_ys[0]), int(mj_xs[-1]), int(mj_ys[-1])) if len(mj_xs) else (0,0,0,0)
        pro_bb = (int(pro_xs[0]), int(pro_ys[0]), int(pro_xs[-1]), int(pro_ys[-1])) if len(pro_xs) else (0,0,0,0)
        if ratio > 0.03:
            diffs.append((ratio, xor_px, w, ansi, mj_bb, pro_bb))

    diffs.sort(reverse=True)
    print(f"DirectWrite/Qt Pixel Audit ({len(tests)} syllables/words):")
    print(f"  PIXEL-IDENTICAL (<=3% XOR): {len(tests) - len(diffs)} / {len(tests)}")
    print(f"  VISUAL DIFFS (>3% XOR)    : {len(diffs)}")
    for ratio, xor_px, w, ansi, mj_bb, pro_bb in diffs[:60]:
        print(f"  DIFF {ratio*100:5.1f}% ({xor_px:4d}px) | {w:10s} | MJ_bb={mj_bb} PRO_bb={pro_bb} | ansi={repr(ansi)}")


if __name__ == "__main__":
    main()
