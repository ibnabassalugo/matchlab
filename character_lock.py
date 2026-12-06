"""Extract recurring characters (faces) + their skin/hair palette from a reference.

This is the "consistency" half of matching: for story/AI-video references with a
recurring protagonist, it saves face crops + their color DNA so your generator can
reproduce the SAME person instead of a different one every shot.

Usage:
    python character_lock.py ref.mp4 -o char_out/
"""
import argparse
from pathlib import Path
import cv2
from common import detect_shots, extract_keyframes, load_bgr, dominant_colors, as_json


def detect_faces(bgr):
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return cascade.detectMultiScale(gray, 1.1, 5, minSize=(40, 40))


def analyze(video_path, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = detect_shots(video_path)
    kf = extract_keyframes(video_path, shots, out_dir / "keyframes")

    characters = []
    for i, path, t in kf:
        bgr = load_bgr(path)
        if bgr is None:
            continue
        for j, (x, y, w, h) in enumerate(detect_faces(bgr)):
            crop = bgr[y:y + h, x:x + w]
            hair = crop[:max(1, h // 3), :, :]
            skin = crop[h // 3:max(h // 3 + 1, h), :, :]
            crop_path = out_dir / f"face_{i:03d}_{j}.jpg"
            cv2.imwrite(str(crop_path), crop)
            characters.append({
                "shot": i, "time_sec": t, "crop": str(crop_path),
                "face_bbox": [int(x), int(y), int(w), int(h)],
                "skin_palette": dominant_colors(skin, k=3),
                "hair_palette": dominant_colors(hair, k=3),
            })

    out = as_json({"source": str(video_path), "faces_found": len(characters),
                   "characters": characters}, out_dir / "character_dna.json")
    print(f"  -> {out}  ({len(characters)} face crops in {out_dir})")
    return characters


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("-o", "--out", default="char_out")
    a = ap.parse_args()
    analyze(a.video, a.out)
