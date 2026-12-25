# SutonnyPro (সুতন্নী প্রো) — Modern Unicode OpenType Bengali Font

**SutonnyPro** (`v1.220`) হলো ক্লাসিক বাংলা টাইপোগ্রাফির ধাঁচে তৈরি আধুনিক **Unicode OpenType (`.ttf`)** বাংলা ফন্ট ফ্যামিলি, যা **Microsoft Word (DirectWrite)** এবং আধুনিক ব্রাউজার (**HarfBuzz**)-এ নিখুঁতভাবে বাংলা রেন্ডার করার জন্য ডিজাইন করা হয়েছে।

## মূল বৈশিষ্ট্য (Key Features)

- **বিন্দু-লকড নুকতা (`য়`, `ড়`, `ঢ়`):** OpenType `nukt` (`bng2` ও `beng` উভয় স্ক্রিপ্ট) লুকআপের মাধ্যমে MS Word-এ আর কখনোই `আয়োজন`, `বাড়ি`, `গাঢ়`, `কুঁড়েঘর`, `ময়ূর`-এর বিন্দু সরে যাবে না।
- **৪টি পূর্ণাঙ্গ স্টাইল:** `Regular`, `Bold`, `Italic`, এবং `Bold Italic`—সবগুলোই আসল ভেক্টর আউটলাইন।
- **ডট-সেন্টার্ড ডিপ কার-চিহ্ন:** `ড়ু`, `ড়ূ`, `ঢ়ু`, `ঢ়ূ`, `ড়ৃ`, `ঢ়ৃ`-এর `ু`/`ূ`/`ৃ`-কার বিন্দুর ওপর না উঠে ঠিক বিন্দুর নিচে মাঝখানে বসে।
- **য-ফলা ও চন্দ্রবিন্দু অ্যালাইনমেন্ট:** `বিদ্যুৎ`, `মৃত্যু`, `চ্যুত`, `ব্যূহ`, `চাঁদ`, `ছোঁয়া`, `বাঁশি`, `খোঁজ`-এ নিখুঁত পজিশনিং।
- **৪০৩+ যুক্তবর্ণ ও ফলা সাপোর্ট:** আধুনিক `bng2` ও লিগ্যাসি `beng` উভয় ইঞ্জিনে সম্পূর্ণ যুক্তাক্ষর ও রেফ (`র্`), র-ফলা (`্র`), য-ফলা (`্য`), ZWJ (`র‍্যাব`) সাপোর্ট।
- **পূর্ণাঙ্গ স্পেশাল ক্যারেক্টার:** `@`, `$`, `&`, `\`, `^`, `_`, `|`, `~`, `–`, `—`, `…`, `•`, `×`, `÷`, `±`, `°`, `©`, `®`, `™`, `৳`, `।`, `॥`সহ ৫৭টি চিহ্ন।

## ডাউনলোড ও ইনস্টল (Windows)

1. `dist/` ফোল্ডার থেকে ৪টি ফন্ট ফাইল ডাউনলোড করুন:
   - `SutonnyPro-Regular.ttf`
   - `SutonnyPro-Bold.ttf`
   - `SutonnyPro-Italic.ttf`
   - `SutonnyPro-BoldItalic.ttf`
2. অথবা পুরো রিপোজিটরি ডাউনলোড করে **MS Word বন্ধ রেখে** `install_sutonnypro.bat` ডাবল-ক্লিক করুন (১-ক্লিকে সিস্টেম-ওয়াইড ক্লিন ইনস্টল হয়ে যাবে)।

## প্রজেক্ট স্ট্রাকচার

- `dist/` — কম্পাইল্ড `SutonnyPro` ইউনিকোড `.ttf` ফন্ট ফ্যামিলি (৪টি স্টাইল)
- `data/glyph_map.json` — সম্পূর্ণ ২৪৪-গ্লিফ ও ৪০৩-রুল OpenType ম্যাপিং
- `data/test_words.txt` — ১৬৭+ কঠিন বাংলা শব্দের টেস্ট কর্পাস
- `fea/` — জেনারেটেড OpenType `GSUB` / `GPOS` / `GDEF` ফিচার ফাইল
- `scripts/build_font.py` — মাস্টার OpenType কম্পাইলার (`fontTools` + `feaLib`)
- `scripts/verify_shaping.py` — `HarfBuzz` + `OTS` অটোমেটেড ভেরিফায়ার
- `install_sutonnypro.bat` / `.ps1` — Windows ১-ক্লিক ক্লিন ইনস্টলার

## বিল্ড ও ভেরিফিকেশন

```bash
pip install fonttools uharfbuzz opentype-sanitizer pillow
python scripts/build_font.py --all
python scripts/verify_shaping.py dist/SutonnyPro-Regular.ttf
```
