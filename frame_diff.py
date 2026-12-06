"""Compare a render against a reference. Measures how close the LOOK is, per shot.

Usage:
    python frame_diff.py reference.mp4 render.mp4 -o diff_out/      # video vs video
    python frame_diff.py reference.jpg render.jpg -o diff_out/      # image vs image

Metrics: SSIM, HSV histogram correlation, chi-square, brightness/saturation/contrast delta.
Score ~ 0..1. PASS >= 0.7, WARN >= 0.5, else FAIL.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import cv2
from skimage.metrics import structural_similarity as ssim
from common import detect_shots, extract_keyframes, load_bgr, color_stats, as_json


def compare_images(ref_bgr, ren_bgr):
    if ref_bgr.shape[:2] != ren_bgr.shape[:2]:
        ren_bgr = cv2.resize(ren_bgr, (ref_bgr.shape[1], ref_bgr.shape[0]))

    s = float(ssim(cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY),
                   cv2.cvtColor(ren_bgr, cv2.COLOR_BGR2GRAY), data_range=255))

    def hist(img):
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        return cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])

    ha, hb = hist(ref_bgr), hist(ren_bgr)
    corr = float(cv2.compareHist(ha, hb, cv2.HISTCMP_CORREL))
    chi = float(cv2.compareHist(ha, hb, cv2.HISTCMP_CHISQR))
    ca, cb = color_stats(ref_bgr), color_stats(ren_bgr)

    d = {
        "ssim": round(s, 4),
        "hist_correlation": round(corr, 4),
        "hist_chisqr": round(chi, 2),
        "brightness_delta": round(cb["brightness"] - ca["brightness"], 1),
        "saturation_delta": round(cb["saturation"] - ca["saturation"], 1),
        "contrast_delta": round(cb["contrast"] - ca["contrast"], 1),
    }
    score = 0.5 * s + 0.5 * max(0.0, corr)
    d["score"] = round(score, 4)
    d["verdict"] = "PASS" if score >= 0.7 and s >= 0.5 else ("WARN" if score >= 0.5 else "FAIL")
    return d


def compare_videos(ref, ren, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = detect_shots(ref)
    kf = extract_keyframes(ref, shots, out_dir / "ref_keyframes")
    ren_cap = cv2.VideoCapture(str(ren))
    ren_fps = ren_cap.get(cv2.CAP_PROP_FPS) or 30.0

    results = []
    for i, path, t in kf:
        ref_bgr = load_bgr(path)
        ren_cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, ren_bgr = ren_cap.read()
        if not ok:
            ren_cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * ren_fps))
            ok, ren_bgr = ren_cap.read()
        if not ok:
            results.append({"shot": i, "time_sec": t, "error": "no render frame at this time"})
            continue
        d = compare_images(ref_bgr, ren_bgr)
        d["shot"], d["time_sec"] = i, t
        results.append(d)
    ren_cap.release()

    scores = [r["score"] for r in results if "score" in r]
    summary = {
        "reference": str(ref), "render": str(ren),
        "shots_compared": len(scores),
        "avg_score": round(sum(scores) / len(scores), 4) if scores else None,
        "pass": sum(1 for r in results if r.get("verdict") == "PASS"),
        "warn": sum(1 for r in results if r.get("verdict") == "WARN"),
        "fail": sum(1 for r in results if r.get("verdict") == "FAIL"),
    }
    report = {"summary": summary, "shots": results}
    as_json(report, out_dir / "frame_diff.json")
    print(json.dumps(summary, indent=2))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("reference")
    ap.add_argument("render")
    ap.add_argument("-o", "--out", default="diff_out")
    a = ap.parse_args()
    ref, ren = Path(a.reference), Path(a.render)
    video_exts = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
    if ref.suffix.lower() in video_exts and ren.suffix.lower() in video_exts:
        compare_videos(ref, ren, a.out)
    else:
        d = compare_images(load_bgr(ref), load_bgr(ren))
        print(json.dumps(d, indent=2))
        as_json({"summary": d, "shots": [d]}, Path(a.out) / "frame_diff.json")
