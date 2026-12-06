"""Extract the MOVEMENT (motion DNA) of a reference video: camera moves + cut pacing.

Usage:
    python motion_dna.py ref.mp4 -o motion_out/

Outputs motion_dna.json with per-shot motion type (static/pan/tilt/zoom/handheld),
magnitude + direction, plus pacing (shots per minute, avg shot duration).
"""
import argparse
from collections import Counter
from pathlib import Path
import numpy as np
import cv2
from common import detect_shots, as_json


def _corner_flow(fx, fy, x, y):
    y = max(0, min(fx.shape[0] - 1, y))
    x = max(0, min(fx.shape[1] - 1, x))
    return float(fx[y, x]), float(fy[y, x])


def classify_flow(fx, fy):
    """Classify camera motion from a dense optical flow field."""
    mag = np.sqrt(fx * fx + fy * fy)
    mean_mag = float(mag.mean())
    mean_fx = float(fx.mean())
    mean_fy = float(fy.mean())

    h, w = fx.shape
    tlx, tly = _corner_flow(fx, fy, 0, 0)
    trx, try_ = _corner_flow(fx, fy, w - 1, 0)
    blx, bly = _corner_flow(fx, fy, 0, h - 1)
    brx, bry = _corner_flow(fx, fy, w - 1, h - 1)
    # zoom-in = magnification = features move radially OUTWARD from center.
    #   -> right-edge x-flow positive, left-edge x-flow negative => spread positive.
    hspread = trx - tlx
    vspread = bry - tly
    div = (hspread + vspread) / 2.0

    if mean_mag < 0.4:
        mtype = "static"
    elif abs(div) > 0.6:
        mtype = "zoom_in" if div > 0 else "zoom_out"
    elif abs(mean_fx) > abs(mean_fy) * 1.3 and abs(mean_fx) > 0.3:
        mtype = "pan_right" if mean_fx < 0 else "pan_left"
    elif abs(mean_fy) > abs(mean_fx) * 1.3 and abs(mean_fy) > 0.3:
        mtype = "tilt_down" if mean_fy < 0 else "tilt_up"
    else:
        mtype = "handheld" if mean_mag > 1.5 else "slight_move"

    return mtype, round(mean_mag, 3), round(float(div), 3), round(float(mean_fx), 3), round(float(mean_fy), 3)


def analyze(video_path, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = detect_shots(video_path)
    print(f"  shots detected: {len(shots)}")

    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_sec = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps

    shots_data = []
    for i, (s, e) in enumerate(shots):
        dur = round(e - s, 2)
        samples = [s + 0.05, (s + e) / 2, e - 0.05]
        flows, prev_gray = [], None
        for t in samples:
            cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t) * 1000)
            ok, frame = cap.read()
            if not ok:
                continue
            gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (320, 180))
            if prev_gray is not None and prev_gray.shape == gray.shape:
                flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                mtype, mag, div, mfx, mfy = classify_flow(flow[..., 0], flow[..., 1])
                flows.append({"motion_type": mtype, "magnitude": mag,
                              "divergence": div, "dx": mfx, "dy": mfy})
            prev_gray = gray
        dom = Counter(f["motion_type"] for f in flows).most_common(1)[0][0] if flows else "unknown"
        shots_data.append({"shot": i, "start": round(s, 2), "end": round(e, 2),
                           "duration": dur, "flows": flows, "dominant_motion": dom})
    cap.release()

    n = len(shots_data)
    durs = [s["duration"] for s in shots_data]
    pacing = {
        "total_seconds": round(total_sec, 1),
        "shot_count": n,
        "shots_per_minute": round(n / (total_sec / 60.0), 1) if total_sec else 0,
        "avg_shot_duration": round(sum(durs) / n, 2) if n else 0,
        "min_shot": round(min(durs), 2) if n else 0,
        "max_shot": round(max(durs), 2) if n else 0,
    }
    motion_mix = dict(Counter(s["dominant_motion"] for s in shots_data))

    dna = {
        "source": str(video_path),
        "fps": round(fps, 2),
        "pacing": pacing,
        "motion_mix": motion_mix,
        "camera_language": {
            "is_static_heavy": motion_mix.get("static", 0) / max(1, n) > 0.5,
            "uses_zoom": sum(v for k, v in motion_mix.items() if "zoom" in k) > 0,
            "uses_pan": sum(v for k, v in motion_mix.items() if "pan" in k) > 0,
            "uses_tilt": sum(v for k, v in motion_mix.items() if "tilt" in k) > 0,
        },
        "shots": shots_data,
    }
    out = as_json(dna, out_dir / "motion_dna.json")
    print(f"  -> {out}")
    print(f"  pacing: {pacing['shots_per_minute']} shots/min, avg {pacing['avg_shot_duration']}s/shot")
    print(f"  motion mix: {motion_mix}")
    return dna


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("-o", "--out", default="motion_out")
    a = ap.parse_args()
    analyze(a.video, a.out)
