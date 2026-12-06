"""RenderStudio — the pi-native RENDER step. Turns render_spec.json into real video.

Three engines, NO AI video model:
  1. code     — STYLE-AWARE render via headless Chrome (Canvas). Loads a lemo-opuscar
                STYLE.md (exact palette/fps/camera) and draws it in code.
  2. blender  — 3D scenes via Blender (EEVEE) -> frames -> ffmpeg
  3. footage  — REAL clips (CCTV/news/911 for true crime) -> trimmed -> ffmpeg

Usage:
    python render_studio.py --spec run/render_spec.json --engine code --style neon-tubes --out out.mp4
"""
import argparse
import json
import subprocess
from pathlib import Path

from load_style import load_style
from bespoke import STYLES as BESPOKE_STYLES, _js as bespoke_js

HERE = Path(__file__).resolve().parent
RENDER_WS = HERE / "render"                       # has node_modules/playwright-core + three
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def run(cmd, cwd=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("  !!", " ".join(cmd)[:200])
        print("  !!", (r.stderr or r.stdout)[-500:])
    return r


def _short_label(text, max_len=28):
    text = (text or "").strip().lstrip("#").strip()
    return text[:max_len] if text else "Scene"


# ═══════════════════════════════════════════════════════════════
# ENGINE 1 — CODE (style-aware, headless Chrome)
# ═══════════════════════════════════════════════════════════════

def _neon_js(out_dir, pal, n, dur):
    """Neon Tubes style: glowing bent-glass tubes, halo, wet street, frame-switched figure."""
    return f"""
import {{ chromium }} from 'playwright-core';
const W=1280, H=720, N={n}, DUR={dur};
const PAL={json.dumps(pal)};
const browser = await chromium.launch({{ executablePath: '{CHROME}', headless: true }});
const page = await browser.newPage({{ viewport: {{ width: W, height: H }} }});
await page.setContent(`<canvas id=c width=1280 height=720></canvas><script>
const ctx=document.getElementById('c').getContext('2d');
const GAS={json.dumps(pal)};
function tube(x1,y1,x2,y2,c,w){{
  ctx.save(); ctx.lineCap='round';
  ctx.strokeStyle=c; ctx.lineWidth=w*3.2; ctx.globalAlpha=0.28;
  ctx.beginPath(); ctx.moveTo(x1,y1); ctx.lineTo(x2,y2); ctx.stroke();
  ctx.globalAlpha=1; ctx.lineWidth=w; ctx.stroke();
  ctx.strokeStyle='rgba(255,255,255,0.85)'; ctx.lineWidth=Math.max(1,w*0.22); ctx.stroke();
  ctx.restore();
}}
function figure(pose,cx,cy,c){{
  tube(cx-18,cy-62,cx+18,cy-62,c,6);
  if(pose===0){{ tube(cx,cy-44,cx,cy+38,c,8); tube(cx,cy+8,cx-44,cy+58,c,8); tube(cx,cy+8,cx+44,cy+58,c,8); }}
  else if(pose===1){{ tube(cx,cy-44,cx,cy+38,c,8); tube(cx,cy-22,cx-52,cy-42,c,8); tube(cx,cy-22,cx+52,cy-42,c,8); }}
  else {{ tube(cx,cy-44,cx,cy+30,c,8); tube(cx,cy+8,cx-50,cy+18,c,8); tube(cx,cy+8,cx+50,cy+18,c,8); }}
}}
window.render=(t)=>{{
  const g=ctx.createLinearGradient(0,0,0,720); g.addColorStop(0,'#0a1626'); g.addColorStop(1,'#050a14');
  ctx.fillStyle=g; ctx.fillRect(0,0,1280,720);
  // rain
  ctx.strokeStyle='rgba(180,200,220,0.10)'; ctx.lineWidth=1;
  for(let i=0;i<60;i++){{ const x=(i*97+t*40)%1280, y=(i*131+t*220)%720; ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(x-2,y+14); ctx.stroke(); }}
  // sign "OPEN" as bent tubes (strike shimmer)
  const flick=(Math.sin(t*Math.PI*4)>0.92)?0.35:1;
  ctx.globalAlpha=flick;
  tube(120,180,340,180,GAS[0],14); tube(120,180,120,300,GAS[0],14); tube(120,300,340,300,GAS[0],14);
  tube(400,180,400,300,GAS[1],14); tube(400,240,500,240,GAS[1],14);
  tube(560,180,700,300,GAS[3],14); tube(700,180,560,300,GAS[3],14);
  ctx.globalAlpha=1;
  // frame-switched tube figure
  figure(Math.floor(t*2)%3, 640, 380, GAS[2]);
  // wet street reflection
  ctx.save(); ctx.translate(0,720); ctx.scale(1,-1); ctx.globalAlpha=0.12;
  tube(120,60,340,60,GAS[0],10); tube(400,60,400,180,GAS[1],10); tube(560,60,700,180,GAS[3],10);
  ctx.restore();
}};
window.render(0);
</script>`);
for (let i=0;i<N;i++){{
  const t=(i/(N-1))*DUR;
  await page.evaluate(tt=>window.render(tt), t);
  await page.screenshot({{ path: `{out_dir.as_posix()}/f_${{String(i).padStart(4,'0')}}.jpg`, type:'jpeg', quality:90 }});
}}
await browser.close();
console.log('NEON_OK');
"""


def _recipe_js(out_dir, pal, n, dur, label, cam, background, effects):
    """Recipe-driven render: applies a style's palette + effects (glow/grain/scanline/
    vignette/hand-drawn) so each of the 100 styles looks distinct."""
    bgmap = {"dark": "#0b0e14", "light": "#f5f5f3", "paper": "#efe5d2"}
    bg = bgmap.get(background, "#0b0e14")
    accent = pal[0] if pal else "#FF5A1F"
    accent2 = pal[1] if len(pal) > 1 else accent
    ink = "#16181d" if background in ("light", "paper") else "#f5f6f8"
    has_glow = "glow" in effects
    has_grain = "grain" in effects
    has_scan = "scanline" in effects
    has_vig = "vignette" in effects
    has_hd = "hand-drawn" in effects
    return f"""
import {{ chromium }} from 'playwright-core';
const W=1280, H=720, N={n}, DUR={dur};
const browser = await chromium.launch({{ executablePath: '{CHROME}', headless: true }});
const page = await browser.newPage({{ viewport: {{ width: W, height: H }} }});
await page.setContent(`<canvas id=c width=1280 height=720></canvas><script>
const ctx=document.getElementById('c').getContext('2d');
const BG='{bg}', A1='{accent}', A2='{accent2}', INK='{ink}', LABEL={json.dumps(label)};
const GLOW={str(has_glow).lower()}, GRAIN={str(has_grain).lower()}, SCAN={str(has_scan).lower()}, VIG={str(has_vig).lower()}, HD={str(has_hd).lower()};
window.render=(t)=>{{
  const p=t/{dur};
  ctx.fillStyle=BG; ctx.fillRect(0,0,1280,720);
  const jx=HD?Math.sin(t*7)*3:0, jy=HD?Math.cos(t*5)*2:0;
  if(GLOW){{ ctx.shadowColor=A1; ctx.shadowBlur=24; }}
  ctx.fillStyle=A1; ctx.fillRect(0, 446, 1280*Math.min(1,p*1.4), 6);
  ctx.fillStyle=INK; ctx.font='700 65px sans-serif';
  ctx.fillText(LABEL, 102+(1-Math.min(1,p*2))*40+jx, 360+jy);
  ctx.fillStyle=A2; ctx.font='24px sans-serif';
  ctx.fillText('{cam}', 102+jx, 648+jy);
  if(GLOW){{ ctx.shadowBlur=0; }}
  if(GRAIN){{ for(let i=0;i<800;i++){{ ctx.fillStyle='rgba(255,255,255,'+(Math.random()*0.04)+')'; ctx.fillRect(Math.random()*1280,Math.random()*720,1.5,1.5); }} }}
  if(SCAN){{ ctx.fillStyle='rgba(0,0,0,0.10)'; for(let y=0;y<720;y+=4){{ ctx.fillRect(0,y,1280,1); }} }}
  if(VIG){{ const g=ctx.createRadialGradient(640,360,240,640,360,760); g.addColorStop(0,'rgba(0,0,0,0)'); g.addColorStop(1,'rgba(0,0,0,0.35)'); ctx.fillStyle=g; ctx.fillRect(0,0,1280,720); }}
}};
window.render(0);
</script>`);
for (let i=0;i<N;i++){{
  const t=(i/(N-1))*DUR;
  await page.evaluate(tt=>window.render(tt), t);
  await page.screenshot({{ path: `{out_dir.as_posix()}/f_${{String(i).padStart(4,'0')}}.jpg`, type:'jpeg', quality:90 }});
}}
await browser.close();
console.log('KINETIC_OK');
"""


def render_code_shot(shot, out_dir, fps=24, style=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = float(shot.get("duration_sec", 4))
    n = max(1, int(dur * fps))
    label = _short_label(shot.get("text") or shot.get("prompt"))
    cam = shot.get("camera_instruction", "locked camera")

    bg = style.get("background", "dark") if style else "dark"
    fx = style.get("effects", []) if style else []
    if style:
        pal = style.get("palette") or shot.get("palette") or ["#131623", "#FF5A1F"]
        fps = style.get("fps", fps)
        n = max(1, int(dur * fps))
        slug = style.get("slug")
        if slug in BESPOKE_STYLES:
            setup, body = BESPOKE_STYLES[slug]
            js_body = bespoke_js(out_dir, pal, n, dur, setup, body, slug)
        elif slug == "neon-tubes":
            js_body = _neon_js(out_dir, pal, n, dur)
        else:
            js_body = _recipe_js(out_dir, pal, n, dur, label, cam, bg, fx)
    else:
        pal = shot.get("palette") or ["#131623", "#FF5A1F"]
        js_body = _recipe_js(out_dir, pal, n, dur, label, cam, bg, fx)

    js = RENDER_WS / "_shot_render.mjs"
    js.write_text(js_body, encoding="utf-8")
    run(["node", "_shot_render.mjs"], cwd=str(RENDER_WS))
    js.unlink(missing_ok=True)
    return sorted(out_dir.glob("f_*.jpg"))


# ═══════════════════════════════════════════════════════════════
# ENGINE 2 — BLENDER (3D)
# ═══════════════════════════════════════════════════════════════

def render_blender_shot(shot, out_dir, fps=24):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = float(shot.get("duration_sec", 4))
    n = max(1, int(dur * fps))
    motion = shot.get("motion", "static")
    py = out_dir / "_scene.py"
    py.write_text(f"""
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_torus_add(major_radius=1.2, minor_radius=0.4, location=(0,0,0))
mat = bpy.data.materials.new('m'); mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (1.0,0.35,0.12,1.0)
bpy.context.object.data.materials.append(mat)
bpy.ops.object.light_add(type='SUN', location=(5,5,5))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam)
bpy.context.collection.objects.link(co); co.location=(0,-4,1.5); co.rotation_euler=(1.35,0,0)
bpy.context.scene.camera = co
bpy.context.scene.render.engine='BLENDER_EEVEE'
bpy.context.scene.render.resolution_x=1280; bpy.context.scene.render.resolution_y=720
bpy.context.scene.render.fps={fps}
bpy.context.scene.frame_start=0; bpy.context.scene.frame_end={n-1}
for f in range(0,{n}):
    t=f/max(1,{n-1})
    if '{motion}'.startswith('zoom'): co.location.z = 1.5 + (0.8 if 'in' in '{motion}' else -0.5)*t
    elif '{motion}'.startswith('pan'): co.rotation_euler.z = (0.2 if 'right' in '{motion}' else -0.2)*t
    else: co.rotation_euler.z = math.sin(t*2)*0.08
    co.keyframe_insert(data_path='location'); co.keyframe_insert(data_path='rotation_euler')
    bpy.context.scene.frame_set(f)
bpy.context.scene.render.filepath = '{out_dir.as_posix()}/f_'
bpy.context.scene.render.image_settings.file_format='JPEG'
bpy.ops.render.render(animation=True)
print('BLENDER_SHOT_OK')
""", encoding="utf-8")
    run([BLENDER, "-b", "--python", str(py)], check=True)
    py.unlink(missing_ok=True)
    return sorted(out_dir.glob("f_*.jpg"))


# ═══════════════════════════════════════════════════════════════
# ENGINE 3 — FOOTAGE (real clips)
# ═══════════════════════════════════════════════════════════════

def render_footage_shot(clip, out_dir, dur, fps=24):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{Path(clip).stem}.mp4"
    run(["ffmpeg", "-y", "-i", str(clip), "-t", str(dur), "-r", str(fps),
         "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
         "-c:v", "libx264", "-preset", "fast", "-an", str(out)], check=True)
    return out


# ═══════════════════════════════════════════════════════════════
# ASSEMBLY
# ═══════════════════════════════════════════════════════════════

def assemble(frame_dirs, out_mp4, fps=24):
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    segments = []
    for d in frame_dirs:
        d = Path(d)
        frames = sorted(d.glob("f_*.jpg"))
        if not frames:
            continue
        seg = d / "seg.mp4"
        run(["ffmpeg", "-y", "-framerate", str(fps), "-i", str(d / "f_%04d.jpg"),
             "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", str(seg)], check=True)
        segments.append(seg)
    if not segments:
        print("  no frames to assemble")
        return None
    if len(segments) == 1:
        import shutil
        shutil.copy(segments[0], out_mp4)
    else:
        concat = out_mp4.parent / "concat.txt"
        concat.write_text("".join(f"file '{s.as_posix()}'\n" for s in segments), encoding="utf-8")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
             "-c", "copy", str(out_mp4)], check=True)
    print(f"  -> {out_mp4}")
    return out_mp4


