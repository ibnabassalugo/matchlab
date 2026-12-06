"""Extract a machine-usable 'recipe' for ALL 100 lemo-opuscar styles.

A recipe = the style dimensions a generic canvas renderer can apply:
  palette, background (dark/light/paper), effects (glow/grain/hand-drawn/dither/
  scanline/vignette), motion (fps + camera), fonts, category.

This is the scalable answer to 'do 100 styles': one engine x 100 recipes, instead
of 100 bespoke renderers. Bespoke code can still be added per-style on demand.

Usage:  python extract_recipes.py
"""
import json
import re
from pathlib import Path

from load_style import load_style, _studio

OUT = Path(r"C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/style_recipes.json")

def _background(spec, pal):
    low = spec.lower()
    # high-signal explicit overrides only
    if re.search(r"chalkboard|blackboard|night street|midnight|black lacquer", low):
        return "dark"
    if re.search(r"whiteboard|light table|near-white", low):
        return "light"
    return _brightness(pal)


EFFECTS = [
    ("glow",       r"\bglow|neon|bloom|halo|emission|backlit|fluoresc|incandescent"),
    ("grain",      r"\bgrain|film grain|noise"),
    ("vignette",   r"vignette"),
    ("hand-drawn", r"hand-drawn|sketch|marker|pencil|chalk|crayon|one-line|brush|ink wash"),
    ("dither",     r"dither|halftone|one-bit"),
    ("scanline",   r"scanline|CRT|oscilloscope|terminal"),
    ("paper",      r"paper|watercolor|wash|parchment"),
    ("vector",     r"flat design|geometric|bauhaus|swiss|vector"),
    ("3d",         r"\b3d\b|three\.js|webgl|low-poly|lowpoly|miniature|isometric"),
]


def _brightness(hexs):
    if not hexs:
        return "dark"
    h = hexs[0].lstrip("#")
    if len(h) != 6:
        return "dark"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return "light" if lum > 180 else ("paper" if lum > 120 else "dark")


def recipe_for(s):
    spec = s.get("full_spec", "") or ""
    low = spec.lower()
    effects = [name for name, pat in EFFECTS if re.search(pat, low)]
    pal = re.findall(r"#[0-9A-Fa-f]{6}", spec)
    # prefer the Example line palette
    m = re.search(r"Example[^\n]*", spec)
    if m:
        p2 = re.findall(r"#[0-9A-Fa-f]{6}", m.group(0))
        if p2:
            pal = p2
    fps = int(re.search(r"(\d+)\s*fps", spec).group(1)) if re.search(r"(\d+)\s*fps", spec) else 30
    bg = _background(spec, pal)
    return {
        "slug": s.get("slug"),
        "name": s.get("name"),
        "category": s.get("category"),
        "palette": pal[:8],
        "fps": fps,
        "background": bg,
        "effects": effects,
        "camera_moves": re.findall(r"\b(macro|whip pan|lateral truck|locked|slow push|crane|rise|pull back|tilt|pan)\b", low)[:8],
        "fonts": sorted(set(re.findall(r"\b([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)*(?: Sans| Serif| Mono| SC| Display))\b", spec)))[:5],
        "essence": (s.get("style_prompt", "") or "").split("\n")[0].lstrip("> # ").strip()[:160],
    }


def main():
    styles = _studio().get("styles", [])
    recipes = [recipe_for(s) for s in styles]
    OUT.write_text(json.dumps(recipes, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"recipes: {len(recipes)} -> {OUT}")
    from collections import Counter
    print("backgrounds:", dict(Counter(r['background'] for r in recipes)))
    print("effect coverage:", Counter(e for r in recipes for e in r['effects']).most_common(8))
    # sample
    for r in recipes[:3]:
        print(f"  {r['slug']:24s} {r['background']:6s} {r['effects']}")
    return recipes


if __name__ == "__main__":
    main()
