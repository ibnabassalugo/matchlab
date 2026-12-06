"""critique.py — Gemini as my EYES. Send rendered frames to Gemini vision for a
brutal, specific visual critique. This is the workaround for "I can't see images."

Usage:
    python critique.py video.mp4 [--times 0:04,0:15,0:30,1:00]
    python critique.py image.jpg
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(r"C:\Users\ALUGO\faceless-youtube-agents\.env")
KEY = os.getenv("GEMINI_API_KEY", "")

BASE = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODEL = "gemini-2.5-flash"

PROMPT = """You are a brutally honest visual-quality critic for faceless YouTube true-crime
documentaries (the standard to match is channels like EWU Crime Storytime, blameitonjorge,
The Decoder). Look at this frame. Give:
1. A 1-10 score.
2. The 3-5 MOST damaging problems (typography, composition, color, lighting, realism,
   what specifically looks cheap/fake/amateur/placeholder).
3. Concrete, actionable fixes for each (e.g. "the font is a default sans-serif and too
   small — use a bold condensed serif at 2x size, tighter tracking").
Be specific and harsh. Do not be polite."""


def _img_b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def ask(path):
    import time
    import requests
    for attempt in range(4):
        r = requests.post(BASE, headers={"Authorization": f"Bearer {KEY}",
                                         "Content-Type": "application/json"},
                          json={"model": MODEL, "messages": [{
                              "role": "user",
                              "content": [
                                  {"type": "text", "text": PROMPT},
                                  {"type": "image_url", "image_url": {
                                      "url": f"data:image/jpeg;base64,{_img_b64(path)}"}},
                              ]}]}, timeout=120)
        d = r.json()
        if isinstance(d, list) and d:
            d = d[0]
        if isinstance(d, dict) and d.get("error", {}).get("code") in (503, 429):
            time.sleep(5 * (attempt + 1))
            continue
        try:
            return d["choices"][0]["message"]["content"]
        except Exception:
            return f"ERROR: {json.dumps(d)[:400]}"
    return "ERROR: rate-limited (503) after retries"


def frames_from_video(video, times):
    out = []
    tmp = Path(tempfile.mkdtemp(prefix="crit_"))
    for t in times:
        p = tmp / f"f_{t.replace(':', '-')}.jpg"
        subprocess.run(["ffmpeg", "-y", "-ss", t, "-i", str(video),
                        "-frames:v", "1", "-q:v", "2", str(p)],
                       capture_output=True)
        if p.exists():
            out.append((t, p))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("media")
    ap.add_argument("--times", default="0:04,0:15,0:30,1:00")
    a = ap.parse_args()

    media = Path(a.media)
    if media.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
        frames = frames_from_video(media, [t.strip() for t in a.times.split(",")])
    else:
        frames = [("frame", media)]

    for t, p in frames:
        print(f"\n{'='*70}\n## {a.media} @ {t}\n{'='*70}")
        print(ask(p))
