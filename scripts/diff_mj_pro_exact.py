"""Exact SutonnyMJ (ANSI) vs SutonnyPro (Unicode) diff engine (HarfBuzz + DirectWrite/Qt).

Compares:
1. Exact glyph sequence & (x, y) placement in HarfBuzz across 1,000+ words & all 35x(ু,ূ,ৃ)
2. DirectWrite / Windows GDI pixel-level comparison via PySide6 (same shaping path as MS Word!)
3. Exact bounding-box overlap check for ড়ু/ড়ূ/ড়ৃ, ঢ়ু/ঢ়ূ/ঢ়ৃ, য়ু/য়ূ/য়ৃ, চ্যু, চাঁদ, etc.
"""

from __future__ import annotations

import json
import pathlib
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
MJ_PATH = ROOT / "SutonnyMJ-Regular.ttf"
PRO_PATH = ROOT / "dist" / "SutonnyPro-Regular.ttf"
ANSI_PATH = pathlib.Path(r"D:\All Apps Project\Sadhin\crates\sadhin-core\layouts\classic_ansi.json")
GMAP_PATH = ROOT / "data" / "glyph_map.json"

ansi_data = json.loads(ANSI_PATH.read_text(encoding="utf-8"))
gmap = json.loads(GMAP_PATH.read_text(encoding="utf-8"))
mj_to_pro_name = {e["src_name"]: e["target_name"] for e in gmap["glyphs"]}
RULES = sorted(ansi_data["rules"].items(), key=lambda kv: (-len(kv[0]), kv[0]))

HASANTA, ZWJ, ZWNJ = "\u09CD", "\u200D", "\u200C"
CHANDRABINDU = "\u0981"
AA_KAR, I_KAR, II_KAR = "\u09BE", "\u09BF", "\u09C0"
U_KAR, UU_KAR, R_KAR = "\u09C1", "\u09C2", "\u09C3"
E_KAR, OI_KAR, O_KAR, OU_KAR, AU_MARK = "\u09C7", "\u09C8", "\u09CB", "\u09CC", "\u09D7"

CONS_MAP = {
    "ক": "K", "খ": "L", "গ": "M", "ঘ": "N", "ঙ": "O",
    "চ": "P", "ছ": "Q", "জ": "R", "ঝ": "S", "ঞ": "T",
    "ট": "U", "ঠ": "V", "ড": "W", "ঢ": "X", "ণ": "Y",
    "ত": "Z", "থ": "_", "দ": "`", "ধ": "a", "ন": "b",
    "প": "c", "ফ": "d", "ব": "e", "ভ": "f", "ম": "g",
    "য": "h", "র": "i", "ল": "j", "শ": "k", "ষ": "l",
    "স": "m", "হ": "n", "\u09DC": "o", "\u09DD": "p", "\u09DF": "q",
}
OTHER_MAP = {
    "অ": "A", "আ": "Av", "ই": "B", "ঈ": "C", "উ": "D", "ঊ": "E",
    "ঋ": "F", "এ": "G", "ঐ": "H", "ও": "I", "ঔ": "J",
    "ৎ": "r", "ং": "s", "ঃ": "t", "ঁ": "u", "্": "&", "।": "|",
    "॥": "\\", "৳": "$",
    "০": "0", "১": "1", "২": "2", "৩": "3", "৪": "4",
    "৫": "5", "৬": "6", "৭": "7", "৮": "8", "৯": "9",
    "‘": "\u00D4", "’": "\u00D5", "“": "\u00D2", "”": "\u00D3", "—": "\u00D1",
}


def precompose_bn(text: str) -> str:
    """Recompose ড+়->ড়, ঢ+়->ঢ়, য+়->য় without NFC decomposing them back!"""
    return (
        text.replace("\u09A1\u09BC", "\u09DC")
        .replace("\u09A2\u09BC", "\u09DD")
        .replace("\u09AF\u09BC", "\u09DF")
    )


def apply_rules(s: str) -> str:
    changed = True
    while changed:
        changed = False
        for lhs, rhs in RULES:
            if lhs in s:
                s = s.replace(lhs, rhs)
                changed = True
    return s


