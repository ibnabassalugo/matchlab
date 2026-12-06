"""Load a lemo-opuscar STYLE.md -> machine-usable params.

This is the "wiring": it turns the prose spec into structured data (exact hex
palette, fps, camera moves, fonts, essence, colour logic) that a renderer can
actually use — instead of the truncated one-paragraph summary in index.json.

Usage:
    python load_style.py neon-tubes
    from load_style import load_style; print(load_style('neon-tubes')['palette'])
"""
import json
import re
from pathlib import Path

STUDIO = Path(r"C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/studio_full.json")
_CACHE = None


def _studio():
    global _CACHE
    if _CACHE is None:
        _CACHE = json.loads(STUDIO.read_text(encoding="utf-8"))
    return _CACHE


def load_style(slug):
    for s in _studio().get("styles", []):
        if s.get("slug") == slug:
            spec = s.get("full_spec", "") or ""
            return {
                "slug": slug,
                "name": s.get("name"),
                "category": s.get("category"),
                "palette": _palette(spec),
                "fps": _fps(spec),
                "camera_moves": _camera(spec),
                "fonts": _fonts(spec),
                "essence": _essence(s),
                "color_logic": _section(spec, "Colour logic"),
                "full_spec": spec,
            }
    return None


def _palette(spec):
    # prefer the "Example" line (it lists the DEMO's actual hex codes)
    m = re.search(r"Example[^\n]*", spec)
    if m:
        hexes = re.findall(r"#[0-9A-Fa-f]{6}", m.group(0))
        if hexes:
            return hexes
    return sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b", spec)))[:8]


def _fps(spec):
    m = re.search(r"(\d+)\s*fps", spec)
    return int(m.group(1)) if m else 30


def _camera(spec):
    moves = re.findall(r"\b(macro|whip pan|lateral truck|locked|slow push|crane|rise|pull back|tilt down|push in|pan)\b",
                       spec, re.I)
    return list(dict.fromkeys(m.lower() for m in moves))[:8]


def _fonts(spec):
    return sorted(set(re.findall(r"\b([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)*(?: Sans| Serif| Mono| SC| Display))\b", spec)))[:6]


def _essence(s):
    sp = s.get("style_prompt", "") or ""
    line = sp.split("\n")[0].lstrip("> ").strip()
    return line[:240]


def _section(spec, name):
    m = re.search(rf"##\s*\d*\.?\s*{name}\s*(.*?)(?=\n##\s|\Z)", spec, re.S)
    return m.group(1).strip()[:1200] if m else ""


if __name__ == "__main__":
    import sys
    slug = sys.argv[1] if len(sys.argv) > 1 else "neon-tubes"
    st = load_style(slug)
    if not st:
        print("unknown style slug:", slug)
        sys.exit(1)
    print(f"style: {st['name']}  ({st['category']})")
    print(f"palette: {st['palette']}")
    print(f"fps: {st['fps']}")
    print(f"camera_moves: {st['camera_moves']}")
    print(f"fonts: {st['fonts']}")
    print(f"essence: {st['essence'][:200]}")
