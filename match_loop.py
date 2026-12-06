"""MatchLab orchestrator.

    decompose  ->  reverse-engineer a reference's LOOK + MOVEMENT + SHOTS + CHARACTERS
    compare    ->  verify your render against the reference (per-shot similarity)

Usage:
    python match_loop.py decompose ref.mp4 -o matchlab_out/name
    python match_loop.py compare   ref.mp4 render.mp4 -o diff_out/
"""
import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(*args):
    print(">", " ".join(str(x) for x in args))
    subprocess.run([str(x) for x in args], check=False)


def decompose(reference, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    print("\n[1/4] rea-video WITH eyes (Gemini VLM) — shot-by-shot + remake plan")
    run("python", HERE / "rea_video_eyes.py", reference, "-o", out / "rea-video")
    print("\n[2/4] style lock — the LOOK (palette, color, grain)")
    run("python", HERE / "style_lock.py", reference, "-o", out / "style")
    print("\n[3/4] motion DNA — the MOVEMENT (camera moves, cuts, pacing)")
    run("python", HERE / "motion_dna.py", reference, "-o", out / "motion")
    print("\n[4/4] character lock — recurring faces + skin/hair palette")
    run("python", HERE / "character_lock.py", reference, "-o", out / "character")

    print(f"\nDone. Remake spec in {out}/")
    print("  rea-video/report.html  — full shot breakdown + per-shot reverse prompts")
    print("  style/style_dna.json   — palette + color ranges to LOCK every prompt")
    print("  motion/motion_dna.json — camera language + pacing to reproduce movement")
    print("  character/             — face crops + character color DNA")


def compare(reference, render, out):
    print("\n[compare] frame-diff render vs reference")
    run("python", HERE / "frame_diff.py", reference, render, "-o", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="MatchLab: reverse-engineer + verify a reference video.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("decompose", help="extract style+motion+character DNA from a reference")
    d.add_argument("reference")
    d.add_argument("-o", "--out", default="matchlab_out")

    c = sub.add_parser("compare", help="compare your render against a reference")
    c.add_argument("reference")
    c.add_argument("render")
    c.add_argument("-o", "--out", default="diff_out")

    a = ap.parse_args()
    if a.cmd == "decompose":
        decompose(a.reference, a.out)
    else:
        compare(a.reference, a.render, a.out)