def main():
    ap = argparse.ArgumentParser(description="RenderStudio: code / blender / footage render")
    ap.add_argument("--spec", required=True, help="render_spec.json")
    ap.add_argument("--out", default="out.mp4")
    ap.add_argument("--engine", default="code", choices=["code", "blender", "footage"])
    ap.add_argument("--style", default=None, help="lemo-opuscar style slug (e.g. neon-tubes)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--dur", type=float, default=4.0, help="seconds per shot")
    a = ap.parse_args()

    spec = load_json(a.spec)
    shots = spec.get("shots", [])
    palette = spec.get("palette", ["#131623", "#FF5A1F"])
    if not shots:
        shots = [{"prompt": "Sample scene", "duration_sec": a.dur, "motion": "static"}]

    style = load_style(a.style) if a.style else None
    if a.style and a.style in BESPOKE_STYLES:
        # custom bespoke renderer (built-in, not a lemo-opuscar style)
        style = {"slug": a.style, "palette": ["#ffffff", "#8fb8ff"],
                 "fps": 30, "background": "dark", "effects": []}
    if a.style and not style:
        print(f"!! unknown style '{a.style}' — continuing with defaults")
    if style:
        # merge background + effects from the recipe registry
        try:
            recipes = json.loads(Path(r"C:/Users/ALUGO/Desktop/OYA NA/FILM_STUDIO/style_recipes.json").read_text(encoding="utf-8"))
            for r in recipes:
                if r.get("slug") == a.style:
                    style["background"] = r.get("background", "dark")
                    style["effects"] = r.get("effects", [])
                    break
        except Exception:
            pass

    frame_dirs = []
    for i, shot in enumerate(shots[:6]):
        shot.setdefault("palette", palette)
        shot.setdefault("duration_sec", a.dur)
        shot.setdefault("text", _short_label(shot.get("prompt")))
        d = Path(a.out).parent / f"_shot_{i:02d}"
        print(f"[{i+1}/{len(shots[:6])}] {a.engine}: '{_short_label(shot.get('text'))}'")
        if a.engine == "blender":
            render_blender_shot(shot, d, a.fps)
        elif a.engine == "footage":
            clip = shot.get("clip")
            if not clip:
                print("  (no 'clip' field, skipping)")
                continue
            render_footage_shot(clip, d, shot["duration_sec"], a.fps)
            frame_dirs.append(d)
            continue
        else:
            render_code_shot(shot, d, a.fps, style=style)
        frame_dirs.append(d)

    assemble(frame_dirs, a.out, a.fps if not style else style.get("fps", a.fps) if style else a.fps)


if __name__ == "__main__":
    main()
