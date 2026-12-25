"""Comprehensive side-by-side verifier: SutonnyMJ (authentic ANSI) vs SutonnyPro (Unicode).

Checks:
1. Every single Bengali consonant (35+) x (ু, ূ, ৃ, ি, ী, ে, ৈ, ো, ৌ, ঁ, র্)
2. Every conjunct & multi-consonant cluster from the 13-section Word test corpus
3. Exact glyph geometry & horizontal alignment of ু/ূ/ৃ relative to base stem/center
4. Comparison of GDEF/GSUB/GPOS mark handling with C:\Windows\Fonts\SutonnyOMJ.ttf
"""

from __future__ import annotations

import json
import pathlib
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
MJ_PATH = ROOT / "SutonnyMJ-Regular.ttf"
PRO_PATH = ROOT / "dist" / "SutonnyPro-Regular.ttf"
OMJ_PATH = pathlib.Path(r"C:\Windows\Fonts\SutonnyOMJ.ttf")
ANSI_PATH = pathlib.Path(r"D:\All Apps Project\Sadhin\crates\sadhin-core\layouts\classic_ansi.json")

mj_tt = TTFont(MJ_PATH)
pro_tt = TTFont(PRO_PATH)
pro_hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(PRO_PATH))))
mj_hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(MJ_PATH))))

gmap = json.loads((ROOT / "data" / "glyph_map.json").read_text(encoding="utf-8"))
ansi = json.loads(ANSI_PATH.read_text(encoding="utf-8"))


def shape(font: hb.Font, text: str, script: str | None = None):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    if script:
        b.script = script
    hb.shape(font, b)
    return [
        (font.glyph_to_string(i.codepoint), p.x_offset, p.y_offset, p.x_advance)
        for i, p in zip(b.glyph_infos, b.glyph_positions)
    ]


def bbox(tt: TTFont, gname: str) -> tuple[int, int, int, int]:
    g = tt["glyf"][gname]
    if g.numberOfContours == 0:
        return (0, 0, 0, 0)
    g.recalcBounds(tt["glyf"])
    return (g.xMin, g.yMin, g.xMax, g.yMax)


def check_matra_alignment():
    """Analyze exact placement of u-kar, uu-kar, ri-kar on EVERY single Bengali consonant."""
    cons = [
        "ক", "খ", "গ", "ঘ", "ঙ", "চ", "ছ", "জ", "ঝ", "ঞ",
        "ট", "ঠ", "ড", "ঢ", "ণ", "ত", "থ", "দ", "ধ", "ন",
        "প", "ফ", "ব", "ভ", "ম", "য", "র", "ল", "শ", "ষ",
        "স", "হ", "ড়", "ঢ়", "য়",
    ]
    print("=== 1. ALL 35 CONSONANTS x (ু, ূ, ৃ) PLACEMENT AUDIT ===")
    print(f"{'Syl':4s} | {'Pro Glyphs':34s} | {'Base X':13s} | {'Mark X':13s} | {'BaseCx':6s} | {'MarkCx':6s} | {'Delta':6s} | {'Note'}")
    print("-" * 110)

    issues = []
    for c in cons:
        for m in ("ু", "ূ", "ৃ"):
            syl = c + m
            res = shape(pro_hb, syl, "Beng")
            if len(res) == 1:
                # fused ligature like গু, শু, হু, হৃ
                continue
            g0, _, _, aw0 = res[0]
            g1, xo1, yo1, aw1 = res[1]
            bx0, by0, bx1, by1 = bbox(pro_tt, g0)
            mx0, my0, mx1, my1 = bbox(pro_tt, g1)
            # Mark draws at pen = aw0 + xo1
            abs_mx0 = aw0 + xo1 + mx0
            abs_mx1 = aw0 + xo1 + mx1
            abs_my0 = yo1 + my0
            abs_my1 = yo1 + my1
            b_cx = (bx0 + bx1) / 2.0
            m_cx = (abs_mx0 + abs_mx1) / 2.0
            delta = m_cx - b_cx
            note = ""
            # Check if mark extends far past right edge or left edge, or collides with nukta dot
            if abs_mx1 > bx1 + 80:
                note += f"TOO_RIGHT(+{abs_mx1 - bx1:.0f}) "
            if abs_mx0 < bx0 - 80:
                note += f"TOO_LEFT({abs_mx0 - bx0:.0f}) "
            if abs(delta) > 130 and g1 not in ("bn_ukar.post", "bn_uukar.post"):
                note += f"OFF_CENTER({delta:+.0f}) "
            if c in ("ড়", "ঢ়", "য়") and abs_my1 > by0 + 15:
                note += f"OVERLAPS_NUKTA_Y(mTop={abs_my1}>bBot={by0}) "
            if note:
                issues.append((syl, g0, g1, bx0, bx1, abs_mx0, abs_mx1, b_cx, m_cx, delta, note))
            print(f"{syl:4s} | {g0+'+'+g1:34s} | [{bx0:4d}..{bx1:4d}] | [{abs_mx0:4d}..{abs_mx1:4d}] | {b_cx:6.1f} | {m_cx:6.1f} | {delta:+6.1f} | {note}")

    print(f"\nTotal flagged single-consonant matra issues: {len(issues)}")


