from pathlib import Path
r=Path(__file__).resolve().parents[1]
s=r/'src/ecosystem'
header="window.createThreeWorld=function(canvas,stage,trace,layout){const root=document.getElementById('ecosystem'),$=s=>root.querySelector(s),domain=trace.config.domain;const clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=clamp(x);return x*x*(3-2*x)},lerp=(a,b,t)=>a+(b-a)*t;\n"
(r/'dist/ecosystem-3d.js').write_text(header+(s/'characters.js').read_text()+(s/'props.js').read_text()+(s/'three-world.js').read_text()+'\n};')
(r/'dist/ecosystem-2d.js').write_text((s/'canvas-world.js').read_text())
(r/'dist/ecosystem-ui.js').write_text((s/'controller.js').read_text()+'\n'+(s/'action-lab.js').read_text())
ui=(s/'ui.html').read_text()
(r/'dist/index.html').write_text('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="에이전트의 분업, 생성, 인계와 신뢰를 관찰하는 작은 작업 생태계"><title>Integrity Lab · 작은 동료들의 작업장</title></head><body>'+ui+'<script src="three.js"></script><script src="trust-env.js"></script><script src="scenario-bank.js"></script><script src="real-env.js"></script><script src="v2-flight-data.js"></script><script src="workplaces.js"></script><script src="ecosystem-engine.js"></script><script src="motion.js"></script><script src="ecosystem-3d.js"></script><script src="ecosystem-2d.js"></script><script src="ecosystem-ui.js"></script></body></html>')
print('Built ecosystem site')
