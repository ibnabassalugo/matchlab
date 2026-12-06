# Contributing to MatchLab

Thanks for helping out. MatchLab is a toolkit for reverse-engineering and reproducing
video look/movement/format — contributions in any of these areas are welcome:

- New **bespoke renderers** (add a style to `bespoke.py`)
- New **DNA extractors** (look / motion / character / audio)
- Better **match scoring** (`frame_diff.py`)
- **Vision-critique** improvements (`critique.py`)
- Docs, examples, bug fixes

## Getting started

```bash
git clone https://github.com/YOUR_USERNAME/matchlab.git
cd matchlab
pip install -r requirements.txt
```

System tools (free): ffmpeg, Google Chrome, Blender, Node.js.
Optional: a vision-capable API key (Gemini/Claude) for the "eyes" tools.

## Adding a new bespoke renderer

1. Add an entry to the `STYLES` dict in `bespoke.py`. Each entry is `(setup_js, render_js)`.
   - `setup_js` runs once inside the canvas page.
   - `render_js` runs inside `window.render(t)` with `ctx` (2D context), `GAS` (palette array),
     and `p` (progress 0–1).
2. Render it to test:
   ```bash
   echo '{"shots":[{"duration_sec":4}]}' > /tmp/spec.json
   python render_studio.py --spec /tmp/spec.json --engine code --style your-style --out /tmp/test.mp4
   ```
3. Optionally score it with `python critique.py /tmp/test.mp4`.

## Style guidelines

- Keep tools single-purpose and dependency-light (numpy + OpenCV + Pillow only for core).
- Don't commit API keys, generated registries, or large media files (see `.gitignore`).
- Docstrings on every public function.

## Pull requests

1. Open an issue describing the change first (for anything non-trivial).
2. Branch, implement, test locally.
3. Submit a PR with a clear description and a test/screenshot where relevant.

By contributing, you agree your code is licensed under the MIT license (see `LICENSE`).