def check_conjuncts_and_corpus():
    """Check every conjunct & word from the user's 13-section Word test corpus."""
    corpus = """
য় ড় ঢ় য়ি য়ী য়ু য়ূ য়ে য়ৈ য়ো য়ৌ ড়ি ড়ী ড়ু ড়ূ ড়ে ড়ৈ ড়ো ড়ৌ ঢ়ি ঢ়ী ঢ়ু ঢ়ূ ঢ়ে ঢ়ো
আয়োজন বাড়ি বাড়ী গাঢ় কুঁড়েঘর ময়ূর আয়ু গুঁড়ো রুঢ় পড়াশোনা চড়ুই আষাঢ় আড়াল পায়েস প্রিয় ব্যয় দ্বয় শয়তান বড়ো খোঁড়া ঝড়ো গাড়িঘোড়া
ক্ক ক্ট ক্ত ক্ন ক্ব ক্ম ক্য ক্র ক্ল ক্ষ ক্স পক্ক অক্টোপাস রক্ত ভক্তি ক্নিন ক্বচিৎ রুক্মিণী বাক্য চক্র ক্লাস ক্ষমা শিক্ষা অ্যাক্সিডেন্ট বক্স
খ্র খ্য খ্রিস্টান খ্যাতি সখ্য গ্গ গ্দ গ্ধ গ্ন গ্ব গ্ম গ্য গ্র গ্ল রগ্গ বাগ্দান মুগ্ধ অগ্নি দিগ্বিজয় যুগ্ম ভাগ্য গ্রাম গ্লানি গ্লাস
ঘ্ন ঘ্য ঘ্র কৃতঘ্ন অঘ্য ঘ্রাণ শীঘ্র ঙ্ক ঙ্খ ঙ্গ ঙ্ঘ ঙ্ম ঙ্ক্ষ ঙ্ক্র অঙ্ক শঙ্খ অঙ্গ সঙ্ঘ বাঙ্ময় আকাঙ্ক্ষা কঙ্ক্রিট
চ্চ চ্ছ চ্ঞ চ্ছ্ব চ্ছ্র চ্য উচ্চ ইচ্ছা যাচ্ঞা উচ্ছ্বাস উচ্ছৃঙ্খল চ্যুত বাচ্য ছ্র ছ্য ছ্ব ছ্রাবণ ল্যুছ্য উচ্ছ্বসিত
জ্জ জ্ঝ জ্ঞ জ্ব জ্ম জ্য জ্র জ্জ্ব লজ্জা কুজ্ঝটিকা বিজ্ঞান অজ্ঞান জ্বর আজ্মীর রাজ্য বজ্র উজ্জ্বল
ঞ্চ ঞ্ছ ঞ্জ ঞ্ঝ পঞ্চ বাঞ্ছা গঞ্জ ঝঞ্ঝা সঞ্চয় লাঞ্ছনা ব্যঞ্জন
ট্ট ট্ব ট্ম ট্য ট্র অট্টালিকা খট্বা কুট্মল নাট্য ট্রেন ট্রাক ঠ্য ঠ্র পাঠ্য কাঠ্রা
ড্ড ড্য ড্র আড্ডা জাড্য ড্রাইভার ড্রাম ঢ্য ঢ্র আঢ্য ধনাঢ্য মেঢ্র
ণ্ট ণ্ঠ ণ্ড ণ্ণ ণ্ব ণ্ম ণ্য ঘণ্টা কণ্ঠ দণ্ড বিষণ্ণ কণ্ব মৃণ্ময় পুণ্য অরণ্য
ত্ত ত্থ ত্ন ত্ব ত্ম ত্য ত্র ত্ত্ব ত্ত্র উত্তর উত্থান যত্ন ত্বক আত্মা সত্য ত্যাগ ছাত্র পত্র তত্ত্ব মহত্ত্ব সত্র
থ্ব থ্য থ্র পৃথ্বী তথ্য পথ্য থ্রি দ্গ দ্ঘ দ্দ দ্ধ দ্ব দ্ভ দ্ম দ্য দ্র দ্ভ্র দ্দ্ব উদ্গার উদ্ঘাটন উদ্দেশ্য যুদ্ধ দ্বীপ অদ্ভুত পদ্মা বিদ্যা ভদ্র উদ্ভ্রান্ত তদ্দ্বারা
ধ্ন ধ্ব ধ্ম ধ্য ধ্র অর্ধ্ন ধ্বনি ইধ্ম মধ্য ধ্রুবক
ন্ট ন্ঠ ন্ড ন্ত ন্থ ন্দ ন্ধ ন্ন ন্ব ন্ম ন্য ন্স ন্তু ন্ত্ব ন্ত্র ন্দ্ব ন্দ্র ন্ধ্র
প্যান্ট লণ্ঠন কাণ্ড শান্ত গ্রন্থ সুন্দর অন্ধ অন্ন অন্বয় জন্ম অন্য আনসার কিন্তু সান্ত্বনা যন্ত্রণা দ্বন্দ্ব কেন্দ্র রন্ধ্র
প্ট প্ত প্ন প্প প্য প্র প্ল প্স ক্যাপ্টেন সপ্তম স্বপ্ন খাপ্পা প্রাপ্য প্রাণ প্ল্যান লিপ্সা
ফ্র ফ্ল ফ্য ফ্রান্স ফ্লাট সফ্য ব্জ ব্দ ব্ধ ব্ব ব্য ব্র ব্ল কব্জা শব্দ লব্ধ আব্বা ব্যথা ব্রাহ্মণ ব্লাড ব্লেড
ভ্য ভ্র ভ্ল সভ্য ভ্রমণ ভ্রু ভ্লাদিমির ম্ন ম্প ম্ফ ম্ব ম্ভ ম্ম ম্য ম্র ম্ল ম্প্ল ম্ভ্র
নিম্ন কম্পন লম্ফ অম্বর সম্ভব সম্মান মোহাম্মদ সৌম্য নম্র অম্ল কমপ্লেক্স সম্ভ্রম
য্য শয্যা ন্যায্য ল্ক ল্গ ল্ট ল্ড ল্প ল্ফ ল্ব ল্ম ল্য ল্ল ল্ফ্র শুল্ক ফাল্গুন উল্টা ফিল্ড গল্প গল্ফ বিল্ব গুল্ম মূল্য পল্লী গুল্ফ্র
শ্চ শ্ছ শ্ন শ্ব শ্ম শ্য শ্র শ্ল পশ্চিম শিরশ্ছেদ প্রশ্ন বিশ্ব শ্মশান শস্য শ্রম অশ্রু শ্লোক
ষ্ক ষ্ট ষ্ঠ ষ্ণ ষ্প ষ্ফ ষ্ম ষ্য ষ্ক্র ষ্প্র ষ্ট্য ষ্ঠ্য পরিষ্কার আবিষ্কার কষ্ট বৃষ্টি অনুষ্ঠান উষ্ণ পুষ্প নিষ্ফল গ্রীষ্ম শিষ্য নিষ্ক্রিয় দুষ্প্রাপ্য বৈশিষ্ট্য জ্যৈষ্ঠ্য
স্ক স্খ স্ট স্ত স্থ স্ন স্প স্ফ স্ব স্ম স্য স্র স্ল স্ক্র স্ক্ল স্তু স্ত্ব স্ত্র স্প্ল স্ফ্র
স্কুল স্খলন স্টেশন বাস্তব স্থান স্নান স্পর্শ স্ফূর্তি স্বাধীন স্মরণ শস্য স্রোত স্লোগান স্ক্রু স্ক্লেরা বস্তু অস্তিত্ব স্ত্রী স্প্লিন্ট স্ফ্রুট
হ্ণ হ্ন হ্ব হ্ম হ্য হ্র হ্ল অপরাহ্ণ চিহ্ন আহ্বান ব্রহ্মপুত্র সহ্য হ্রদ আহ্লাদ
ক্ষ্ম ক্ষ্ন ক্ষ্য ক্ষ্ব লক্ষ্মী সূক্ষ্ম তীক্ষ্ণ লক্ষ্য যক্ষ্মা
কু কূ কৃ খ্রু খ্রূ গু গূ গৃ গ্রু গ্রূ চু চূ চৃ ছু ছূ ছৃ জু জূ জৃ টু টূ টৃ ডু ডূ ডৃ ঢু ঢূ ঢৃ তু তূ তৃ ত্রু ত্রূ দ্রু দ্রূ ন্তু স্তু প্রু প্রূ ফু ফূ ফৃ ব্রু ব্রূ ভু ভূ ভৃ ভ্রু ভ্রূ রু রূ শু শূ শৃ শ্রু শ্রূ হু হূ হৃ ড়ু ঢ়ু
গুরু শুরু হৃদয় হুংকার রূপকথা কিন্তু বস্তু অশ্রু দ্রুত শত্রু ভ্রুকুটি তৃষ্ণা কৃষ্ণ পৃথিবী বৃদ্ধি সংস্কৃতি প্রুফ গ্রুপিং
কর্ম ধর্ম গর্ব মূর্তি আশীর্বাদ কীর্তি দুর্গা সূর্য পূর্ব চূর্ণ পূর্ণিমা দীর্ঘ দুর্লভ নির্মাণ পর্যাপ্ত বর্ণনা অর্থনীতি কার্তিক গার্হস্থ্য উত্তীর্ণ সর্বত্র দুর্বল আশ্চর্য নির্ভীক সৌন্দর্য
র‍্যাব র‍্যাম র‍্যাংগস র‍্যালি অ্যাক্সিডেন্ট অ্যাডভোকেট ব্যাংক ভ্যান ব্যাকরণ ত্যাজ্য স্বাধীনতা স্বাস্থ্য
চাঁদ ছোঁয়া হাঁস বাঁশি পঁচিশ আঁখি উঁচু খোঁজ দোঁহা কাঁটা পাঁচ ভুঁড়ি গোঁফ ছাঁচ কুঁড়েঘর গুঁড়ো আঁকাবাঁকা
""".split()

    print("\n=== 2. 13-SECTION CORPUS UNLIGATED / ANOMALY AUDIT ===")
    unlig = []
    for w in corpus:
        res = shape(pro_hb, w, "Beng")
        gnames = [r[0] for r in res]
        if any(g.endswith(".h") or g == "bn_virama" or g == ".notdef" or "nukta" in g for g in gnames):
            unlig.append((w, gnames))
    print(f"Total words tested: {len(corpus)} | Unligated/notdef/nukta: {len(unlig)}")
    for w, gs in unlig:
        print(f"  {w:16s} -> {gs}")


