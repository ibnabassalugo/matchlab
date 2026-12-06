"""Extract the LOOK (style DNA) of a reference video: palette, color, composition, grain.

Usage:
    python style_lock.py ref.mp4 -o style_out/
"""
import argparse
from pathlib import Path
from common import (detect_shots, extract_keyframes, load_bgr,
                    dominant_colors, color_stats, graininess, as_json)


def analyze(video_path, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = detect_shots(video_path)
    print(f"  shots detected: {len(shots)}")
    kf = extract_keyframes(video_path, shots, out_dir / "keyframes")
    print(f"  keyframes extracted: {len(kf)}")

    frames, global_counts = [], {}
    for i, path, t in kf:
        bgr = load_bgr(path)
        if bgr is None:
            continue
        h, w = bgr.shape[:2]
        pal = dominant_colors(bgr, k=6)
        for c in pal:
            global_counts[c["hex"]] = global_counts.get(c["hex"], 0) + c["pct"]
        frames.append({
            "shot": i, "time_sec": t, "path": path,
            "width": w, "height": h, "aspect": round(w / h, 4),
            "palette": pal,
            "color": color_stats(bgr),
            "grain": graininess(bgr),
        })

    # average per-frame presence, then re-normalize top 10 to sum to 100%
    avg = sorted(((h, c / max(1, len(frames))) for h, c in global_counts.items()),
                 key=lambda x: -x[1])[:10]
    top_total = sum(v for _, v in avg) or 1
    global_palette = [{"hex": h, "pct": round(v / top_total * 100, 1)} for h, v in avg]

    dna = {
        "source": str(video_path),
        "resolution": {"width": frames[0]["width"], "height": frames[0]["height"]} if frames else None,
        "aspect_ratio": frames[0]["aspect"] if frames else None,
        "shot_count": len(shots),
        "global_palette": global_palette,
        "color_ranges": {
            "brightness": _agg_color(frames, "brightness"),
            "saturation": _agg_color(frames, "saturation"),
            "contrast": _agg_color(frames, "contrast"),
        },
        "grain_range": {"min": min(f["grain"] for f in frames),
                        "max": max(f["grain"] for f in frames),
                        "avg": round(sum(f["grain"] for f in frames) / len(frames), 1)} if frames else None,
        "shots": frames,
    }
    out = as_json(dna, out_dir / "style_dna.json")
    print(f"  -> {out}")
    return dna


def _agg_color(frames, key):
    vals = [f["color"][key] for f in frames]
    return {"min": min(vals), "max": max(vals),
            "avg": round(sum(vals) / len(vals), 1)} if vals else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("-o", "--out", default="style_out")
    a = ap.parse_args()
    analyze(a.video, a.out)
