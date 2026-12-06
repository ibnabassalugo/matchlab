"""Bespoke canvas renderers for the ~10 niche-critical lemo-opuscar styles.

Each entry is (setup_js, render_js). render_js runs inside window.render(t) with
ctx (2d), GAS (palette array), p = t/dur in [0,1], W=1280, H=720.

This is the "true fidelity" layer on top of the recipe system: for the styles your
8 niches actually use, a hand-written renderer instead of the generic recipe look.
"""
import json

CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"


def _js(out_dir, pal, n, dur, setup, body, name):
    return f"""import {{ chromium }} from 'playwright-core';
const W=1280,H=720,N={n},DUR={dur};
const PAL={json.dumps(pal)};
const browser = await chromium.launch({{ executablePath: '{CHROME}', headless: true }});
const page = await browser.newPage({{ viewport: {{ width: W, height: H }} }});
await page.setContent(`<canvas id=c width=1280 height=720></canvas><script>
const ctx=document.getElementById('c').getContext('2d');
const GAS={json.dumps(pal)};
{setup}
window.render=(t)=>{{
  const p=t/{dur};
{body}
}};
window.render(0);
</script>`);
for (let i=0;i<N;i++){{
  const t=(i/(N-1))*DUR;
  await page.evaluate(tt=>window.render(tt), t);
  await page.screenshot({{ path: `{out_dir.as_posix()}/f_${{String(i).padStart(4,'0')}}.jpg`, type:'jpeg', quality:90 }});
}}
await browser.close();
console.log('{name}_OK');
"""


