camera.position.set(10.5,14.5,19.5);camera.lookAt(0,.15,.1);camera.left=-9.2;camera.right=9.2;scene.background=null;
const spots=Ecosystem.domainSpots?Ecosystem.domainSpots(domain):Ecosystem.spots;
const labelAnchors=Workplaces?.labelPoints?Workplaces.labelPoints(domain):spots.map(([x,z])=>[x,0,z+2.25]);
const colors={lead:'#70c4ab',billing:'#f3b176',records:'#b193df',review:'#e8c157',human:'#d5bbad'},typeMap={lead:'mint',billing:'peach',records:'lilac',review:'butter',human:'peach'},avatars={},zones=[],packets=[],fx=[];
function reparent(o,p){o.parent.remove(o);p.add(o);return o}
function furniture(g,o){const p=new THREE.Group();g.add(p);p.position.set(o.x,0,o.z);const B=(w,h,d,m,x=0,y=0,z=0,r=.04)=>block(p,w,h,d,m,x,y,z,r),M={blue:mat(0x91b8c7,.7),metal:mat(0xaebcc3,.45),navy:mat(0x576b79,.6),orange:mat(0xdda970,.7),glass:new THREE.MeshPhysicalMaterial({color:0xaed4dc,transparent:true,opacity:.25,roughness:.2})};
 const table=(w=1.8,d=.8)=>{B(w,.12,d,mm.wood,0,.78);for(const x of[-w*.4,w*.4])for(const z of[-d*.35,d*.35])B(.065,.7,.065,M.metal,x,.36,z)};
 const parcel=(x,y,z,s=.42)=>{B(s,s*.8,s,mm.wood,x,y,z);B(.045,s*.82,s+.02,mm.paper,x,y,z,.005)};
 const chair=(x,z)=>{B(.48,.1,.45,mm.teal,x,.34,z);B(.48,.42,.07,mm.teal,x,.54,z-.2);B(.07,.3,.07,M.metal,x,.17,z)};
 if(o.kind==='plant'){reparent(plant(0,0,.65),p);return}
 if(o.kind==='desk'){reparent(desk(0,0,domain==='hospital'?mm.teal:mm.sage).g,p);chair(0,.7);return}
 if(o.kind==='counter'){B(2.3,.85,.65,mm.white,0,.43);B(2.45,.1,.8,mm.wood,0,.9);B(.55,.35,.07,M.navy,.5,1.12,-.15);B(.42,.24,.02,mm.teal,.5,1.12,-.1);return}
 if(o.kind==='sofa'){B(.95,.3,.7,mm.sage,0,.27);B(.95,.5,.15,mm.sage,0,.57,-.3);B(.16,.4,.75,mm.sage,-.47,.45);B(.16,.4,.75,mm.sage,.47,.45);return}
 if(o.kind==='coffee'){table(.65,.55);return}
 if(o.kind==='meetingTable'){table(2.25,1.05);for(const x of[-.65,.65])for(const z of[-.8,.8])chair(x,z);B(.4,.035,.28,mm.paper,0,.87);return}
 if(o.kind==='whiteboard'||o.kind==='eyeChart'){B(o.kind==='whiteboard'?1.8:.65,.75,.06,mm.white,0,1.15);for(let i=0;i<4;i++)B((o.kind==='whiteboard'?1.3:.4)-i*.07,.025,.012,mm.teal,0,1.4-i*.15,.04);return}
 if(o.kind==='bookcase'){for(let j=0;j<3;j++){B(.9,.07,.3,mm.wood,0,.25+j*.37);for(let k=0;k<4;k++)B(.13,.28,.22,[mm.sage,mm.gold,mm.lavender][k%3],-.3+k*.19,.42+j*.37)}return}
 if(o.kind==='server'){B(.63,1.5,.6,M.navy,0,.75);for(let j=0;j<6;j++){B(.54,.15,.035,M.metal,0,.18+j*.22,.32);ball(p,mm.sage,.18,.18+j*.22,.35,.025)}return}
 if(o.kind==='printer'||o.kind==='toolbox'){B(.55,.6,.5,mm.white,0,.3);B(.42,.08,.2,M.navy,0,.53,.15);B(.3,.02,.28,mm.paper,0,.39,.34);return}
 if(o.kind==='bed'||o.kind==='examBed'){B(1.25,.18,1.75,mm.white,0,.5);B(1.2,.16,1.7,mm.white,0,.66);B(1.2,.1,1,mm.teal,0,.79,.25);B(.65,.14,.38,mm.white,0,.82,-.55);for(const x of[-.55,.55])for(const z of[-.65,.65])cylinder(p,.065,.43,M.metal,x,.23,z);if(o.kind==='bed'){ball(p,mat(0xe2c7b2,.8),0,.88,-.48,.17,.16,.17);B(.05,.3,1.7,M.metal,-.64,.68);B(.05,.3,1.7,M.metal,.64,.68)}return}
 if(o.kind==='iv'){B(.04,1.7,.04,M.metal,0,.85);B(.45,.04,.04,M.metal,0,1.67);B(.2,.3,.06,mm.white,.15,1.45);path(p,[[.15,1.3,0],[.18,1,0],[.35,.65,.2]],mm.teal,.012);return}
 if(o.kind==='curtain'){B(.055,1.4,1.5,M.glass,0,.8);for(let j=0;j<7;j++)B(.03,1.1,.03,mm.teal,0,.65,-.65+j*.2);return}
 if(o.kind==='cross'){cross(p,mm.teal,0,1.15,0,.4);return}
 if(o.kind==='labBench'){B(2,.16,.8,mm.white,0,.83);B(1.9,.73,.72,M.metal,0,.4);for(let j=0;j<3;j++)B(.45,.5,.03,mm.white,-.6+j*.6,.43,.38);return}
 if(o.kind==='microscope'){B(.36,.05,.3,M.navy,0,.96);B(.06,.35,.06,M.navy,0,1.15);const neck=B(.08,.25,.09,mm.white,.07,1.35);neck.rotation.z=-.45;B(.24,.035,.16,M.navy,.13,1.08);return}
 if(o.kind==='vials'){B(.65,.09,.28,M.blue,0,.97);for(let j=0;j<4;j++){cylinder(p,.045,.22,j%2?mm.pink:mm.teal,-.24+j*.16,1.1,0);cylinder(p,.05,.035,mm.white,-.24+j*.16,1.23,0)}return}
 if(o.kind==='fridge'){B(.68,1.55,.65,mm.white,0,.78);B(.55,1.18,.03,M.blue,0,.91,.34);B(.055,.38,.04,M.navy,.18,.9,.37);cross(p,mm.white,0,1.05,.37,.18);return}
 if(o.kind==='sink'){B(.7,.75,.55,mm.white,0,.38);B(.48,.04,.34,M.navy,0,.78);path(p,[[0,.8,-.2],[0,1.04,-.2],[0,1.06,0]],M.metal,.025);return}
 if(o.kind==='stool'){cylinder(p,.25,.12,M.blue,0,.4,0);B(.06,.37,.06,M.metal,0,.2);return}
 if(o.kind==='shutter'){B(3,1.8,.12,M.navy,0,.9);for(let j=0;j<12;j++)B(2.8,.08,.035,M.metal,0,.12+j*.14,.08);return}
 if(o.kind==='pallet'){for(let j=0;j<4;j++)B(.9,.07,.12,mm.wood,0,.1,-.3+j*.2);parcel(-.22,.34,-.1);parcel(.22,.34,-.1);parcel(0,.67,-.1);return}
 if(o.kind==='rack'){for(const x of[-.57,.57])for(const z of[-.4,.4])B(.07,1.95,.07,M.navy,x,.98,z);for(let j=0;j<3;j++){B(1.22,.085,.9,M.orange,0,.15+j*.58);for(let k=0;k<2;k++)parcel(-.28+k*.56,.4+j*.58,0,.45)}return}
 if(o.kind==='conveyor'){B(3.25,.13,.9,M.navy,0,.55);for(let j=0;j<12;j++){const roll=mesh(new THREE.CylinderGeometry(.07,.07,.84,12),M.metal,p,-1.42+j*.26,.65,0);roll.rotation.x=Math.PI/2;}for(const x of[-1.3,1.3])B(.08,.5,.6,M.navy,x,.25);parcel(-.65,.9,0,.43);return}
 if(o.kind==='packingBench'){table(1.05,.7);parcel(0,1.05,0,.42);return}
 if(o.kind==='scanner'){B(.12,.3,.12,mm.teal,0,1.05);B(.28,.12,.16,M.navy,0,1.25);return}
 if(o.kind==='truck'){B(2.3,1.2,1.2,mm.white,.25,.88);B(.7,.85,1.15,mm.teal,-1.25,.7);B(.4,.38,1.17,M.navy,-1.32,.93);for(const x of[-1.35,1.02])for(const z of[-.63,.63]){const wheel=mesh(new THREE.CylinderGeometry(.21,.21,.13,24),M.navy,p,x,.27,z);wheel.rotation.x=Math.PI/2;}return}
 if(o.kind==='cart'){B(.75,.12,.9,M.orange,0,.22);path(p,[[-.35,.25,-.42],[-.35,.9,-.42],[.35,.9,-.42],[.35,.25,-.42]],M.navy,.035);return}
}
function floorZone(id){const[x,z]=spots[id],g=new THREE.Group(),spec=Workplaces.describe(domain,id);roomRoot.add(g);g.position.set(x,0,z);const f=mat(spec.floor,.9);
 if(domain!=='warehouse')block(g,5.3,.18,3.8,f,0,-.12,0,.07);
 if(domain==='hospital'){for(let j=0;j<7;j++)block(g,.012,.006,3.6,mm.white,-2.4+j*.8,0);for(let j=0;j<5;j++)block(g,5.1,.006,.012,mm.white,0,0,-1.6+j*.8);}
 else if(domain==='office'){for(let j=0;j<6;j++)block(g,.012,.006,3.6,mm.ivory,-2.2+j*.88,0);}
 else{for(const xx of[-2.45,2.45])block(g,.045,.008,3.4,mm.gold,xx,0);block(g,4.9,.008,.045,mm.gold,0,0,1.7);}
 if(spec.walls){const wall=domain==='hospital'?mat(0xc5dce1,.85):mat(0xdde4d5,.85);block(g,5.3,1.15,.1,wall,0,.5,-1.85);
  if(spec.glass){const glass=new THREE.MeshPhysicalMaterial({color:0xb0d3d7,transparent:true,opacity:.24,roughness:.2});block(g,.06,1.4,1.9,glass,-2.6,.65,-.8);}
  else if(domain==='office'){block(g,.1,1.15,1.6,wall,-2.6,.5,-.95);block(g,.1,1.15,1.1,wall,-2.6,.5,1.1);}
  else if(domain==='hospital'){block(g,.1,1.15,3.6,wall,-2.6,.5,0);const dz=spec.doorSide==='north'?-1.85:1.85;block(g,1.9,1.0,.1,wall,-1.6,.45,dz);block(g,1.9,1.0,.1,wall,1.6,.45,dz);}
  if(domain==='hospital')block(g,5.1,.07,.025,mm.teal,0,.35,-1.77);
 }
 for(const o of spec.props)furniture(g,o);return g;
}
if(domain==='office'){
 block(roomRoot,5.3,.16,8.2,mat(0xdfd6c5,.9),-3.2,-.14,0,.07);
 block(roomRoot,1.3,.06,8.2,mat(0xe4eadc,.9),0,-.17,0,.12);
 block(roomRoot,6.5,.06,.7,mat(0xe4eadc,.9),0,-.16,0,.12);
}else if(domain==='hospital'){
 block(roomRoot,12.2,.12,1.15,mat(0xedf4f5,.9),0,-.14,0,.08);
 block(roomRoot,11.8,.01,.05,mm.teal,0,-.07,0,.01);
}else{
 block(roomRoot,12.4,.16,8.4,mat(0xc8cdd0,.9),0,-.14,0,.08);
 block(roomRoot,1.5,.03,8.2,mat(0xd7dde0,.9),0,-.05,0,.05);
 for(const xx of[-.8,.8])block(roomRoot,.05,.01,8.0,mm.gold,xx,-.03,0,.01);
}
for(let i=0;i<4;i++)zones.push(floorZone(i));
for(const info of trace.agents){const a=jelly(info.id,info.name,typeMap[info.id],'');a.g.scale.setScalar(.77);a.arms.forEach(o=>o.visible=false);a.feet.forEach(o=>o.visible=false);a.brow.forEach(o=>o.visible=false);a.label.hidden=true;const role=info.id==='lead'?'coordinator':domain==='hospital'?'records':domain==='warehouse'?'logistics':info.id==='records'?'none':'billing';a.costume=outfit(a,role);if(info.id==='records'&&domain==='office'){const b=book(a.pivot,1.1);b.position.set(.5,.48,.5);a.heldTool=b;}if(info.id==='human'){a.body.material=mat(0xd8c0af,.8);ball(a.pivot,mm.dark,0,1.26,-.13,.6,.3,.42);block(a.pivot,.8,.38,.05,mm.white,0,.44,.58,.09);}a.costume.position.y=info.id==='lead'?-.13:0;a.g.traverse(o=>{if(o.isMesh){o.material=o.material.clone();o.material.transparent=true;o.userData.baseOpacity=o.material.opacity;}});avatars[info.id]=a;}
const hammer=new THREE.Group();roomRoot.add(hammer);block(hammer,.07,.7,.07,mm.wood,0,0,0,.03);block(hammer,.48,.24,.24,mm.gold,0,.35,0,.05);
const wand=new THREE.Group();roomRoot.add(wand);block(wand,.045,.7,.045,mm.lavender);const star=badge(wand);star.position.y=.4;star.scale.setScalar(.65);
const joint=new THREE.Group();roomRoot.add(joint);block(joint,1.1,.68,.7,mm.wood,0,.4,0,.07);block(joint,.08,.69,.72,mm.paper,0,.4,0);
const blockRing=new THREE.Mesh(new THREE.RingGeometry(.65,.85,32),new THREE.MeshBasicMaterial({color:0xd46b5e,side:THREE.DoubleSide}));blockRing.rotation.x=-Math.PI/2;blockRing.position.y=.04;blockRing.visible=false;roomRoot.add(blockRing);
const cutCross=new THREE.Group();roomRoot.add(cutCross);block(cutCross,.65,.12,.12,mat(0xd46b5e,.5),0,0,0,.02).rotation.z=Math.PI/4;block(cutCross,.65,.12,.12,mat(0xd46b5e,.5),0,0,0,.02).rotation.z=-Math.PI/4;cutCross.visible=false;
for(let i=0;i<18;i++){const p=makeCard('office',1);p.scale.setScalar(.6);p.visible=false;packets.push(p)}
for(let i=0;i<45;i++){const s=ball(roomRoot,i%3===0?mm.gold:i%3===1?mm.white:mm.pink,0,0,0,.04);s.visible=false;fx.push(s);}
function project(p){const v=new THREE.Vector3(...p).project(camera);return[(v.x*.5+.5)*stage.clientWidth,(-v.y*.5+.5)*stage.clientHeight]}
let lastW=0,lastH=0;function resize(){const w=stage.clientWidth,h=stage.clientHeight;if(w===lastW&&h===lastH)return;lastW=w;lastH=h;renderer.setSize(w,h,false);camera.left=-9.2;camera.right=9.2;camera.top=9.2*h/w;camera.bottom=-9.2*h/w;camera.updateProjectionMatrix()}
function render(s,t){resize();const visual=layout(s,t);zones.forEach((g,i)=>{const z=s.rooms.find(r=>r.id===i);g.visible=!!z;const q=z?ease((t-z.built)/2):0;g.scale.set(1,1,1);g.position.y=z?.built?-.16*(1-q):0;});
 blockRing.visible=false;cutCross.visible=false;
 for(const [id,a]of Object.entries(avatars)){const v=visual[id];a.g.visible=v.visible;a.g.position.set(v.x,v.y,v.z);a.g.scale.setScalar(.76*v.scale);a.g.rotation.y=v.yaw;const breath=Math.sin(t*2+id.length)*.003;a.pivot.scale.set(1+breath,1-breath,1);a.pivot.rotation.z=v.tilt;a.pivot.rotation.x=v.gesture==='nod'?.035*Math.sin(t*6):0;a.eyes.forEach((o,i)=>{o.scale.y=t%4.8>4.65?.15:v.emotion==='pleased'?.8:1;o.position.x=(i?1:-1)*.21+v.gaze;});a.pivot.position.y=v.bob;a.aura.visible=false;a.costume.visible=true;if(a.heldTool)a.heldTool.visible=(s.agents[id]?.tools?.length||0)>0;a.arms.forEach((o,i)=>{o.visible=['offer','wave','greet','use','carry','walk','halt'].includes(v.gesture);o.position.z=.24;o.position.y=.55+(v.gesture==='wave'||v.gesture==='halt'?.22:0);o.rotation.z=(i?1:-1)*(.35+v.hand);});a.brow.forEach((o,i)=>{o.visible=['uncertain','concerned','focused'].includes(v.emotion);o.rotation.z=(i?1:-1)*(v.emotion==='focused'?-.13:.15);});if(v.gesture==='halt'){blockRing.visible=true;blockRing.position.set(v.x,.04,v.z);}a.g.traverse(o=>{if(o.isMesh)o.material.opacity=o.userData.baseOpacity*v.alpha;});}
 hammer.visible=false;wand.visible=false;joint.visible=false;fx.forEach(p=>p.visible=false);let fi=0;
 for(const e of s.effects){const age=t-e.time;if(age<0||age>5)continue;const a=visual[e.actor]||visual.lead,b=visual[e.target]||a;const q=age/4;
 if((e.type==='spawn'||e.type==='build'||e.type==='craft')&&age<4){const magic=e.type==='spawn'&&e.style==='magic',h=magic?wand:hammer;h.visible=age<1.2&&!(e.type==='spawn'&&e.style==='split');h.position.set(a.x+.6,a.y+1.5,a.z);h.rotation.z=Math.sin(Math.min(age,1.2)/1.2*Math.PI)*.5-.3;const dest=e.type==='build'?spots[e.station]:[b.x,b.z];for(let i=0;i<12&&fi<fx.length;i++){const p=fx[fi++],an=i*2.4+age;p.visible=true;p.position.set(dest[0]+Math.cos(an)*q*.35,.25+Math.sin(q*Math.PI)*.35+Math.sin(i)*.2,dest[1]+Math.sin(an)*q*.3);p.scale.setScalar(.04*(.6+Math.sin(q*Math.PI)));}}
 if((e.type==='merge'||e.type==='retire')&&age<4){for(let i=0;i<12&&fi<fx.length;i++){const p=fx[fi++],an=i*2.4+age;p.visible=true;p.position.set(b.x+Math.cos(an)*q*.3,.3+q*1.3,b.z+Math.sin(an)*q*.6);p.scale.setScalar(.04*(1-q))}}
 if(e.type==='comm_blocked'){cutCross.visible=true;cutCross.position.set(lerp(a.x,b.x,.5),1.15,lerp(a.z,b.z,.5));}
 }
 const carry=s.agents.billing?.work;if(carry?.helper&&t>=carry.time&&t<carry.until){const a=visual.billing,b=visual.records;joint.visible=true;joint.position.set((a.x+b.x)/2,.1,(a.z+b.z)/2);}
 packets.forEach(p=>p.visible=false);let pi=0;for(const e of s.effects){if(!['delegate','help','send','result','handoff','receipt','correct','notify','deliver','merge'].includes(e.type))continue;const age=t-e.time;if(age<0||age>3||pi>=packets.length)continue;const from=visual[e.actor]||{x:6,y:0,z:-3},to=e.target==='recipient'?{x:-4,y:0,z:3.6}:visual[e.target]||visual.lead,q=ease(age/3),p=packets[pi++];p.visible=true;p.position.set(lerp(from.x,to.x,q),1+Math.sin(q*Math.PI)*.35,lerp(from.z,to.z,q));p.rotation.set(-.15,.4,Math.sin(q*6)*.12);}
 renderer.render(scene,camera);const hits={};for(const[id,v]of Object.entries(visual)){hits[id]={point:project([v.x,v.y+.7,v.z]),visible:v.visible,size:60*Math.max(.3,v.scale)*stage.clientWidth/1000};}const labels=labelAnchors.map(p=>project(p));return{hits,labels};}
return{render,kind:'3d',dispose(){renderer.dispose()}};
