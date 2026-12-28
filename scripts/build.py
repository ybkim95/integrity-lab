from pathlib import Path
import re
r=Path(__file__).resolve().parents[1]
header="""(()=>{'use strict';const root=document.getElementById('little-workplaces'),$=s=>root.querySelector(s),$$=s=>[...root.querySelectorAll(s)],canvas=$('canvas'),stage=$('.lw-stage');const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),ease=x=>{x=clamp(x);return x*x*(3-2*x)},lerp=(a,b,t)=>a+(b-a)*t;
"""
(r/'dist/scene.js').write_text(header+(r/'src/characters.js').read_text()+(r/'src/world.js').read_text()+(r/'src/controller.js').read_text())
controller=(r/'src/controller.js').read_text();shared=controller[controller.index('function updateMetrics'):controller.index('function resize')]
(r/'dist/fallback.js').write_text((r/'src/fallback.js').read_text().replace('/*SHARED_INSPECTION*/',shared))
ui=(r/'src/ui.html').read_text()
(r/'dist/index.html').write_text('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="귀여운 작업장에서 에이전트의 기록, 증거, 인계와 정정을 관찰하는 Integrity Lab"><title>Integrity Lab · 작은 동료들의 교대</title><style>body{margin:0;background:#f8f7f3}</style></head><body>'+ui+'<script src="three.js"></script><script src="integrity-engine.js"></script><script src="scene.js"></script><script src="fallback.js"></script></body></html>')
fragment=ui+'\n<script>\n'+(r/'dist/three.js').read_text()+'\n'+(r/'dist/integrity-engine.js').read_text()+'\n'+(r/'dist/scene.js').read_text()+'\n'+(r/'dist/fallback.js').read_text()+'\n</script>'
if len(fragment.encode())<1000000:Path('/workspace/integrity-lab-world.html').write_text(fragment)
print('Built site and inline preview')
