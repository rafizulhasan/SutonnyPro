"""Prepare DirectWrite test lines, invoke WPF DirectWrite renderer, and compute per-row & per-word pixel diff."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.diff_mj_pro_exact import unicode_to_classic

LINES = [
    "য়ু য়ূ য়ৃ   ড়ু ড়ূ ড়ৃ   ঢ়ু ঢ়ূ ঢ়ৃ   আয়োজন বাড়ি বাড়ী গাঢ় কুঁড়েঘর ময়ূর আয়ু গুঁড়ো রুঢ়",
    "কু কূ কৃ   খু খূ খৃ   গু গূ গৃ   ঘু ঘূ ঘৃ   চু চূ চৃ   ছু ছূ ছৃ   জু জূ জৃ   ঝু ঝূ ঝৃ",
    "টু টূ টৃ   ঠু ঠূ ঠৃ   ডু ডূ ডৃ   ঢু ঢূ ঢৃ   ণু ণূ ণৃ   তু তূ তৃ   থু থূ থৃ   দু দূ দৃ",
    "ধু ধূ ধৃ   নু নূ নৃ   পু পূ পৃ   ফু ফূ ফৃ   বু বূ বৃ   ভু ভূ ভৃ   মু মূ মৃ   যু যূ যৃ",
    "রু রূ রৃ   লু লূ লৃ   শু শূ শৃ   ষু ষূ ষৃ   সু সূ সৃ   হু হূ হৃ   চ্যুত ন্তু স্তু",
    "খ্রু খ্রূ গ্রু গ্রূ ত্রু ত্রূ দ্রু দ্রূ প্রু প্রূ ব্রু ব্রূ ভ্রু ভ্রূ শ্রু শ্রূ স্ক্রু ম্ভু হ্লু",
    "চাঁদ ছোঁয়া হাঁস বাঁশি খোঁজ দোঁহা কাঁটা পাঁচ গোঁফ ছাঁচ আঁখি উঁচু ভুঁড়ি",
    "ক্কু ক্তু ক্ষু ক্রু ক্লু ক্নু গ্ধু ঙ্কু ঙ্গু চ্চু চ্ছু জ্জু জ্ঞু ঞ্চু ঞ্জু ট্টু ড্ডু ণ্টু ণ্ডু ত্তু",
    "দ্দু দ্ধু দ্বু দ্ভু দ্মু ন্টু ন্ডু ন্দু ন্ধু ন্মু প্তু প্লু ব্জু ব্দু ব্ধু ম্পু ম্বু ম্মু ল্কু ল্পু",
    "শ্চু শ্বু ষ্কু ষ্টু ষ্ঠু ষ্ণু ষ্পু স্কু স্থু স্পু স্ফু স্বু স্মু হ্মু মফিজুর মূর্তি আশীর্বাদ পূর্ণিমা",
]


def main() -> None:
    audit = ROOT / "audit"
    (audit / "_dw_uni.txt").write_text("\n".join(LINES), encoding="utf-8")
    (audit / "_dw_ansi.txt").write_text("\n".join(unicode_to_classic(l) for l in LINES), encoding="utf-8")

    r = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "scripts" / "dw_compare.ps1")],
        capture_output=True,
        text=True,
    )
    print(r.stdout.strip())
    if r.returncode != 0:
        print("ERR:", r.stderr)
        sys.exit(r.returncode)

    im_mj = np.array(Image.open(audit / "dw_mj.png").convert("L"))
    im_pro = np.array(Image.open(audit / "dw_pro.png").convert("L"))

    row_h = 82
    print("\n=== WINDOWS DIRECTWRITE PIXEL COMPARISON (SutonnyMJ vs SutonnyPro) ===")
    for idx, line in enumerate(LINES):
        y0 = 15 + idx * row_h
        y1 = min(y0 + row_h, im_mj.shape[0])
        a = im_mj[y0:y1, :] < 180
        b = im_pro[y0:y1, :] < 180
        # Measure horizontal bounds & XOR
        mj_xs = np.where(a.any(axis=0))[0]
        pro_xs = np.where(b.any(axis=0))[0]
        xor = int(np.sum(a ^ b))
        uni = max(int(np.sum(a | b)), 1)
        print(
            f"Row {idx+1:2d}: XOR={xor*100.0/uni:5.1f}% | "
            f"MJ_x=[{int(mj_xs[0]) if len(mj_xs) else 0:4d}..{int(mj_xs[-1]) if len(mj_xs) else 0:4d}] "
            f"PRO_x=[{int(pro_xs[0]) if len(pro_xs) else 0:4d}..{int(pro_xs[-1]) if len(pro_xs) else 0:4d}] | "
            f"{line[:48]}"
        )


if __name__ == "__main__":
    main()
