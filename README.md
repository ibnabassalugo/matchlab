# MatchLab

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Stars](https://img.shields.io/github/stars/ibnabassalugo/matchlab?style=social)](https://github.com/ibnabassalugo/matchlab)

**Reverse-engineer any video's look, movement, and format — then reproduce it.**

MatchLab is an open-source toolkit for faceless video creation. It answers one question:
*"I have a reference video that's going viral. How do I make my own version of it?"*

It does this by turning the answer into **measurable data** instead of guesswork.

## What it does

| Tool | What it extracts / produces |
|------|------------------------------|
| `rea_video_eyes.py` | Shot-by-shot breakdown of a reference video, **with a vision model** (Gemini/Claude) so it actually *sees* each shot — not just pixel statistics |
| `style_lock.py` | The **look**: exact hex palette, brightness/saturation/contrast ranges, grain |
| `motion_dna.py` | The **movement**: camera pan/tilt/zoom per shot, cut pacing (shots/min) |
| `character_lock.py` | Recurring faces + their skin/hair palette (for consistent characters) |
| `frame_diff.py` | A per-shot **match score** (SSIM + color) between your render and the reference |
| `render_studio.py` | Renders a spec to video via **code (headless Chrome)**, **Blender**, or **real footage** — no AI video model |
| `bespoke.py` | 12 hand-written canvas renderers (neon-tubes, teardown, art-deco, dark-documentary, map-explainer, …) |
| `critique.py` | Uses a vision model to **score and critique** a rendered frame (1–10) with concrete fixes |
| `extract_styles_full.py` | Builds a registry of **100 film styles** (from lemo-opuscar) + **703 viral prompts** (from awesome-opus5-5-videos) |
| `auto_match.py` / `match_loop.py` | The full loop: `decompose → plan → render → compare → iterate` |

## Why it exists

Faceless video creators are stuck between two bad options: pay for expensive production tools,
or guess. MatchLab fills the gap: it reverse-engineers *what already works* into reusable,
machine-readable specs, and it can render those specs with **$0 tools** (headless Chrome, Blender,
ffmpeg). This is the same approach behind the "one prompt → a whole film" code-rendered video
movement, but packaged so you can run it yourself.

## The workflow

```bash
# 1. Reverse-engineer a reference video (once)
python match_loop.py decompose ref.mp4 -o run/name

# 2. Build a style-locked render plan
python auto_match.py plan run/name --style neon-tubes

# 3. Render it
python render_studio.py --spec run/name/render_spec.json --engine code --style neon-tubes --out out.mp4

# 4. Score your render against the reference
python auto_match.py compare run/name --render out.mp4

# 5. Iterate with a vision critique
python critique.py out.mp4
```

## Install

```bash
# Python deps
pip install -r requirements.txt

# System tools (free)
#   - ffmpeg
#   - Google Chrome (for the code render engine)
#   - Blender (for the 3D render engine)
#   - Node.js (for the headless-Chrome renderer)

# Optional but recommended: a vision-capable API key (Gemini or Claude)
#   - used by rea_video_eyes.py and critique.py to actually "see" frames
#   - Gemini's OpenAI-compatible endpoint works out of the box

# Upstream style/prompt libraries (to run extract_styles_full.py)
git clone https://github.com/lemomo-ai/lemo-opuscar
git clone https://github.com/yihui-dev/awesome-opus5-5-videos
```

## Configuration

A few paths are currently hard-coded for the original author's machine — edit these in the
files before first use:

| File | Constant | What to set |
|------|----------|-------------|
| `render_studio.py` | `CHROME` | Path to `chrome.exe` |
| `render_studio.py` | `BLENDER` | Path to `blender.exe` |
| `bespoke.py` | `CHROME` | Same Chrome path |
| `load_style.py` / `extract_recipes.py` | `STUDIO` / `OUT` | Where `studio_full.json` lives |
| `rea_video_eyes.py` | `ENV_CANDIDATES` | Path(s) to your `.env` with the API key |

(These will be moved to environment variables in a future release.)

## Roadmap

See [ROADMAP.md](ROADMAP.md) — from path/config cleanup to a published PyPI package.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) — new renderers, better scoring, docs, and bug fixes are
always welcome.

## License

MIT — see [LICENSE](LICENSE).

The style/prompt registries (`studio_full.json`, `style_recipes.json`) are **not** included in
this repo; they are generated from the upstream lemo-opuscar and awesome-opus5-5-videos repos,
which have their own licenses.