def check_omj_matra_structure():
    """Inspect how SutonnyOMJ handles ু, ূ, ৃ (glyphs + GPOS + GDEF)."""
    if not OMJ_PATH.exists():
        return
    omj = TTFont(OMJ_PATH)
    omj_hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(OMJ_PATH))))
    print("\n=== 3. REFERENCE SutonnyOMJ vs SutonnyPro (ু/ূ/ৃ) ===")
    for syl in ["কু", "খু", "গু", "ঘু", "চু", "জু", "টু", "তু", "দু", "নু", "পু", "ফু", "বু", "ভু", "মু", "যু", "রু", "লু", "শু", "সু", "হু", "ড়ু", "ড়ূ", "ঢ়ু", "ঢ়ূ", "য়ু", "য়ূ", "খ্রু", "গ্রু", "দ্রু", "প্রু", "ব্রু", "ভ্রু", "শ্রু", "স্তু", "ন্তু", "ষ্কু", "স্ক্রু", "ভ্রূ", "রূ"]:
        r_omj = shape(omj_hb, syl, "Beng")
        r_pro = shape(pro_hb, syl, "Beng")
        print(f"  {syl:5s} | OMJ={r_omj}  ||  PRO={r_pro}")


if __name__ == "__main__":
    check_matra_alignment()
    check_conjuncts_and_corpus()
    check_omj_matra_structure()
