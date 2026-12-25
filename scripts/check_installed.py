"""Inspect all installed SutonnyPro font files and Windows registry entries."""

from __future__ import annotations

import os
import pathlib
import winreg
from fontTools.ttLib import TTFont

print("=== FILES ON DISK ===")
dirs = [
    pathlib.Path(r"C:\Windows\Fonts"),
    pathlib.Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts",
    pathlib.Path(r"D:\All Apps Project\Font\dist"),
]
for d in dirs:
    if not d.exists():
        continue
    matches = sorted(d.glob("*SutonnyPro*"))
    print(f"\nDir: {d} ({len(matches)} files)")
    for p in matches:
        try:
            f = TTFont(p)
            rev = round(f["head"].fontRevision, 3)
            ng = len(f.getGlyphOrder())
            cm = f.getBestCmap() or {}
            at_gn = cm.get(0x40)
            at_aw = f["hmtx"].metrics[at_gn][0] if at_gn else -1
            at_c = f["glyf"][at_gn].numberOfContours if at_gn else -1
            print(f"  {p.name:34s} | rev={rev:5.3f} | glyphs={ng:3d} | @=({at_gn}, aw={at_aw}, contours={at_c})")
        except Exception as e:
            print(f"  {p.name:34s} | ERROR: {e}")

print("\n=== REGISTRY ENTRIES ===")
for hive_name, hive in [("HKLM", winreg.HKEY_LOCAL_MACHINE), ("HKCU", winreg.HKEY_CURRENT_USER)]:
    try:
        key = winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
        i = 0
        found = 0
        while True:
            try:
                name, val, _ = winreg.EnumValue(key, i)
                if "sutonnypro" in name.lower() or "sutonnypro" in str(val).lower():
                    print(f"  {hive_name}: {name} => {val}")
                    found += 1
                i += 1
            except OSError:
                break
        if found == 0:
            print(f"  {hive_name}: (none)")
        winreg.CloseKey(key)
    except OSError as e:
        print(f"  {hive_name} error: {e}")
