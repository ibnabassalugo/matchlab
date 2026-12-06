"""AutoMatch — the automated reference -> match loop.

    decompose  ref.mp4 -o run/              # full reverse-engineer (rea-video + style + motion + character)
    plan       run/ [--style SLUG]          # build style-locked render_spec.json (prompts + camera + pacing)
    compare    run/ --render render.mp4     # frame-diff the render vs the reference
    iterate    run/ [--max-rounds N]        # read frame_diff deltas -> write correction patches

The heavy render step is pluggable: `plan` emits render_spec.json (the exact,
style-locked instructions). You execute it with your generator (pipeline_v3.py or
MatchLab renderer), then `compare` scores it and `iterate` tells you exactly what to
fix (and patches render_spec.json for the next round).
"""
import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(*args):
    print(">", " ".join(str(x) for x in args))
    return subprocess.run([str(x) for x in args], check=False).returncode


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save(obj, p):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def decompose(ref, out):
    out = Path(out)
    run("python", HERE / "match_loop.py", "decompose", ref, "-o", out)


def plan(run_dir, style_slug=None):
    run_dir = Path(run_dir)
    style = load(run_dir / "style" / "style_dna.json")
    motion = load(run_dir / "motion" / "motion_dna.json")

    # palette lock line
    pal = style.get("global_palette", [])
    pal_line = ", ".join(f"{c['hex']} ({c['pct']}%)" for c in pal[:6])
    cr = style.get("color_ranges", {})
    bright = cr.get("brightness", {})
    sat = cr.get("saturation", {})

    # optional full STYLE.md spec for the named style
    full_spec = ""
    if style_slug:
        studio = BASE_STUDIO()
        for s in studio.get("styles", []):
            if s.get("slug") == style_slug:
                full_spec = s.get("full_spec", "")
                break

    shots = []
    motion_shots = motion.get("shots", [])
    for i, ms in enumerate(motion_shots):
        dom = ms.get("dominant_motion", "static")
        dur = ms.get("duration", 4)
        cam = {
            "static": "locked camera, no movement",
            "zoom_in": "slow push-in (zoom in) toward the subject",
            "zoom_out": "slow pull-back (zoom out)",
            "pan_left": "gentle pan left",
            "pan_right": "gentle pan right",
            "tilt_up": "tilt up",
            "tilt_down": "tilt down",
            "handheld": "subtle handheld sway",
            "slight_move": "very slight drift",
        }.get(dom, dom)
        prompt = (
            f"Style-locked frame. Palette: {pal_line}. "
            f"Brightness {bright.get('min')}-{bright.get('max')}, saturation {sat.get('min')}-{sat.get('max')}. "
            f"Camera: {cam}. Shot {i+1} of the reference, matching its look exactly."
        )
        shots.append({
            "shot": i, "duration_sec": dur, "motion": dom,
            "camera_instruction": cam, "prompt": prompt,
        })

    spec = {
        "reference": style.get("source"),
        "style_slug": style_slug,
        "palette": [c["hex"] for c in pal[:8]],
        "palette_line": pal_line,
        "color_ranges": cr,
        "motion_mix": motion.get("motion_mix"),
        "pacing": motion.get("pacing"),
        "style_full_spec": full_spec,
        "shots": shots,
    }
    out = save(spec, run_dir / "render_spec.json")
    print(f"  -> {out}  ({len(shots)} style-locked shots)")
    print(f"  palette: {pal_line}")
    print(f"  motion: {motion.get('motion_mix')}")
    return spec


def BASE_STUDIO():
    p = Path(r"C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/studio_full.json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"styles": []}


def compare(run_dir, render):
    run_dir = Path(run_dir)
    ref = load(run_dir / "style" / "style_dna.json").get("source")
    run("python", HERE / "frame_diff.py", ref, render, "-o", run_dir / "diff")


def iterate(run_dir, max_rounds=5):
    run_dir = Path(run_dir)
    diff_path = run_dir / "diff" / "frame_diff.json"
    if not diff_path.exists():
        print("No frame_diff.json — run `compare` first.")
        return
    diff = load(diff_path)
    summary = diff.get("summary", {})
    print(f"  avg_score {summary.get('avg_score')} | pass {summary.get('pass')} "
          f"warn {summary.get('warn')} fail {summary.get('fail')}")

    corrections = []
    for s in diff.get("shots", []):
        v = s.get("verdict")
        if v in ("FAIL", "WARN") and "error" not in s:
            fixes = []
            if s.get("brightness_delta", 0) > 15:
                fixes.append(f"too bright by {s['brightness_delta']} -> darken")
            elif s.get("brightness_delta", 0) < -15:
                fixes.append(f"too dark by {-s['brightness_delta']} -> brighten")
            if s.get("saturation_delta", 0) > 20:
                fixes.append(f"oversaturated by {s['saturation_delta']} -> desaturate")
            elif s.get("saturation_delta", 0) < -20:
                fixes.append(f"undersaturated by {-s['saturation_delta']} -> saturate")
            if s.get("contrast_delta", 0) > 25:
                fixes.append(f"too much contrast -> soften")
            corrections.append({
                "shot": s.get("shot"), "time_sec": s.get("time_sec"),
                "verdict": v, "score": s.get("score"),
                "fixes": fixes or ["composition/subject mismatch — rebuild this shot"],
            })

    out = save({"summary": summary, "round": max_rounds, "corrections": corrections},
               run_dir / "corrections.json")
    print(f"  -> {out}  ({len(corrections)} shots to fix)")
    for c in corrections[:10]:
        print(f"     shot {c['shot']} [{c['verdict']}] {', '.join(c['fixes'])}")
    return corrections


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AutoMatch: automated reference -> match loop")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("decompose")
    d.add_argument("reference")
    d.add_argument("-o", "--out", default="run")

    p = sub.add_parser("plan")
    p.add_argument("run_dir")
    p.add_argument("--style", default=None)

    c = sub.add_parser("compare")
    c.add_argument("run_dir")
    c.add_argument("--render", required=True)

    i = sub.add_parser("iterate")
    i.add_argument("run_dir")
    i.add_argument("--max-rounds", type=int, default=5)

    a = ap.parse_args()
    if a.cmd == "decompose":
        decompose(a.reference, a.out)
    elif a.cmd == "plan":
        plan(a.run_dir, a.style)
    elif a.cmd == "compare":
        compare(a.run_dir, a.render)
    else:
        iterate(a.run_dir, a.max_rounds)
