# Roadmap

## v0.1 — Core (current)
- [x] Reverse-engineer a reference video (rea-video + vision model)
- [x] Extract look (palette/color/grain), motion (camera/pacing), character DNA
- [x] Score a render against the reference (`frame_diff.py`)
- [x] Render via code (headless Chrome), Blender, and real footage
- [x] 12 bespoke style renderers + a 100-style recipe system
- [x] Vision-based critique loop (`critique.py`)

## v0.2 — Cleanup & portability (next)
- [ ] Move hard-coded paths (Chrome/Blender/registry) to a `config.py` / env vars
- [ ] Add more bespoke renderers (teardown, telestrator, flat-space-explainer, …)
- [ ] Package as an installable CLI (`pip install matchlab`)
- [ ] Auto-iteration: render → critique → apply fix → re-render, until it passes
- [ ] CI that runs `frame_diff` + `critique` on sample renders

## v0.3 — Ecosystem
- [ ] Plug in more vision providers (Claude, GPT, local)
- [ ] A "format zoo" — pre-built, tested render specs for common niches (true crime, tech, finance, science)
- [ ] Docs + example renders for every bespoke style

## v1.0 — Stable
- [ ] Unit tests + a stable Python API
- [ ] Published on PyPI
- [ ] Tutorials + a getting-started video

*Priorities shift based on what real users actually need — open an issue and tell us.*
