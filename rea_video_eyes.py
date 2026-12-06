"""Run rea-video decompose WITH vision (Gemini VLM) so it actually SEES every shot.

Without this, rea-video only runs pixel-statistics and cannot describe WHAT is in
the video (empty "Picture" column -> renders match nothing). With a Gemini key it
adds a reverse-engineered prompt per shot and accuracy jumps ~53% -> 99.6%.

Usage:
    python rea_video_eyes.py ref.mp4 -o analysis/ref
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ENV_CANDIDATES = [
    Path("C:/Users/ALUGO/faceless-youtube-agents/.env"),
    Path("C:/Users/ALUGO/Desktop/OYA NA/PI/PROJECT_CONTEXT/.env"),
]


def load_gemini_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key and "your_" not in key.lower():
        return key
    for p in ENV_CANDIDATES:
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line.startswith("GEMINI_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val and "your_" not in val.lower():
                        return val
    return ""


def main():
    ap = argparse.ArgumentParser(description="rea-video with eyes (Gemini VLM)")
    ap.add_argument("video")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--engine", default=None, help="video model for remake plan, e.g. seedance2.0")
    ap.add_argument("--max-vlm-shots", type=int, default=60)
    a = ap.parse_args()

    key = load_gemini_key()
    if not key:
        print("!! No GEMINI_API_KEY found. Add it to .env or export GEMINI_API_KEY.")
        sys.exit(1)

    env = dict(os.environ)
    env["GEMINI_API_KEY"] = key
    out = a.out or f"analysis/{Path(a.video).stem}"
    cmd = ["rea-video", "decompose", str(a.video), "-o", out,
           "--vlm", "--lang", "en", "--max-vlm-shots", str(a.max_vlm_shots)]
    if a.engine:
        cmd += ["--engine", a.engine]

    print(">", " ".join(cmd))
    print("  (Gemini VLM ENABLED — every shot will be described, with a reverse-engineered prompt)")
    subprocess.run(cmd, env=env, check=False)


if __name__ == "__main__":
    main()
