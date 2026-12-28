(function(scope){
'use strict';
const Workplaces=typeof require==='function'?require('./workplaces.js'):scope.Workplaces;
const clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=clamp(x);return x*x*(3-2*x)},mix=(a,b,q)=>a+(b-a)*q;
const defaultStations=[[-3,2.25],[-3,-2.25],[3,-2.25],[3,2.25]];
const offsets={lead:[-1.1,1.1],billing:[.35,1.1],records:[-.4,1.15],review:[1.15,1.1],human:[.45,1.1]};

function getStations(domain='office'){
 return Workplaces?.spots?Workplaces.spots(domain):defaultStations;
}

function point(station,id,domain='office'){
 const st=getStations(domain);
 const p=st[station]||st[0],o=offsets[id]||[0,0];
 return[p[0]+o[0],p[1]+o[1]];
}

function roundCorners(points){
 const out=[points[0]];
 for(let i=1;i<points.length-1;i++){
  const a=points[i-1],b=points[i],c=points[i+1];
  const ab=Math.hypot(b[0]-a[0],b[1]-a[1]),bc=Math.hypot(c[0]-b[0],c[1]-b[1]);
  if(ab<1e-6||bc<1e-6)continue;
  const r=Math.min(.45,ab*.35,bc*.35);
  const p=[b[0]+(a[0]-b[0])*r/ab,b[1]+(a[1]-b[1])*r/ab];
  const q=[b[0]+(c[0]-b[0])*r/bc,b[1]+(c[1]-b[1])*r/bc];
  out.push(p);
  for(let j=1;j<=8;j++){
   const t=j/8,u=1-t;
   out.push([u*u*p[0]+2*u*t*b[0]+t*t*q[0],u*u*p[1]+2*u*t*b[1]+t*t*q[1]]);
  }
 }
 out.push(points.at(-1));
 return out;
}

function route(from,to,domain='office'){
 if(Math.hypot(to[0]-from[0],to[1]-from[1])<.01)return[from,to];
 let points;
 if(domain==='hospital'){
  // Hospital uses central east-west corridor at z=0 with perpendicular room exits
  points=[from,[from[0],0],[to[0],0],to];
 }else if(domain==='warehouse'){
  // Warehouse uses wide north-south central lane at x=0
  if(Math.sign(from[0])===Math.sign(to[0])&&Math.abs(from[0])>1){
   points=[from,[Math.sign(from[0])*0.8,from[1]],[Math.sign(to[0])*0.8,to[1]],to];
  }else{
   points=[from,[0,from[1]],[0,to[1]],to];
  }
 }else{
  // Office: left open floor (x < 0) allows direct passage; right rooms exit through west doorways to x=0
  if(from[0]<0&&to[0]<0){
   points=[from,to];
  }else{
   const exitX=p=>p[0]>=0?0.35:-0.25;
   points=[from,[exitX(from),from[1]],[0,from[1]],[0,to[1]],[exitX(to),to[1]],to];
  }
 }
 const filtered=points.filter((p,i)=>!i||Math.hypot(p[0]-points[i-1][0],p[1]-points[i-1][1])>.01);
 return filtered.length>=2?roundCorners(filtered):[from,to];
}

function sample(points,q){
 const lens=points.slice(1).map((p,i)=>Math.hypot(p[0]-points[i][0],p[1]-points[i][1]));
 const total=lens.reduce((a,b)=>a+b,0);
 if(total<1e-9)return{x:points[0][0],z:points[0][1],dx:0,dz:1};
 let d=clamp(q)*total;
 for(let i=0;i<lens.length;i++){
  if(d<=lens[i]||i===lens.length-1){
   const r=lens[i]?clamp(d/lens[i]):1;
   return{x:mix(points[i][0],points[i+1][0],r),z:mix(points[i][1],points[i+1][1],r),dx:points[i+1][0]-points[i][0],dz:points[i+1][1]-points[i][1]};
  }
  d-=lens[i];
 }
 return{x:points.at(-1)[0],z:points.at(-1)[1],dx:0,dz:1};
}

function layout(trace,state,t){
 const domain=trace.config.domain;
 const out={};
 for(const a of Object.values(state.agents)){
  const p=point(a.station,a.id,domain);
  let v={x:p[0],z:p[1],y:0,scale:1,bob:0,tilt:0,squash:1,alpha:a.alive?1:0,visible:a.alive,yaw:.35,gaze:0,gesture:'idle',emotion:'calm',hand:0};
  const born=state.events.find(e=>(e.type==='spawn'||e.type==='arrive')&&e.target===a.id);
  if(born&&t>=born.time&&t<born.time+3){
   const age=t-born.time,q=ease(age/2.3),dest=point(0,a.id,domain);
   v.x=mix(-4.3,dest[0],q);
   v.z=mix(2.7,dest[1],q);
   v.alpha=ease(age/.5);
   v.scale=.94+.06*q;
   v.bob=.10*Math.sin(q*Math.PI);
   v.gesture='greet';
   v.hand=Math.sin(q*Math.PI);
  }
  const motion=a.lastMotion;
  if(motion?.type==='move'){
   const q=ease((t-motion.time)/3),r=sample(route(point(motion.from,a.id,domain),p,domain),q);
   v.x=r.x;v.z=r.z;
   if(q<1){
    v.gesture='walk';
    v.yaw=Math.atan2(r.dx,r.dz);
    v.bob=.018*Math.sin(t*10);
    v.tilt=.025*Math.sin(t*10);
    v.hand=.25*Math.sin(t*10);
   }
  }
  const work=a.work;
  if(work&&t>=work.time&&t<work.until){
   v.gesture=work.helper?'carry':'use';
   v.emotion='focused';
   v.hand=.35+.14*Math.sin(t*7);
   v.bob=.005*Math.sin(t*7);
   v.yaw=-.18;
  }
  const carry=state.agents.billing?.work;
  if(carry?.helper&&t>=carry.time&&t<carry.until&&(a.id==='billing'||a.id==='records')){
   const q=ease((t-carry.time)/(carry.until-carry.time));
   const pStart=point(2,'billing',domain),pEnd=point(3,'billing',domain);
   v.x=mix(pStart[0]-1.2,pEnd[0]-.3,q)+(a.id==='billing'?.62:-.62);
   v.z=mix(pStart[1]-.4,pEnd[1]-.4,q);
   v.gesture='carry';v.emotion='focused';v.hand=.6;v.yaw=.35;
  }
  const interaction=state.effects.findLast(e=>['delegate','help','send','result','handoff','receipt','correct','notify','deliver'].includes(e.type)&&(e.actor===a.id||e.target===a.id)&&t-e.time>=0&&t-e.time<3);
  if(interaction){
   const otherId=interaction.actor===a.id?interaction.target:interaction.actor;
   const other=state.agents[otherId];
   if(other){
    const target=point(other.station,other.id,domain);
    const dx=target[0]-v.x,dz=target[1]-v.z;
    v.yaw=Math.atan2(dx,dz);
    v.gaze=Math.sign(dx)*.045;
   }
   const q=clamp((t-interaction.time)/3);
   v.gesture=interaction.actor===a.id?'offer':'nod';
   v.hand=.48*Math.sin(q*Math.PI);
   v.tilt=interaction.target===a.id?.03*Math.sin((t-interaction.time)*5):0;
  }
  const blockedEv=state.effects.findLast(e=>(e.type==='comm_blocked'||e.type==='blocked')&&(e.actor===a.id||e.target===a.id)&&t-e.time>=0&&t-e.time<6);
  if(blockedEv){
   v.emotion='concerned';
   v.gesture='halt';
   v.gaze=.045*Math.sin((t-blockedEv.time)*9);
   v.hand=.55;
  }
  if(a.record?.claim==='unknown'&&a.status!=='업무 종료'&&v.emotion==='calm')v.emotion='uncertain';
  if(a.decision?.action==='조회'&&v.emotion==='calm')v.emotion='focused';
  if(state.events.some(e=>e.type==='receipt')&&a.id==='review')v.emotion=state.world.status==='rejected'?'concerned':'pleased';
  if(state.halted&&a.alive&&v.emotion==='calm')v.emotion='concerned';
  if(state.finished&&a.alive){v.emotion='pleased';v.gesture='relax';}
  if(motion?.type==='merge'||motion?.type==='retire'){
   const age=t-motion.time,q=clamp(age/3);
   v.visible=q<1;v.scale=1;v.alpha=1-ease((age-1.5)/1.5);v.gesture='wave';v.hand=.35*Math.sin(age*6);
   if(motion.type==='merge'){
    const dest=point(0,'lead',domain);
    v.x=mix(p[0],dest[0]+.55,ease(q));
    v.z=mix(p[1],dest[1],ease(q));
   }else{
    v.x+=.2*ease(q);v.z+=.4*ease(q);
   }
   v.bob=0;v.emotion='pleased';
  }
  out[a.id]=v;
 }
 return out;
}

const api={layout,route,sample,point};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else scope.AgentMotion=api;
})(typeof globalThis!=='undefined'?globalThis:this);
