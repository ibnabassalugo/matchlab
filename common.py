"""Shared utilities for MatchLab (style lock / motion DNA / frame diff / character lock)."""
import json
from pathlib import Path
import numpy as np
import cv2


def detect_shots(video_path):
    """Return list of (start_sec, end_sec) shots. PySceneDetect first, cv2 fallback."""
    try:
        from scenedetect import detect, ContentDetector
        scenes = detect(str(video_path), ContentDetector(threshold=27.0))
        out = []
        for s in scenes:
            if hasattr(s, "get_timecodes"):
                tc = s.get_timecodes()
                a, b = tc[0], tc[1]
            else:
                a, b = s[0], s[1]
            out.append((_sec(a), _sec(b)))
        if out:
            return out
    except Exception as e:
        print(f"  [shot detect fallback] {e}")
    return _cv2_shot_detect(video_path)


def _sec(tc):
    try:
        return float(tc.seconds)
    except Exception:
        try:
            return float(tc.get_seconds())
        except Exception:
            return float(tc)


def _cv2_shot_detect(video_path, min_sec=1.0, diff_thresh=0.35):
    """Histogram-diff shot detection (no PySceneDetect)."""
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    shots, start, prev_hist, idx = [], 0.0, None, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = idx / fps
        small = cv2.resize(frame, (160, 90))
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256]).flatten()
        hist = hist / (hist.sum() + 1e-9)
        if prev_hist is not None:
            d = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA)
            if d > diff_thresh and (t - start) >= min_sec:
                shots.append((start, t))
                start = t
        prev_hist = hist
        idx += 1
    cap.release()
    if start < (idx / fps - 0.1):
        shots.append((start, idx / fps))
    return shots


def extract_keyframes(video_path, shots, out_dir):
    """Extract mid-shot keyframes -> list of (shot_index, path, time_sec)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    keyframes = []
    for i, (s, e) in enumerate(shots):
        mid = (s + e) / 2.0
        cap.set(cv2.CAP_PROP_POS_MSEC, mid * 1000)
        ok, frame = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(mid * fps))
            ok, frame = cap.read()
        if not ok:
            continue
        path = out_dir / f"keyframe_{i:03d}.jpg"
        cv2.imwrite(str(path), frame)
        keyframes.append((i, str(path), round(mid, 2)))
    cap.release()
    return keyframes


def load_bgr(path):
    return cv2.imread(str(path))


def dominant_colors(bgr, k=6):
    """K-means dominant colors (BGR) -> list of {hex, rgb, pct}."""
    img = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).reshape(-1, 3).astype(np.float32)
    if len(img) > 20000:
        idx = np.random.default_rng(0).choice(len(img), 20000, replace=False)
        img = img[idx]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(img, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    centers = centers.astype(int)
    counts = np.bincount(labels.flatten(), minlength=k)
    order = np.argsort(-counts)
    out = []
    for o in order:
        r, g, b = (int(x) for x in centers[o])
        out.append({"hex": f"#{r:02X}{g:02X}{b:02X}", "rgb": [r, g, b],
                    "pct": round(float(counts[o]) / max(1, len(labels)) * 100, 1)})
    return out


def color_stats(bgr):
    """Brightness (V), saturation (S), contrast (std V), hue mean."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    v, s = hsv[:, :, 2], hsv[:, :, 1]
    return {
        "brightness": round(float(v.mean()), 1),
        "saturation": round(float(s.mean()), 1),
        "contrast": round(float(v.std()), 1),
        "hue_mean": round(float(hsv[:, :, 0].mean()), 1),
    }


def graininess(bgr):
    """Texture/grain estimate via Laplacian variance."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)


def as_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
