"""Convert lemo-opuscar (100 film styles) + awesome-opus5-5-videos (703 prompts)
into ONE rich registry for pi/Python: studio_full.json.

This is BETTER than index.json: it carries the FULL STYLE.md spec (exact hex
palette, camera grammar, motion fps/easing, typography, rendering math) + structured
style.json metadata, not just the one-paragraph summary.

Usage:
    python extract_styles_full.py
"""
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path(r"C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO")
STYLES_DIR = BASE / "lemo-opuscar" / "styles"
PROMPTS_DIR = BASE / "awesome-opus5-5-videos" / "prompts"
VIDEOS_JSON = BASE / "awesome-opus5-5-videos" / "data" / "videos.json"


def extract_styles():
    styles = []
    for sj in sorted(STYLES_DIR.glob("*/style.json")):
        try:
            meta = json.loads(sj.read_text(encoding="utf-8"))
        except Exception:
            continue
        folder = sj.parent
        style_md = (folder / "STYLE.md").read_text(encoding="utf-8", errors="ignore") if (folder / "STYLE.md").exists() else ""
        demo_md = (folder / "DEMO.md").read_text(encoding="utf-8", errors="ignore") if (folder / "DEMO.md").exists() else ""
        hexes = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b", style_md)))
        fps = sorted(set(re.findall(r"(\d+)\s*fps", style_md)))
        moves = sorted(set(re.findall(r"\b(pan|tilt|zoom|dolly|push|glide|track|crane|roll)\b", style_md, re.I)))
        styles.append({
            "slug": meta.get("slug"),
            "name": meta.get("en"),
            "name_cn": meta.get("cn"),
            "aka": meta.get("aka", []),
            "category": meta.get("category_en"),
            "demo_film": meta.get("film"),
            "line": meta.get("line", ""),
            "uses": meta.get("uses", []),
            "duration_sec": meta.get("dur"),
            "palette_hex": hexes[:16],
            "fps_mentions": fps[:6],
            "camera_moves": moves[:12],
            "style_prompt": style_md[:600],
            "full_spec": style_md,
            "demo": demo_md[:2000],
        })
    return styles


def extract_prompts():
    prompts = []
    for pm in sorted(PROMPTS_DIR.glob("*.md")):
        txt = pm.read_text(encoding="utf-8", errors="ignore")
        title = txt.split("\n", 1)[0].lstrip("# ").strip()
        prompts.append({"id": pm.stem, "title": title[:140], "prompt": txt})
    return prompts


if __name__ == "__main__":
    styles = extract_styles()
    prompts = extract_prompts()
    out = {"styles": styles, "prompts": prompts,
           "counts": {"styles": len(styles), "prompts": len(prompts)}}
    dest = BASE / "studio_full.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"styles: {out['counts']['styles']}  prompts: {out['counts']['prompts']}")
    print(f"-> {dest}  ({dest.stat().st_size / 1e6:.1f} MB)")
    print("\nstyle categories:")
    for c, n in Counter(s["category"] for s in styles).most_common():
        print(f"  {n:3d}  {c}")