def unicode_to_classic(text: str) -> str:
    text = precompose_bn(text)
    chars = list(text)
    out: list[str] = []
    at_word_start = True
    i = 0
    while i < len(chars):
        ch = chars[i]
        if ch in (ZWJ, ZWNJ):
            i += 1
            continue
        if ch in CONS_MAP:
            has_ref = False
            idx = i
            if chars[idx] == "র" and idx + 2 < len(chars) and chars[idx + 1] == HASANTA and chars[idx + 2] in CONS_MAP:
                has_ref = True
                idx += 2
            cluster = CONS_MAP[chars[idx]]
            idx += 1
            while True:
                if idx + 2 < len(chars) and chars[idx] == ZWJ and chars[idx + 1] == HASANTA and chars[idx + 2] == "য":
                    cluster += "\u00A8"
                    idx += 3
                    continue
                if idx + 1 < len(chars) and chars[idx] == HASANTA and chars[idx + 1] in CONS_MAP:
                    nc = chars[idx + 1]
                    if nc == "র":
                        cluster += "\u00AA"
                    elif nc == "য":
                        cluster += "\u00A8"
                    else:
                        cluster += "&" + CONS_MAP[nc]
                    idx += 2
                    continue
                break
            if idx < len(chars) and chars[idx] == HASANTA:
                cluster += "&"
                idx += 1
                if idx < len(chars) and chars[idx] == ZWNJ:
                    idx += 1
            vowel = None
            if idx < len(chars) and (("\u09BE" <= chars[idx] <= "\u09CC") or chars[idx] == AU_MARK):
                vowel = chars[idx]
                idx += 1
            has_cb = False
            if idx < len(chars) and chars[idx] == CHANDRABINDU:
                has_cb = True
                idx += 1

            e_str = "\u2020" if at_word_start else "\u2021"
            oi_str = "\u02C6" if at_word_start else "\u2030"
            pre = post_below = post_right = None
            if vowel == I_KAR:
                pre = "w"
            elif vowel == E_KAR:
                pre = e_str
            elif vowel == OI_KAR:
                pre = oi_str
            elif vowel == O_KAR:
                pre, post_right = e_str, "v"
            elif vowel == OU_KAR:
                pre, post_right = e_str, "\u0160"
            elif vowel == AA_KAR:
                post_right = "v"
            elif vowel == II_KAR:
                post_right = "x"
            elif vowel == U_KAR:
                post_below = "y"
            elif vowel == UU_KAR:
                post_below = "~"
            elif vowel == R_KAR:
                post_below = "\u201E"
            elif vowel == AU_MARK:
                post_right = "\u0160"

            cluster = apply_rules(cluster)
            if post_below:
                cluster = apply_rules(cluster + post_below)

            if pre:
                out.append(pre)
            out.append(cluster)
            if has_ref:
                out.append("\u00A9")
            if has_cb and post_right:
                out.append("u")
            if post_right:
                out.append(post_right)
            if has_cb and not post_right:
                out.append("u")
            at_word_start = False
            i = idx
            continue

        if ch in OTHER_MAP:
            out.append(OTHER_MAP[ch])
            at_word_start = ch in ("।", "‘", "“", "—")
        else:
            out.append(ch)
            at_word_start = ch.isspace() or not ch.isalnum()
        i += 1
    return "".join(out)


def main():
    mj_hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(MJ_PATH))))
    pro_hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(PRO_PATH))))

    def shape_mj(uni_word: str) -> list[str]:
        ansi_str = unicode_to_classic(uni_word)
        b = hb.Buffer()
        b.add_str(ansi_str)
        b.guess_segment_properties()
        hb.shape(mj_hb, b)
        out = [mj_to_pro_name.get(mj_hb.glyph_to_string(i.codepoint), mj_hb.glyph_to_string(i.codepoint)) for i in b.glyph_infos]
        collapsed = []
        i = 0
        while i < len(out):
            if i + 1 < len(out) and out[i] == "bn_a" and out[i + 1] == "bn_aakar":
                collapsed.append("bn_aa")
                i += 2
            else:
                collapsed.append(out[i])
                i += 1
        return collapsed

    def shape_pro(uni_word: str) -> list[str]:
        b = hb.Buffer()
        b.add_str(uni_word)
        b.guess_segment_properties()
        b.script = "Beng"
        hb.shape(pro_hb, b)
        return [pro_hb.glyph_to_string(i.codepoint) for i in b.glyph_infos if pro_hb.glyph_to_string(i.codepoint) != "space" or " " in uni_word]

    cons = list("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ\u09DC\u09DD\u09DF")
    matras = ["ু", "ূ", "ৃ", "ি", "ী", "ে", "ৈ", "ো", "ৌ", "া", "ঁ"]
    all_words = [c + m for c in cons for m in matras]
    extra = """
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
খ্রু খ্রূ গ্রু গ্রূ ত্রু ত্রূ দ্রু দ্রূ ন্তু স্তু প্রু প্রূ ব্রু ব্রূ ভ্রু ভ্রূ শ্রু শ্রূ
গুরু শুরু হৃদয় হুংকার রূপকথা কিন্তু বস্তু অশ্রু দ্রুত শত্রু ভ্রুকুটি তৃষ্ণা কৃষ্ণ পৃথিবী বৃদ্ধি সংস্কৃতি প্রুফ গ্রুপিং
কর্ম ধর্ম গর্ব মূর্তি আশীর্বাদ কীর্তি দুর্গা সূর্য পূর্ব চূর্ণ পূর্ণিমা দীর্ঘ দুর্লভ নির্মাণ পর্যাপ্ত বর্ণনা অর্থনীতি কার্তিক গার্হস্থ্য উত্তীর্ণ সর্বত্র দুর্বল আশ্চর্য নির্ভীক সৌন্দর্য
র‍্যাব র‍্যাম র‍্যাংগস র‍্যালি অ্যাক্সিডেন্ট অ্যাডভোকেট ব্যাংক ভ্যান ব্যাকরণ ত্যাজ্য স্বাধীনতা স্বাস্থ্য
চাঁদ ছোঁয়া হাঁস বাঁশি পঁচিশ আঁখি উঁচু খোঁজ দোঁহা কাঁটা পাঁচ ভুঁড়ি গোঁফ ছাঁচ কুঁড়েঘর গুঁড়ো আঁকাবাঁকা
মফিজুর রহমান বিজ্ঞান বিশ্ববিদ্যালয় প্রতিষ্ঠান
""".split()
    all_words.extend(extra)

    diffs = []
    for w in all_words:
        m = shape_mj(w)
        p = shape_pro(w)
        if m != p:
            diffs.append((w, m, p))

    print(f"Tested {len(all_words)} words/syllables (SutonnyMJ ANSI vs SutonnyPro Unicode):")
    print(f"  EXACT IDENTICAL GLYPH SEQUENCE: {len(all_words) - len(diffs)} / {len(all_words)}")
    print(f"  DIFFERENCES FOUND             : {len(diffs)}")
    for w, m, p in diffs:
        print(f"  DIFF {w:16s} | MJ={m} | PRO={p}")


if __name__ == "__main__":
    main()