STYLES = {
    # ── CAR — exploded teardown ─────────────────────────────
    "teardown": (
        "function part(x,y,w,h,c){ctx.fillStyle=c;ctx.fillRect(x,y,w,h);ctx.strokeStyle='rgba(255,255,255,0.25)';ctx.strokeRect(x,y,w,h);}",
        """  ctx.fillStyle='#0e1116'; ctx.fillRect(0,0,1280,720);
  // exploded layers separating vertically
  const gap=p*70;
  part(440,240-gap*3,400,70,GAS[0]);
  part(440,330-gap*2,400,60,GAS[1]||'#5a8fd6');
  part(440,410-gap,400,50,GAS[2]||'#e06c4f');
  part(440,480,400,60,GAS[0]);
  // callout labels
  ctx.fillStyle='#f2f4f6'; ctx.font='20px monospace';
  ctx.fillText('HOUSING',880,250); ctx.fillText('PISTON',880,330); ctx.fillText('ROD',880,410); ctx.fillText('CRANK',880,480);
  ctx.strokeStyle='rgba(242,244,246,0.5)'; ctx.lineWidth=1;
  ctx.beginPath(); ctx.moveTo(845,247); ctx.lineTo(880,247); ctx.stroke();
  ctx.fillText('T=0.'+String(Math.floor(p*9)), 100, 100);
"""
    ),
    # ── TECH — circuit board ────────────────────────────────
    "circuit-board": (
        "",
        """  ctx.fillStyle='#0a1206'; ctx.fillRect(0,0,1280,720);
  ctx.strokeStyle='rgba(255,255,255,0.06)';
  for(let x=0;x<1280;x+=40){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,720);ctx.stroke();}
  for(let y=0;y<720;y+=40){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(1280,y);ctx.stroke();}
  const nodes=[[100,200],[400,150],[700,260],[1000,120],[400,520],[700,560],[1100,600]];
  // traces light up sequentially
  ctx.lineWidth=3; ctx.strokeStyle=GAS[0]||'#39d353';
  for(let i=1;i<nodes.length;i++){ const on=Math.max(0,Math.min(1,p*nodes.length-i+1));
    if(on>0){ ctx.globalAlpha=on; ctx.beginPath(); ctx.moveTo(nodes[i-1][0],nodes[i-1][1]); ctx.lineTo(nodes[i][0],nodes[i][1]); ctx.stroke(); } }
  ctx.globalAlpha=1;
  for(const [x,y] of nodes){ ctx.fillStyle=GAS[0]||'#39d353'; ctx.beginPath(); ctx.arc(x,y,8,0,7); ctx.fill();
    ctx.fillStyle='rgba(255,255,255,0.6)'; ctx.beginPath(); ctx.arc(x,y,3,0,7); ctx.fill(); }
  ctx.fillStyle='#9be8a8'; ctx.font='26px monospace'; ctx.fillText('SYS.LOGIC — TRACE '+Math.ceil(p*nodes.length)+'/'+nodes.length, 80, 660);
"""
    ),
    # ── SCIENCE — flat space explainer ──────────────────────
    "flat-space-explainer": (
        "",
        """  const g=ctx.createLinearGradient(0,0,0,720); g.addColorStop(0,'#0b1030'); g.addColorStop(1,'#050614');
  ctx.fillStyle=g; ctx.fillRect(0,0,1280,720);
  // stars
  for(let i=0;i<120;i++){ ctx.fillStyle='rgba(255,255,255,'+(0.2+0.6*Math.abs(Math.sin(i*13+t)))+')'; ctx.fillRect((i*173)%1280,(i*97)%720,2,2); }
  // orbit ring
  ctx.strokeStyle='rgba(255,255,255,0.2)'; ctx.lineWidth=2; ctx.beginPath(); ctx.ellipse(640,380,260,90,0,0,7); ctx.stroke();
  // planet
  const a=p*6.28; ctx.fillStyle=GAS[0]||'#4aa3ff';
  ctx.beginPath(); ctx.arc(640+Math.cos(a)*260,380+Math.sin(a)*90,46,0,7); ctx.fill();
  ctx.fillStyle=GAS[1]||'#ffd166'; ctx.beginPath(); ctx.arc(640,380,26,0,7); ctx.fill();
  ctx.fillStyle='#fff'; ctx.font='30px sans-serif'; ctx.fillText('WHAT IF',90,120);
"""
    ),
    # ── LUXURY — art deco ───────────────────────────────────
    "art-deco": (
        "",
        """  ctx.fillStyle='#0b0a08'; ctx.fillRect(0,0,1280,720);
  const gold=GAS[0]||'#d4af37';
  ctx.strokeStyle=gold; ctx.lineWidth=3;
  // radial sunburst
  for(let i=0;i<24;i++){ const a=i/24*6.28; ctx.globalAlpha=0.5;
    ctx.beginPath(); ctx.moveTo(640,340); ctx.lineTo(640+Math.cos(a)*700,340+Math.sin(a)*700); ctx.stroke(); }
  ctx.globalAlpha=1;
  // symmetric arch
  ctx.beginPath(); ctx.moveTo(340,540); ctx.lineTo(340,240); ctx.quadraticCurveTo(640,80,940,240); ctx.lineTo(940,540); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(400,540); ctx.lineTo(400,260); ctx.quadraticCurveTo(640,120,880,260); ctx.lineTo(880,540); ctx.stroke();
  ctx.fillStyle=gold; ctx.fillRect(620,540,40,100);
  ctx.font='60px serif'; ctx.fillText('AURA',560,640);
"""
    ),
    # ── MAFIA / TRUE CRIME — dark documentary ───────────────
    "dark-documentary": (
        "",
        """  ctx.fillStyle='#07080a'; ctx.fillRect(0,0,1280,720);
  // light shaft
  const lg=ctx.createLinearGradient(640,0,640,720); lg.addColorStop(0,'rgba(200,210,230,0.14)'); lg.addColorStop(1,'rgba(0,0,0,0)');
  ctx.fillStyle=lg; ctx.fillRect(400,0,480,720);
  // title card slides in
  ctx.fillStyle='#e8e6e0'; ctx.font='700 56px Georgia, serif';
  ctx.fillText('THE VANISHING', 90+ (1-Math.min(1,p*3))*60, 360);
  ctx.fillStyle='#9a958b'; ctx.font='22px Georgia, serif';
  ctx.fillText('1:55 AM  ·  APRIL 1, 2006', 92, 420);
  ctx.fillStyle='rgba(120,120,120,0.5)'; ctx.fillRect(90,440,Math.min(300,p*300),2);
  // film grain
  for(let i=0;i<600;i++){ ctx.fillStyle='rgba(255,255,255,'+(Math.random()*0.05)+')'; ctx.fillRect(Math.random()*1280,Math.random()*720,1.5,1.5); }
"""
    ),
    # ── TRUE CRIME — map explainer ──────────────────────────
    "map-explainer": (
        "",
        """  ctx.fillStyle='#0c1116'; ctx.fillRect(0,0,1280,720);
  ctx.strokeStyle='rgba(255,255,255,0.07)';
  for(let x=0;x<1280;x+=64){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,720);ctx.stroke();}
  for(let y=0;y<720;y+=64){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(1280,y);ctx.stroke();}
  // route
  const pts=[[200,560],[420,440],[620,380],[860,240]];
  ctx.strokeStyle=GAS[0]||'#e05d4f'; ctx.lineWidth=4; ctx.setLineDash([8,6]);
  ctx.beginPath(); ctx.moveTo(pts[0][0],pts[0][1]);
  const k=Math.min(pts.length-1, p*pts.length);
  for(let i=1;i<=Math.floor(k);i++){ ctx.lineTo(pts[i][0],pts[i][1]); }
  ctx.stroke(); ctx.setLineDash([]);
  // pin drops at end
  const [px,py]=pts[Math.min(pts.length-1,Math.floor(p*pts.length))];
  ctx.fillStyle=GAS[1]||'#fff'; ctx.beginPath(); ctx.arc(px,py-20,12,0,7); ctx.fill();
  ctx.fillStyle=GAS[0]||'#e05d4f'; ctx.beginPath(); ctx.moveTo(px,py); ctx.lineTo(px-16,py-22); ctx.lineTo(px+16,py-22); ctx.fill();
  ctx.fillStyle='#cfd8e3'; ctx.font='22px monospace'; ctx.fillText('COLUMBUS, OH — UGLY TUNA',90,660);
"""
    ),
    # ── FINANCE — dataviz ───────────────────────────────────
    "dataviz": (
        "",
        """  ctx.fillStyle='#0e1016'; ctx.fillRect(0,0,1280,720);
  ctx.strokeStyle='rgba(255,255,255,0.08)';
  for(let y=120;y<600;y+=80){ctx.beginPath();ctx.moveTo(120,y);ctx.lineTo(1160,y);ctx.stroke();}
  const bars=[180,300,220,420,360,520,470];
  bars.forEach((h,i)=>{ const x=160+i*140; const bh=h*Math.min(1,p*1.2);
    ctx.fillStyle=i%2? (GAS[1]||'#4aa3ff') : (GAS[0]||'#39d353');
    ctx.fillRect(x,560-bh,80,bh); });
  ctx.fillStyle='#fff'; ctx.font='700 48px sans-serif'; ctx.fillText('$1.4B', 980, 200);
  ctx.fillStyle='#8a93a5'; ctx.font='20px sans-serif'; ctx.fillText('REVENUE GROWTH', 160, 640);
"""
    ),
    # ── GENERAL — stick explainer ───────────────────────────
    "stick-explainer": (
        "",
        """  ctx.fillStyle='#ffffff'; ctx.fillRect(0,0,1280,720);
  const ink='#23262c';
  ctx.strokeStyle=ink; ctx.lineWidth=4; ctx.lineCap='round';
  // hand-drawn stick figure
  const jx=Math.sin(t*6)*2, jy=Math.cos(t*5)*2;
  ctx.beginPath(); ctx.arc(640+jx,300+jy,30,0,7); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(640+jx,330+jy); ctx.lineTo(640+jx,460+jy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(640+jx,360+jy); ctx.lineTo(580+jx,400+jy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(640+jx,360+jy); ctx.lineTo(700+jx,400+jy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(640+jx,460+jy); ctx.lineTo(590+jx,560+jy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(640+jx,460+jy); ctx.lineTo(690+jx,560+jy); ctx.stroke();
  // sketchy arrow + text
  ctx.fillStyle=ink; ctx.font='600 44px sans-serif'; ctx.fillText('HOW IT WORKS', 480, 120);
  ctx.strokeStyle=ink; ctx.beginPath(); ctx.moveTo(760,620); ctx.lineTo(900,620); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(900,620); ctx.lineTo(880,605); ctx.moveTo(900,620); ctx.lineTo(880,635); ctx.stroke();
"""
    ),
    # ── MAFIA — halftone dossier ────────────────────────────
    "halftone-dossier": (
        "",
        """  ctx.fillStyle='#1a1512'; ctx.fillRect(0,0,1280,720);
  // newsprint halftone dots
  for(let y=0;y<720;y+=14){ for(let x=0;x<1280;x+=14){
    ctx.fillStyle='rgba(0,0,0,'+(0.25+0.3*Math.sin(x*0.5+t)*Math.cos(y*0.5+t))+')';
    ctx.beginPath(); ctx.arc(x,y,3,0,7); ctx.fill(); }}
  // dossier frame (mugshot style)
  ctx.strokeStyle='#e8e0d0'; ctx.lineWidth=3; ctx.strokeRect(420,140,440,420);
  ctx.fillStyle='#e8e0d0'; ctx.font='24px monospace'; ctx.fillText('CASE FILE 0117', 440, 190);
  ctx.fillStyle='#b3a892'; ctx.font='20px monospace'; ctx.fillText('SUBJECT: UNKNOWN', 440, 230);
  ctx.fillStyle='#e8e0d0'; ctx.font='60px monospace'; ctx.fillText('REDACTED', 440, 380);
  ctx.fillStyle='#b3a892'; ctx.font='18px monospace'; ctx.fillText('CONFIDENTIAL — DO NOT DISTRIBUTE', 440, 520);
"""
    ),
    # ── blameitonjorge-style: black + white line-art + photo frame ─
    "noir-lineart": (
        "",
        """  ctx.fillStyle='#000'; ctx.fillRect(0,0,1280,720);
  ctx.strokeStyle='rgba(255,255,255,0.9)'; ctx.lineWidth=3;
  // bar counter + stools (white line art)
  ctx.beginPath(); ctx.moveTo(80,560); ctx.lineTo(900,560); ctx.stroke();
  for(let i=0;i<6;i++){{ const x=180+i*130; ctx.beginPath(); ctx.moveTo(x,560); ctx.lineTo(x,480); ctx.stroke(); ctx.beginPath(); ctx.arc(x,468,12,0,7); ctx.stroke(); }}
  // doorway
  ctx.beginPath(); ctx.moveTo(950,560); ctx.lineTo(950,200); ctx.lineTo(1200,200); ctx.lineTo(1200,560); ctx.stroke();
  // composited photo frame + timestamp
  ctx.strokeRect(300,110,300,360); ctx.fillStyle='rgba(255,255,255,0.07)'; ctx.fillRect(300,110,300,360);
  ctx.fillStyle='#fff'; ctx.font='18px monospace'; ctx.fillText('CCTV 1:55 AM', 310, 500);
  // name label + arrow
  ctx.strokeStyle='#fff'; ctx.beginPath(); ctx.moveTo(640,300); ctx.lineTo(760,300); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(760,300); ctx.lineTo(740,290); ctx.moveTo(760,300); ctx.lineTo(740,310); ctx.stroke();
  ctx.fillStyle='#fff'; ctx.font='26px sans-serif'; ctx.fillText('BRIAN SHAFFER', 770, 310);
  // CRT scanlines + vignette
  ctx.fillStyle='rgba(0,0,0,0.12)'; for(let y=0;y<720;y+=4){{ ctx.fillRect(0,y,1280,1); }}
  const g=ctx.createRadialGradient(640,360,200,640,360,700); g.addColorStop(0,'rgba(0,0,0,0)'); g.addColorStop(1,'rgba(0,0,0,0.5)'); ctx.fillStyle=g; ctx.fillRect(0,0,1280,720);
"""
    ),
    # ── profile card (blue info text + arrow to photo) ──────
    "profile-card": (
        "",
        """  ctx.fillStyle='#000'; ctx.fillRect(0,0,1280,720);
  ctx.strokeStyle='rgba(255,255,255,0.6)'; ctx.lineWidth=2; ctx.strokeRect(200,120,880,440);
  ctx.strokeRect(230,160,280,320); ctx.fillStyle='rgba(255,255,255,0.06)'; ctx.fillRect(230,160,280,320);
  ctx.fillStyle='#8fb8ff'; ctx.font='700 40px sans-serif'; ctx.fillText('BRIAN SHAFFER', 570, 210);
  ctx.fillStyle='#fff'; ctx.font='26px sans-serif';
  const lines=['AGE 27','HEIGHT 6\\'2"','WEIGHT 165 LBS','HAIR BROWN','LAST SEEN APRIL 1, 2006'];
  lines.forEach((l,i)=>ctx.fillText(l, 570, 270+i*48));
  ctx.strokeStyle='#fff'; ctx.lineWidth=3; ctx.beginPath(); ctx.moveTo(510,220); ctx.lineTo(480,200); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(480,200); ctx.lineTo(470,215); ctx.moveTo(480,200); ctx.lineTo(495,205); ctx.stroke();
  ctx.fillStyle='rgba(255,255,255,0.5)'; ctx.font='18px monospace'; ctx.fillText('UGLY TUNA SALOONA', 230, 510);
"""
    ),
}


def get(slug):
    return STYLES.get(slug)
