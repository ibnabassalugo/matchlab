---
name: film-studio
description: Produce a faceless video/film in a named style from the Lemo-Opuscar
  library (100 film styles), or reproduce any reference video's LOOK + MOVEMENT.
  Use when the user asks for a video in a style (e.g. Watercolor Brush, Ukiyo-e,
  Satellite Briefing, Impasto Oil Painting), to clone/match a reference video, or
  to run the automated match loop. This is the pi-native conversion of the
  Claude Code "lemo-opuscar" skill + rea-video + the MatchLab toolkit.
---

# Film Studio (pi-native)

This skill converts two Claude Code ecosystems into pi-native tools:

1. **Lemo-Opuscar** — 100 film styles, each a full production spec (essence,
   materials/rendering, exact hex palette, typography, motion fps/easing, camera
   grammar). Lives in `lemo-opuscar/styles/<slug>/STYLE.md`.
2. **Awesome-Opus5.5-Videos** — 703 viral video prompts (code-rendered: Canvas/SVG/
   Three.js/GLSL). Lives in `awesome-opus5-5-videos/prompts/*.md`.
3. **MatchLab** — reverse-engineer + verify: rea-video (with Gemini VLM), style lock,
   motion DNA, character lock, frame diff.

## Where everything lives

- Registry (all 100 styles + 703 prompts, full specs): `C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/studio_full.json`
- Tools: `C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/matchlab/`

## Workflows

### A. Pick a style + make a film (the "studio" workflow)

1. Query the registry for a style by name/category:
   `python -c "import json;d=json.load(open('studio_full.json',encoding='utf-8'));print([(s['slug'],s['name'],s['category']) for s in d['styles'] if 'water' in s['name'].lower()])"`
2. Read the full spec: the style's `full_spec` field (STYLE.md) contains the exact
   hex palette, camera grammar, motion rules and rendering math.
3. Generate the film in code (HTML/Canvas/SVG/Three.js) or via the AI path (Flux
   images + img2vid), following the spec literally — use the exact hex codes and
   camera moves from the spec. Node + ffmpeg are available for code renders.
4. Voice: Edge TTS (free) or a real human voice for sensitive niches (finance/health).

### B. Match a reference video (the clone workflow)

```bash
cd matchlab
python auto_match.py decompose "ref.mp4" -o run/name     # reverse-engineer (with Gemini eyes)
python auto_match.py plan       run/name --style SLUG    # style-locked render spec
# ... run your generator using run/name/render_spec.json ...
python auto_match.py compare    run/name --render my.mp4 # score it
python auto_match.py iterate    run/name                 # what to fix + patches
```

### C. Regenerate the registry (after updating repos)

```bash
python extract_styles_full.py   # rebuilds studio_full.json
```

## Rules (hard)

- **Lock the palette**: inject `style_dna.json` global_palette hex codes into EVERY
  prompt. "Distinctive + consistent style" is what keeps a channel monetizable and
  un-flagable (the inauthentic-content policy rewards it).
- **Match the engine to the reference**: code-rendered reference -> code render;
  AI-video reference -> AI image->video; Blender -> Blender. Don't cross engines.
- **Measure, don't guess**: always run `frame_diff.py` before shipping. Fix FAIL/WARN
  shots using the deltas (brightness/saturation/contrast).
- **NO Ken Burns, NO stock footage, NO dark gradient fallbacks.**
- **FINANCE/health + AI voice = non-monetizable** (AI-persona policy). Use a human voice.
