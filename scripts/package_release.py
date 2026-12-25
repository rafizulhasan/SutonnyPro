"""Package all compiled fonts in dist/ into clean GitHub Release ZIP archives.

Produces inside --out-dir:
  1. SutonnyPro-<tag>-All-With-Installer.zip : dist/*.ttf + 1-click Windows installer + README.md
  2. SutonnyPro-<tag>-FontsOnly.zip         : all dist/*.ttf flat at ZIP root (for manual/mobile/macOS install)
  3. RELEASE_NOTES.md                       : formatted release notes listing every included font
"""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def default_tag() -> str:
    return f"v{CFG['version']}"


def build_release_packages(tag: str, out_dir: Path) -> list[Path]:
    dist_dir = ROOT / CFG["paths"]["dist_dir"]
    ttf_files = sorted(dist_dir.glob("*.ttf"))
    if not ttf_files:
        raise SystemExit(f"No .ttf files found in {dist_dir}")

    out_dir.mkdir(parents=True, exist_ok=True)

    full_zip = out_dir / f"SutonnyPro-{tag}-All-With-Installer.zip"
    fonts_zip = out_dir / f"SutonnyPro-{tag}-FontsOnly.zip"
    notes_file = out_dir / "RELEASE_NOTES.md"

    # 1. Full package with dist/ structure + 1-click installer + README
    with zipfile.ZipFile(full_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for ttf in ttf_files:
            zf.write(ttf, arcname=f"dist/{ttf.name}")
        for extra in ("install_sutonnypro.bat", "install_sutonnypro.ps1", "README.md"):
            p = ROOT / extra
            if p.exists():
                zf.write(p, arcname=extra)

    # 2. Fonts-only flat ZIP (all .ttf files directly at root)
    with zipfile.ZipFile(fonts_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for ttf in ttf_files:
            zf.write(ttf, arcname=ttf.name)

    # 3. Release notes
    font_rows = "\n".join(
        f"| `{ttf.name}` | {ttf.stat().st_size / 1024:.1f} KB |" for ttf in ttf_files
    )
    notes = f"""## SutonnyPro {tag} — Unicode OpenType Bengali Font Release

এই রিলিজে `dist/` ফোল্ডারের সব কম্পাইল্ড ফন্ট (`{len(ttf_files)}`টি `.ttf` ফাইল) ও ১-ক্লিক Windows ইনস্টলার জিপ আকারে যুক্ত করা হয়েছে।

### ডাউনলোড গাইড (কোন জিপ ডাউনলোড করবেন?)
- **`{full_zip.name}`** *(Windows-এর জন্য সবচেয়ে সহজ)* — আনজিপ করে MS Word বন্ধ রেখে `install_sutonnypro.bat` ডাবল-ক্লিক করলেই সব ফন্ট ক্লিনভাবে ইনস্টল হয়ে যাবে।
- **`{fonts_zip.name}`** *(ম্যানুয়াল / macOS / Linux / মোবাইল)* — ভেতরে সরাসরি সব `.ttf` ফন্ট ফাইল রয়েছে।

### অন্তর্ভুক্ত ফন্ট ফাইল ({len(ttf_files)}টি)

| ফন্ট ফাইল | সাইজ |
| :--- | ---: |
{font_rows}

### মূল বৈশিষ্ট্য
- **SutonnyPro** (স্ট্যান্ডার্ড ইউনিকোড) এবং **SutonnyPro BAN** (ডান পাশের নামপ্যাড/T9 `0–9` → বাংলা `০–৯`) — দুটি ভ্যারিয়েন্টই ৪টি পূর্ণাঙ্গ স্টাইলে (`Regular`, `Bold`, `Italic`, `Bold Italic`)।
- **বিন্দু-লকড নুকতা (`য়`, `ড়`, `ঢ়`):** MS Word ও ব্রাউজারে বিন্দু আর সরবে না।
- **ডট-সেন্টার্ড ডিপ কার-চিহ্ন (`ড়ু`, `ড়ূ`, `ঢ়ু`, `ঢ়ূ`, `ড়ৃ`, `ঢ়ৃ`)**, নিখুঁত য-ফলা/চন্দ্রবিন্দু অ্যালাইনমেন্ট, ৪০৩+ যুক্তবর্ণ ও ৫৭টি স্পেশাল ক্যারেক্টার (`@`, `৳`, `।`, `॥` ইত্যাদি)।
"""
    notes_file.write_text(notes, encoding="utf-8")

    print(f"Packaged {len(ttf_files)} fonts for {tag}:")
    print(f"  - {full_zip.name} ({full_zip.stat().st_size:,} bytes)")
    print(f"  - {fonts_zip.name} ({fonts_zip.stat().st_size:,} bytes)")
    print(f"  - {notes_file.name}")
    return [full_zip, fonts_zip, notes_file]


def main() -> None:
    parser = argparse.ArgumentParser(description="Package dist/*.ttf into GitHub Release ZIPs.")
    parser.add_argument("--tag", default=default_tag(), help="Release tag (default: v<config.version>)")
    parser.add_argument("--out-dir", default="release_artifacts", help="Output directory for generated ZIPs")
    args = parser.parse_args()
    build_release_packages(args.tag, ROOT / args.out_dir)


if __name__ == "__main__":
    main()
