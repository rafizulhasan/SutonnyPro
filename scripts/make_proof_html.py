"""Generate an interactive side-by-side HTML visual proof sheet for SutonnyPro.

Compares SutonnyPro-Regular.ttf live in the browser against system Bengali fallback,
highlights Nukta lock words (য়/ড়/ঢ়), Ref, Kar widths, Conjuncts, and includes a
live typing playground.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
WORDS_PATH = ROOT / CFG["paths"]["data_dir"] / "test_words.txt"
OUT_HTML = ROOT / CFG["paths"]["audit_dir"] / "sutonnypro_proof.html"


def parse_sections(path: Path) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    cur_title = "General"
    cur_words: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if cur_words:
                sections.append((cur_title, cur_words))
                cur_words = []
            title = line.lstrip("#").strip()
            if not title.startswith("Lines starting") and not title.startswith("Bengali Unicode"):
                cur_title = title
        else:
            cur_words.append(line)
    if cur_words:
        sections.append((cur_title, cur_words))
    return sections


def main() -> None:
    sections = parse_sections(WORDS_PATH)
    blocks = []
    for title, words in sections:
        chips = "".join(
            f'<div class="word-card">'
            f'<div class="spro">{html.escape(w)}</div>'
            f'<div class="ref">{html.escape(w)}</div>'
            f"</div>"
            for w in words
        )
        blocks.append(f"<section><h2>{html.escape(title)} ({len(words)})</h2><div class='grid'>{chips}</div></section>")

    sample_para = (
        "মোহাম্মদ মফিজুর রহমান। "
        "আয়োজন, বাড়ি, বাড়ী, গাঢ়, কুঁড়েঘর, ময়ূর, আয়ু, গুঁড়ো, রুঢ়, ড়ু, ড়ূ, ঢ়ু, ঢ়ূ—একটি বিন্দুও সরবে না। "
        "স্বাধীনতা, বাংলাদেশ, বিশ্ববিদ্যালয়, আশীর্বাদ, মূর্তি, কীর্তি, পূর্ণিমা, অর্থনীতি, দুর্গা, "
        "র‍্যাব, অ্যাক্সিডেন্ট, লক্ষ্মী, উজ্জ্বল, সান্ত্বনা, ব্রহ্মপুত্র, কিন্তু, বস্তু, অশ্রু, দ্রুত, "
        "হৃদয়, গুরু, শুরু, চাঁদ, ছোঁয়া, বাঁশি, উঁচু, আঁখি, বিদ্যুৎ, মৃত্যু। "
        "মোট মূল্য: ৳ ৫০০.০০ ($50 | €20) • ইমেইল: @টেস্ট & #১ — ১০০% ± ৫° (০১২৩৪৫৬৭৮৯)…"
    )

    page = f"""<!doctype html>
<html lang="bn">
<head>
<meta charset="utf-8"/>
<title>SutonnyPro Visual Proof Sheet</title>
<style>
  @font-face {{
    font-family: 'SutonnyPro';
    src: url('../dist/SutonnyPro-Regular.ttf') format('truetype');
    font-weight: 400;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'SutonnyPro';
    src: url('../dist/SutonnyPro-Bold.ttf') format('truetype');
    font-weight: 700;
    font-style: normal;
  }}
  @font-face {{
    font-family: 'SutonnyPro';
    src: url('../dist/SutonnyPro-Italic.ttf') format('truetype');
    font-weight: 400;
    font-style: italic;
  }}
  @font-face {{
    font-family: 'SutonnyPro';
    src: url('../dist/SutonnyPro-BoldItalic.ttf') format('truetype');
    font-weight: 700;
    font-style: italic;
  }}
  body {{ font-family: system-ui, sans-serif; margin: 24px; background: #f5f6f8; color: #111; }}
  .hero {{ background: #fff; padding: 20px 24px; border-radius: 12px; border: 1px solid #ddd; margin-bottom: 24px; }}
  .controls {{ display: flex; gap: 16px; align-items: center; flex-wrap: wrap; margin: 12px 0; }}
  textarea {{ width: 100%; min-height: 110px; font-family: 'SutonnyPro', serif; font-size: 30px; line-height: 1.55; padding: 12px; border: 1px solid #bbb; border-radius: 8px; box-sizing: border-box; }}
  .para-compare {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 14px; }}
  .box {{ background: #fafafa; border: 1px solid #e0e0e0; border-radius: 8px; padding: 14px; }}
  .box-title {{ font-size: 12px; font-weight: 700; color: #555; margin-bottom: 8px; text-transform: uppercase; }}
  .spro-text {{ font-family: 'SutonnyPro', serif; font-size: var(--sz, 28px); line-height: 1.6; }}
  .sys-text {{ font-family: 'Nirmala UI', 'Shonar Bangla', 'Vrinda', sans-serif; font-size: var(--sz, 24px); line-height: 1.6; color: #333; }}
  section {{ margin-bottom: 26px; }}
  h2 {{ font-size: 16px; margin: 0 0 10px 0; color: #1e3a8a; border-bottom: 2px solid #dbeafe; padding-bottom: 4px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }}
  .word-card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 8px; text-align: center; }}
  .spro {{ font-family: 'SutonnyPro', serif; font-size: var(--sz, 32px); line-height: 1.45; color: #000; }}
  .ref {{ font-family: 'Nirmala UI', 'Shonar Bangla', sans-serif; font-size: 13px; color: #64748b; margin-top: 4px; border-top: 1px dashed #e2e8f0; padding-top: 4px; }}
</style>
</head>
<body>
<div class="hero">
  <h1 style="margin:0 0 8px 0">SutonnyPro Regular — Visual Proof &amp; Live Playground</h1>
  <div class="controls">
    <label>Font Size: <input type="range" min="18" max="64" value="32" oninput="document.documentElement.style.setProperty('--sz', this.value + 'px'); document.getElementById('szv').textContent=this.value+'px'; document.getElementById('live').style.fontSize=this.value+'px'"> <span id="szv">32px</span></label>
  </div>
  <textarea id="live">{html.escape(sample_para)}</textarea>
  <div class="para-compare">
    <div class="box">
      <div class="box-title">SutonnyPro-Regular.ttf (Our Build)</div>
      <div class="spro-text">{html.escape(sample_para)}</div>
    </div>
    <div class="box">
      <div class="box-title">Windows Reference (Nirmala UI / Shonar)</div>
      <div class="sys-text">{html.escape(sample_para)}</div>
    </div>
  </div>
</div>
{''.join(blocks)}
</body>
</html>
"""
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"Wrote visual proof sheet -> {OUT_HTML}")


if __name__ == "__main__":
    main()
