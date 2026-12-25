"""Audit SutonnyMJ source TTF fonts and cross-reference external Sadhin ANSI layout.

Generates:
  - audit/sutonny_audit.json : full metadata, glyph metrics, cmap & classic_ansi cross-reference
  - audit/glyph_sheet.html   : interactive SVG specimen sheet of every glyph in SutonnyMJ-Regular
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"


def load_classic_ansi_map(ansi_path: Path) -> dict[str, dict[str, Any]]:
    """Extract ANSI char -> info from external classic_ansi.json without copying it."""
    if not ansi_path.exists():
        return {}
    raw = json.loads(ansi_path.read_text(encoding="utf-8"))
    mapping: dict[str, dict[str, Any]] = {}

    for key, entry in raw.items():
        if isinstance(entry, dict) and key in ("keys", "ligatures", "conjuncts", "glyph_to_unicode"):
            pass

    # Parse glyph_to_unicode or keys/conjuncts depending on structure
    if "glyph_to_unicode" in raw and isinstance(raw["glyph_to_unicode"], dict):
        for ansi_ch, uni in raw["glyph_to_unicode"].items():
            mapping[ansi_ch] = {"unicode": uni, "source": "glyph_to_unicode"}

    if "keys" in raw and isinstance(raw["keys"], dict):
        for vk, pair in raw["keys"].items():
            if not isinstance(pair, dict):
                continue
            for layer in ("normal", "shift"):
                ch = pair.get(layer)
                if ch and ch not in mapping:
                    mapping[ch] = {"unicode": "", "source": f"key:{vk}:{layer}"}

    for list_key in ("ligatures", "conjuncts", "two_char_rules", "rules"):
        block = raw.get(list_key)
        if isinstance(block, dict):
            for k, v in block.items():
                if isinstance(v, str) and v not in mapping:
                    mapping[v] = {"unicode": k, "source": list_key}
        elif isinstance(block, list):
            for item in block:
                if isinstance(item, dict):
                    out = item.get("output") or item.get("ansi")
                    uni = item.get("unicode") or item.get("sequence") or ""
                    if out and out not in mapping:
                        mapping[out] = {"unicode": uni, "source": list_key}
    return mapping


def inspect_font(ttf_path: Path, ansi_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    font = TTFont(ttf_path)
    glyph_order = font.getGlyphOrder()
    cmap = font.getBestCmap() or {}
    hmtx = font["hmtx"].metrics
    glyf = font["glyf"]
    glyph_set = font.getGlyphSet()

    # Reverse cmap: glyph_name -> list of codepoints
    rev_cmap: dict[str, list[int]] = {}
    for cp, gname in cmap.items():
        rev_cmap.setdefault(gname, []).append(cp)

    glyphs: list[dict[str, Any]] = []
    for gid, gname in enumerate(glyph_order):
        aw, lsb = hmtx[gname]
        g = glyf[gname]
        g.recalcBounds(glyf)
        bbox = [g.xMin, g.yMin, g.xMax, g.yMax] if g.numberOfContours != 0 else [0, 0, 0, 0]
        cps = sorted(rev_cmap.get(gname, []))
        chars = [chr(cp) for cp in cps]
        ansi_hits = [ansi_map[ch] for ch in chars if ch in ansi_map]

        pen = SVGPathPen(glyph_set)
        glyph_set[gname].draw(pen)

        glyphs.append({
            "gid": gid,
            "name": gname,
            "codepoints": [f"U+{cp:04X}" for cp in cps],
            "cp_ints": cps,
            "ansi_chars": chars,
            "ansi_ref": ansi_hits[0] if ansi_hits else None,
            "advance_width": aw,
            "lsb": lsb,
            "bbox": bbox,
            "contours": g.numberOfContours,
            "is_composite": g.isComposite(),
            "svg_path": pen.getCommands(),
        })

    hhea = font["hhea"]
    os2 = font["OS/2"]
    head = font["head"]
    return {
        "file": ttf_path.name,
        "units_per_em": head.unitsPerEm,
        "glyph_count": len(glyph_order),
        "cmap_count": len(cmap),
        "tables": sorted(font.keys()),
        "metrics": {
            "hhea_ascent": hhea.ascent,
            "hhea_descent": hhea.descent,
            "hhea_lineGap": hhea.lineGap,
            "os2_sTypoAscender": os2.sTypoAscender,
            "os2_sTypoDescender": os2.sTypoDescender,
            "os2_usWinAscent": os2.usWinAscent,
            "os2_usWinDescent": os2.usWinDescent,
            "head_xMin": head.xMin,
            "head_yMin": head.yMin,
            "head_xMax": head.xMax,
            "head_yMax": head.yMax,
        },
        "glyphs": glyphs,
    }


def write_glyph_sheet_html(regular_data: dict[str, Any], out_html: Path) -> None:
    upm = regular_data["units_per_em"]
    cards: list[str] = []
    for g in regular_data["glyphs"]:
        cps = ", ".join(g["codepoints"]) or "(unmapped)"
        ansi_ch = html.escape(" ".join(g["ansi_chars"]))
        uni_hint = ""
        if g["ansi_ref"] and g["ansi_ref"].get("unicode"):
            uni_hint = html.escape(str(g["ansi_ref"]["unicode"]))
        d = g["svg_path"]
        # Flip Y axis for TrueType -> SVG coordinate space
        svg = (
            f'<svg viewBox="-200 -450 {upm + 400} {upm + 550}" class="glyph-svg">'
            f'<line x1="-200" y1="0" x2="{upm + 200}" y2="0" class="baseline"/>'
            f'<line x1="0" y1="-450" x2="0" y2="{upm}" class="origin"/>'
            f'<line x1="{g["advance_width"]}" y1="-450" x2="{g["advance_width"]}" y2="{upm}" class="advance"/>'
            f'<g transform="scale(1,-1)"><path d="{d}" fill="#111"/></g>'
            f"</svg>"
        )
        cards.append(
            f'<div class="card" data-search="{html.escape((g["name"] + " " + cps + " " + uni_hint).lower())}">'
            f'<div class="meta-top"><span>#{g["gid"]}</span><span>{html.escape(g["name"])}</span></div>'
            f"{svg}"
            f'<div class="meta-bot">'
            f'<div class="cp">{cps} <span class="ansi">{ansi_ch}</span></div>'
            f'<div class="dim">W:{g["advance_width"]} LSB:{g["lsb"]}</div>'
            + (f'<div class="uni">Ref: {uni_hint}</div>' if uni_hint else "")
            + "</div></div>"
        )

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>SutonnyMJ Glyph Audit Sheet ({regular_data["glyph_count"]} glyphs)</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; margin: 16px; background: #f6f7f9; color: #111; }}
  header {{ display: flex; gap: 16px; align-items: center; flex-wrap: wrap; margin-bottom: 16px; }}
  input {{ padding: 8px 12px; font-size: 14px; border: 1px solid #ccc; border-radius: 6px; min-width: 280px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }}
  .card {{ background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 8px; display: flex; flex-direction: column; }}
  .meta-top {{ display: flex; justify-content: space-between; font-size: 11px; color: #666; font-family: monospace; }}
  .glyph-svg {{ width: 100%; height: 110px; background: #fafafa; border: 1px solid #eee; margin: 6px 0; }}
  .baseline {{ stroke: #e57373; stroke-width: 12; stroke-dasharray: 24 18; }}
  .origin {{ stroke: #90caf9; stroke-width: 10; }}
  .advance {{ stroke: #a5d6a7; stroke-width: 10; stroke-dasharray: 18 18; }}
  .meta-bot {{ font-size: 11px; line-height: 1.4; }}
  .cp {{ font-family: monospace; color: #1565c0; }}
  .ansi {{ color: #d84315; font-weight: bold; }}
  .dim {{ color: #555; }}
  .uni {{ color: #2e7d32; font-weight: 600; }}
</style>
</head>
<body>
<header>
  <h2 style="margin:0">SutonnyMJ-Regular Glyph Sheet ({regular_data["glyph_count"]} glyphs, UPM {upm})</h2>
  <input id="q" placeholder="Filter by GID, glyph name, U+code..." oninput="filterCards()"/>
</header>
<div class="grid" id="grid">{''.join(cards)}</div>
<script>
function filterCards() {{
  const v = document.getElementById('q').value.trim().toLowerCase();
  for (const el of document.querySelectorAll('.card')) {{
    el.style.display = !v || el.dataset.search.includes(v) ? '' : 'none';
  }}
}}
</script>
</body>
</html>
"""
    out_html.write_text(page, encoding="utf-8")


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    audit_dir = ROOT / cfg["paths"]["audit_dir"]
    audit_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / cfg["paths"]["fea_dir"]).mkdir(parents=True, exist_ok=True)
    (ROOT / cfg["paths"]["dist_dir"]).mkdir(parents=True, exist_ok=True)

    ansi_path = Path(cfg["external_references"]["classic_ansi_json"])
    ansi_map = load_classic_ansi_map(ansi_path)

    report: dict[str, Any] = {
        "external_ansi_source": str(ansi_path),
        "external_ansi_entries": len(ansi_map),
        "styles": {},
    }

    for style, filename in cfg["source_fonts"].items():
        ttf_path = ROOT / filename
        if not ttf_path.exists():
            print(f"[WARN] Missing source font: {ttf_path}")
            continue
        info = inspect_font(ttf_path, ansi_map)
        # Strip heavy svg_path from JSON summary to keep JSON compact & readable
        compact = {
            **info,
            "glyphs": [{k: v for k, v in g.items() if k != "svg_path"} for g in info["glyphs"]],
        }
        report["styles"][style] = compact
        if style == "Regular":
            write_glyph_sheet_html(info, audit_dir / "glyph_sheet.html")

    # Cross-style glyph order parity check
    orders = {
        style: [g["name"] for g in data["glyphs"]]
        for style, data in report["styles"].items()
    }
    base_order = orders.get("Regular", [])
    parity = {style: (order == base_order) for style, order in orders.items()}
    report["glyph_order_parity_with_regular"] = parity

    out_json = audit_dir / "sutonny_audit.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Audit complete -> {out_json}")
    print(f"SVG glyph sheet -> {audit_dir / 'glyph_sheet.html'}")
    print(f"External classic_ansi.json entries loaded: {len(ansi_map)}")
    print(f"Glyph order parity across styles: {parity}")
    for style, data in report["styles"].items():
        m = data["metrics"]
        print(
            f"  {style:10s}: {data['glyph_count']} glyphs | cmap={data['cmap_count']} | "
            f"UPM={data['units_per_em']} | hhea=({m['hhea_ascent']}, {m['hhea_descent']}) | "
            f"OS/2 Win=({m['os2_usWinAscent']}, {m['os2_usWinDescent']})"
        )


if __name__ == "__main__":
    main()
