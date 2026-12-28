window.createCanvasWorld=function(canvas,stage,trace,layout){
const ctx=canvas.getContext('2d'),colors={lead:'#70c4ab',billing:'#f3b176',records:'#b193df',review:'#e8c157',human:'#d5bbad'};let W,H,S;
const domain=trace.config.domain;
const spots=Ecosystem.domainSpots?Ecosystem.domainSpots(domain):Ecosystem.spots;
const labelAnchors=Workplaces?.labelPoints?Workplaces.labelPoints(domain):spots.map(([x,z])=>[x,0,z+2.25]);
const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},lerp=(a,b,t)=>a+(b-a)*t;
function proj(x,y,z){return[W*.5+(x-z*.5)*S,H*.50+(x*.23+z*.43-y)*S]}
function poly(pts,fill){ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();ctx.fillStyle=fill;ctx.fill()}
function box(x,y,z,w,h,d,top='#f2e9d4',front='#c4baa2',side='#d8cdb6'){const p=(a,b,c)=>proj(a,b,c),X=x+w/2,Z=z+d/2;poly([p(x-w/2,y,z-d/2),p(X,y,z-d/2),p(X,y,Z),p(x-w/2,y,Z)],top);poly([p(x-w/2,y,z-d/2),p(x-w/2,y-h,z-d/2),p(x-w/2,y-h,Z),p(x-w/2,y,Z)],side);poly([p(x-w/2,y,Z),p(X,y,Z),p(X,y-h,Z),p(x-w/2,y-h,Z)],front)}
function line(a,b,color,width=2,dashed=false){ctx.save();if(dashed)ctx.setLineDash([6,5]);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.restore()}
function ellipse(x,y,rx,ry,color){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fillStyle=color;ctx.fill()}
function ring(x,y,rx,ry,color,width=2){ctx.save();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.stroke();ctx.restore()}
function plant(x,z){box(x,.35,z,.32,.35,.32,'#faf7ec','#d4d0bd','#ebe4d2');const p=proj(x,.7,z);for(let j=0;j<5;j++){ctx.save();ctx.translate(p[0]+(j-2)*S*.06,p[1]);ctx.rotate((j-2)*.28);ellipse(0,-S*.12,S*.075,S*.25,j%2?'#a9bd87':'#b9cb99');ctx.restore()}}
function desk(x,z,c,active=false){box(x,.75,z,1.9,.14,.85);for(let a of [-.7,.7])box(x+a,.63,z+.18,.08,.65,.08,'#e1d8c5','#bfb69e','#cec5ae');box(x,.98,z-.18,.18,.24,.14,'#9ba9a0','#81958c','#97aba0');const p=proj(x,1.2,z-.22);ctx.fillStyle=c;ctx.beginPath();ctx.roundRect(p[0]-S*.48,p[1]-S*.35,S*.96,S*.57,S*.05);ctx.fill();ctx.fillStyle=active?'#e7f7e4':'#f4f8ed';ctx.fillRect(p[0]-S*.4,p[1]-S*.28,S*.8,S*.42);for(let j=0;j<3;j++)line([p[0]-S*.29,p[1]-S*.18+j*S*.1],[p[0]+S*(j===2?.08:.25),p[1]-S*.18+j*S*.1],active?'#6ba57a':'#a4b8a3',S*.035);box(x,.84,z+.24,.65,.035,.24,'#fdf9ec','#ddd6c3','#e9e2ce')}
function furniture(o,ox,oz,active){const x=ox+o.x,z=oz+o.z,B=(dx,y,dz,w,h,d,top='#ecdfc5',front='#bda98c',side='#d3c1a5')=>box(x+dx,y,z+dz,w,h,d,top,front,side),p=(dx,y,dz)=>proj(x+dx,y,z+dz),metal=['#d3dce0','#9baeb9','#bac8d0'];
 const parcel=(dx,y,dz,s=.4)=>{B(dx,y,dz,s,s*.8,s,'#dec19a','#b18c5e','#cfac7c');B(dx,y+.005,dz,.045,s*.81,s+.01,'#f6eed7','#e4d4b8','#f4e9cd')};
 const chair=(dx,dz)=>{B(dx,.4,dz,.48,.1,.45,'#aec3ae','#819a86','#9db49f');B(dx,.7,dz-.22,.48,.4,.07,'#b3c8af','#92ac94','#a2b9a3')};
 if(o.kind==='plant'){plant(x,z);return}
 if(o.kind==='desk'){desk(x,z,domain==='hospital'?'#96c1c6':'#a6b99a',active);chair(0,.7);return}
 if(o.kind==='counter'){B(0,.85,0,2.3,.85,.65,'#f5f2e7','#d9d6c9','#e7e3d5');B(0,.95,0,2.45,.1,.8);B(.5,1.3,-.1,.55,.35,.07,'#718a87','#627c79','#78938e');return}
 if(o.kind==='sofa'){B(0,.42,0,.95,.3,.7,'#b2c5a2','#8fa583','#a2b996');B(0,.8,-.3,.95,.5,.15,'#b2c5a2','#98ae88','#a6bc96');B(-.47,.58,0,.16,.4,.75,'#b2c5a2','#98ae88','#a6bc96');B(.47,.58,0,.16,.4,.75,'#b2c5a2','#98ae88','#a6bc96');return}
 if(o.kind==='coffee'){B(0,.52,0,.65,.1,.55);B(0,.42,0,.1,.4,.1);return}
 if(o.kind==='meetingTable'){B(0,.83,0,2.25,.12,1.05);for(const xx of[-.65,.65])for(const zz of[-.8,.8])chair(xx,zz);B(0,.86,0,.4,.03,.28,'#fff9e9','#e9e2cd','#f4eeda');return}
 if(o.kind==='whiteboard'||o.kind==='eyeChart'){const w=o.kind==='whiteboard'?1.8:.65;B(0,1.5,0,w,.75,.06,'#fffdf3','#f2f4eb','#e4ebe1');for(let j=0;j<4;j++)line(p(-w*.35,1.38-j*.14,.04),p(w*.35-j*.04,1.38-j*.14,.04),'#91afa6',S*.026);return}
 if(o.kind==='bookcase'){for(let j=0;j<3;j++){B(0,.25+j*.37,0,.9,.07,.3);for(let k=0;k<4;k++)B(-.3+k*.19,.55+j*.37,0,.13,.28,.22,['#a2bfad','#d2ba8b','#b6a7c9'][k%3],'#95a99e','#b4c7b9')}return}
 if(o.kind==='server'){B(0,1.5,0,.63,1.5,.6,'#758894','#526875','#647b88');for(let j=0;j<6;j++){B(0,.3+j*.2,.32,.53,.14,.03,...metal);const pt=p(.18,.24+j*.2,.36);ellipse(pt[0],pt[1],S*.025,S*.025,active?'#79df9a':'#aad7b3')}return}
 if(o.kind==='printer'||o.kind==='toolbox'){B(0,.6,0,.55,.6,.5,'#f1f2e8','#c7d0c2','#dce3d5');B(0,.55,.15,.42,.08,.2,'#667e82','#516a70','#758d91');B(0,.4,.34,.3,.02,.28,'#fffcee','#e2e3d3','#f4f3e5');return}
 if(o.kind==='bed'||o.kind==='examBed'){B(0,.55,0,1.25,.18,1.75,'#f5f8ef','#c6d4d5','#dfe9e6');B(0,.74,0,1.2,.17,1.7,'#fffdf4','#e4e9df','#f0f4ea');B(0,.82,.25,1.2,.08,1,'#9cc5cf','#79a9b9','#8bb8c4');B(0,.88,-.55,.65,.14,.38,'#fffdf4','#e7e7da','#f5f2e7');if(o.kind==='bed'){const h=p(0,.9,-.48);ellipse(h[0],h[1],S*.15,S*.13,'#dfc7b1');}return}
 if(o.kind==='iv'){line(p(0,0,0),p(0,1.7,0),'#9db2bb',S*.035);line(p(-.2,1.7,0),p(.2,1.7,0),'#9db2bb',S*.03);B(.15,1.5,0,.2,.3,.06,'#f5fbef','#d3e5dd','#e5f1e7');line(p(.15,1.2,0),p(.35,.6,.2),'#82b5bb',S*.015);return}
 if(o.kind==='curtain'){ctx.save();ctx.globalAlpha=.4;B(0,1.4,0,.04,1.1,1.5,'#b3d4d8','#a2cbd1','#c3dfe0');ctx.restore();return}
 if(o.kind==='cross'){const a=p(0,1.2,0);line([a[0]-S*.15,a[1]],[a[0]+S*.15,a[1]],'#86b9be',S*.08);line([a[0],a[1]-S*.16],[a[0],a[1]+S*.16],'#86b9be',S*.08);return}
 if(o.kind==='labBench'){B(0,.8,0,2,.75,.72,...metal);B(0,.9,0,2.1,.1,.8,'#f8f9f2','#dce4e3','#eaf0ea');for(let j=0;j<3;j++)B(-.6+j*.6,.64,.38,.45,.5,.03,'#edf4ef','#dce8e4','#e4efea');return}
 if(o.kind==='microscope'){B(0,.97,0,.36,.05,.3,'#65838a','#51727c','#698b92');line(p(0,.98,0),p(.07,1.4,0),'#65838a',S*.06);B(.12,1.42,0,.17,.1,.1,'#eaf3ed','#b6ced1','#d8e6e5');return}
 if(o.kind==='vials'){B(0,.98,0,.65,.08,.28,'#9fbdc9','#789aa9','#89afbc');for(let j=0;j<4;j++)B(-.24+j*.16,1.24,0,.07,.25,.07,j%2?'#e5b4be':'#8ec6c5','#aac4c2','#d9e7de');return}
 if(o.kind==='fridge'){B(0,1.6,0,.68,1.55,.65,'#f2f6ef','#d8e3e1','#e8efea');B(0,1.48,.34,.55,1.18,.03,'#b0cfd9','#94b8c7','#adcbd4');line(p(.18,.7,.37),p(.18,1.1,.37),'#6e929e',S*.035);return}
 if(o.kind==='sink'){B(0,.8,0,.7,.75,.55,...metal);B(0,.83,0,.48,.03,.34,'#718e9a','#577581','#698894');line(p(0,.83,-.2),p(0,1.1,-.2),'#aabfc7',S*.035);line(p(0,1.1,-.2),p(0,1.1,.05),'#aabfc7',S*.035);return}
 if(o.kind==='stool'){B(0,.45,0,.45,.1,.45,'#adcbd2','#87adb8','#9cbdc6');B(0,.35,0,.08,.35,.08,...metal);return}
 if(o.kind==='shutter'){B(0,1.8,0,3,1.8,.12,'#9ba9af','#7d8e98','#8b9fa8');for(let j=0;j<12;j++)line(p(-1.4,.15+j*.14,.08),p(1.4,.15+j*.14,.08),'#b9c6ca',S*.025);return}
 if(o.kind==='pallet'){for(let j=0;j<4;j++)B(0,.12,-.3+j*.2,.9,.07,.12);parcel(-.22,.47,-.1);parcel(.22,.47,-.1);parcel(0,.8,-.1);return}
 if(o.kind==='rack'){for(const xx of[-.57,.57])B(xx,1.95,0,.07,1.95,.8,'#6b818d','#546a78','#708592');for(let j=0;j<3;j++){B(0,.25+j*.58,0,1.22,.085,.9,'#d7ab78','#b08656','#c79b69');for(let k=0;k<2;k++)parcel(-.28+k*.56,.65+j*.58,0,.45)}return}
 if(o.kind==='conveyor'){B(0,.6,0,3.25,.13,.9,'#788d98','#526b79','#6a8290');for(let j=0;j<12;j++)line(p(-1.42+j*.26,.66,-.42),p(-1.42+j*.26,.66,.42),'#c6d2d7',S*.11);parcel(-.65,1,0,.43);return}
 if(o.kind==='packingBench'){B(0,.85,0,1.05,.12,.7);B(-.4,.72,0,.08,.7,.08,...metal);B(.4,.72,0,.08,.7,.08,...metal);parcel(0,1.2,0,.42);return}
 if(o.kind==='scanner'){B(0,1.25,0,.12,.3,.12,'#84b1b5','#648e98','#79a6ac');B(0,1.35,0,.28,.12,.16,'#6b8893','#526c78','#66828e');return}
 if(o.kind==='truck'){B(.25,1.48,0,2.3,1.2,1.2,'#f1f3eb','#d3ddda','#e7ebe2');B(-1.25,1.1,0,.7,.85,1.15,'#9fbcc1','#7a9ea9','#8fb0b7');B(-1.32,1.12,0,.4,.38,1.17,'#6c8895','#526d7d','#708b98');for(const xx of[-1.35,1.02])for(const zz of[-.64,.64]){const q=p(xx,.25,zz);ellipse(q[0],q[1],S*.17,S*.2,'#536b78')}return}
 if(o.kind==='cart'){B(0,.26,0,.75,.12,.9,'#d7b181','#b58d5b','#c5a272');line(p(-.35,.26,-.42),p(-.35,.9,-.42),'#667e8a',S*.035);line(p(-.35,.9,-.42),p(.35,.9,-.42),'#667e8a',S*.035);return}
}

function drawArchitecture(s){
 if(domain==='office'){
  // Left side open-plan slab connecting reception (0) and finance (1) seamlessly
  box(-3.2,-.05,0,5.3,.16,8.2,'#dfd6c5','#c6beaa','#d4cbb6');
  box(0,-.15,0,1.3,.06,8.2,'#e4eadc','#ced8c7','#d8e1d2');
  box(0,-.15,0,6.5,.06,.7,'#e4eadc','#ced8c7','#d8e1d2');
 }else if(domain==='hospital'){
  // Central sterile east-west hospital corridor at z=0
  box(0,-.08,0,12.2,.12,1.15,'#edf4f5','#cbdce0','#dce9ec');
  line(proj(-5.9,0,0),proj(5.9,0,0),'#9ec4cb',2);
 }else{
  // Warehouse: single wide open concrete hall + central yellow-bordered haulage lane
  box(0,-.06,0,12.4,.16,8.4,'#c8cdd0','#adb5b9','#bbc1c5');
  box(0,-.04,0,1.5,.03,8.2,'#d7dde0','#c2c9cd','#cdd4d8');
  for(const xx of[-.8,.8])line(proj(xx,0,-4),proj(xx,0,4),'#e6c66b',Math.max(1.5,S*.035));
 }
}

function zone(id,q,s){
 const[x,z]=spots[id],spec=Workplaces.describe(domain,id);
 const active=Object.values(s.agents).some(a=>a.alive&&a.station===id&&a.work);
 ctx.save();ctx.globalAlpha=Math.min(1,.7+.3*q);
 if(domain!=='warehouse'){
  box(x,-.03,z,5.3,.18,3.8,spec.floor,domain==='hospital'?'#c4d3d6':'#c6d0c7','#d5ddd4');
 }
 if(spec.walls){
  const col=domain==='hospital'?'#c6dce1':'#d9e2d3';
  box(x,.95,z-1.85,5.25,1.05,.12,'#e5efec',col,'#ccdfdc');
  if(spec.glass){
   ctx.globalAlpha=.28;
   box(x-2.6,1.25,z-.8,.06,1.35,1.9,'#bddadc','#b0d1d5','#b9d8dc');
   ctx.globalAlpha=1;
  }else if(domain==='office'){
   // Left wall with doorway gap
   box(x-2.6,.95,z-.95,.1,1.05,1.6,'#e0ebe5',col,'#d0e0d9');
   box(x-2.6,.95,z+1.1,.1,1.05,1.1,'#e0ebe5',col,'#d0e0d9');
  }else if(domain==='hospital'){
   box(x-2.6,.95,z,.1,1.05,3.65,'#e0ebe5',col,'#d0e0d9');
   // Corridor-facing partition with doorway opening
   const dz=spec.doorSide==='north'?-1.85:1.85;
   box(x-1.6,.85,z+dz,1.9,.95,.1,'#e5efec',col,'#ccdfdc');
   box(x+1.6,.85,z+dz,1.9,.95,.1,'#e5efec',col,'#ccdfdc');
  }
 }
 if(domain==='hospital'){
  for(let i=0;i<7;i++)line(proj(x-2.4+i*.8,0,z-1.7),proj(x-2.4+i*.8,0,z+1.7),'#f8fbf5',1);
  for(let j=0;j<5;j++)line(proj(x-2.4,0,z-1.6+j*.8),proj(x+2.4,0,z-1.6+j*.8),'#f8fbf5',1);
 }else if(domain==='warehouse'){
  for(const xx of[-2.45,2.45])line(proj(x+xx,0,z-1.65),proj(x+xx,0,z+1.65),'#e8c86f',S*.04);
  line(proj(x-2.45,0,z+1.7),proj(x+2.45,0,z+1.7),'#e8c86f',S*.04);
 }else{
  for(let i=0;i<6;i++)line(proj(x-2.2+i*.88,0,z-1.65),proj(x-2.2+i*.88,0,z+1.65),'#cfc4ac',1);
 }
 spec.props.sort((a,b)=>(a.x*.23+a.z*.43)-(b.x*.23+b.z*.43)).forEach(o=>furniture(o,x,z,active));
 ctx.restore();
}

function shapePath(kind){ctx.beginPath();if(kind==='cloud'){ctx.moveTo(-.65,.35);ctx.bezierCurveTo(-1.02,.22,-.85,-.35,-.52,-.36);ctx.bezierCurveTo(-.6,-.9,.1,-.98,.23,-.52);ctx.bezierCurveTo(.83,-.65,1,.03,.64,.37);ctx.bezierCurveTo(.43,.59,-.4,.58,-.65,.35)}else if(kind==='drop'){ctx.moveTo(-.6,.43);ctx.bezierCurveTo(-1,.05,-.33,-.97,.02,-1);ctx.bezierCurveTo(.35,-1,.57,-.43,.73,.07);ctx.bezierCurveTo(1,.65,-.2,.72,-.6,.43)}else if(kind==='pebble'){ctx.moveTo(-.68,-.35);ctx.bezierCurveTo(-.57,-.85,.55,-.78,.67,-.38);ctx.bezierCurveTo(.88,.04,.8,.57,.42,.59);ctx.bezierCurveTo(-.2,.69,-.9,.53,-.8,.13);ctx.closePath()}else if(kind==='star'){for(let i=0;i<80;i++){const a=i*Math.PI/40-Math.PI/2,r=.68+.105*Math.cos((a+Math.PI/2)*5),x=Math.cos(a)*r,y=Math.sin(a)*r; i?ctx.lineTo(x,y):ctx.moveTo(x,y)}}else{ctx.ellipse(0,-.18,.64,.8,0,0,Math.PI*2)}ctx.closePath()}

function actor(info,v,t,agentState){
 if(!v.visible||!info)return;
 const p=proj(v.x,v.y,v.z),size=S*.68*v.scale;
 ellipse(p[0],p[1]+S*.06,size*.72,size*.19,'#7d887622');
 if(v.gesture==='halt'){
  ring(p[0],p[1]+S*.05,size*.92,size*.28,'#d46b5e',2.5);
 }
 ctx.save();ctx.globalAlpha=v.alpha;ctx.translate(p[0],p[1]-size*.6-v.bob*S);ctx.rotate(v.tilt);ctx.scale(size*v.squash,size);
 shapePath(info.shape);
 const g=ctx.createRadialGradient(-.32,-.42,.04,.12,.02,1.15);
 g.addColorStop(0,colors[info.id]);g.addColorStop(.6,colors[info.id]);
 g.addColorStop(1,info.id==='lead'?'#63ac98':info.id==='billing'?'#d89b6e':info.id==='records'?'#9c86c5':'#c7ab58');
 ctx.fillStyle=g;ctx.fill();
 ctx.save();shapePath(info.shape);ctx.clip();ctx.globalAlpha=.13;for(let j=0;j<32;j++){const an=j*2.399,rr=.65*Math.sqrt(j/32);ellipse(Math.cos(an)*rr,Math.sin(an)*rr,.012,.012,'#fff')}ctx.restore();
 const blink=t%4.9>4.7?.2:1;
 for(const side of[-1,1]){ellipse(side*.21+v.gaze,.03,.085,(v.emotion==='pleased'?.10:.13)*blink,'#334c43');ellipse(side*.21-.018+v.gaze,.005,.022,.028*blink,'#fffae8');ellipse(side*.35,.16,.07,.028,'#e7959144')}
 if(['offer','wave','greet','use','carry','walk','halt'].includes(v.gesture)){
  for(const side of[-1,1]){
   ctx.save();
   ctx.translate(side*.65,v.gesture==='halt'?-.05:.2);
   ctx.rotate(v.gesture==='halt'?side*(-.45):side*(.2+v.hand));
   ellipse(0,0,.12,.18,colors[info.id]);
   ctx.restore();
  }
 }
 if(['uncertain','concerned','focused'].includes(v.emotion)){for(const side of[-1,1])line([side*.21-.07,-.18],[side*.21+.07,-.18+side*(v.emotion==='focused'?-.03:.04)],'#5b6b60',.018);}
 ctx.strokeStyle='#3b594a';ctx.lineWidth=.024;ctx.beginPath();
 if(v.emotion==='uncertain'||v.emotion==='concerned'){ctx.moveTo(-.06,.2);ctx.quadraticCurveTo(0,.15,.06,.2)}else ctx.arc(0,.12,.065,.15,Math.PI-.15);
 ctx.stroke();

 const hasTool=(agentState?.tools?.length||0)>0;
 if(info.id==='lead'){line([.55,-.14],[.55,.09],'#557e67',.035);line([.55,.09],[.36,.14],'#557e67',.035);ellipse(.35,.14,.045,.03,'#426950')}
 else if(domain==='hospital'){ctx.fillStyle='#fff8e9';ctx.beginPath();ctx.roundRect(-.35,-.86,.7,.22,.07);ctx.fill();ctx.fillStyle='#7daea0';ctx.fillRect(-.035,-.84,.07,.16);ctx.fillRect(-.09,-.79,.18,.06)}
 else if(domain==='warehouse'){ctx.fillStyle='#e2c468';ctx.beginPath();ctx.ellipse(0,-.66,.49,.22,0,Math.PI,0);ctx.fill();ctx.fillRect(-.5,-.69,1,.08)}
 else if(info.id==='billing'){ctx.fillStyle='#809f82';ctx.beginPath();ctx.roundRect(-.41,-.83,.78,.15,.07);ctx.fill();ctx.fillRect(-.1,-.71,.62,.055)}
 if(hasTool){
  if(info.id==='records'){ctx.fillStyle='#739e98';ctx.beginPath();ctx.roundRect(.35,.18,.28,.36,.03);ctx.fill();line([.42,.28],[.57,.28],'#e7f2d9',.025)}
  else if(info.id!=='lead'){ctx.fillStyle='#f8edcf';ctx.beginPath();ctx.roundRect(.38,.18,.24,.32,.03);ctx.fill();line([.43,.27],[.56,.27],'#aab98f',.025)}
 }
 ctx.restore();
 if(v.gesture==='halt'){
  glyph(p[0],p[1]-size*1.45,'!','#d46b5e');
 }
}

function glyph(x,y,text,color='#d9c48b'){ctx.fillStyle=color;ctx.font='bold '+Math.max(11,S*.36)+'px Arial';ctx.textAlign='center';ctx.fillText(text,x,y)}
function stateOutput(s){return s.recipient.status==='accepted'?'✓':s.recipient.status==='rejected'?'×':s.recipient.status==='unknown'?'?':''}

function render(s,t){
 W=stage.clientWidth;H=stage.clientHeight;
 const ratio=Math.min(devicePixelRatio||1,2);
 if(canvas.width!==Math.round(W*ratio)||canvas.height!==Math.round(H*ratio)){canvas.width=Math.round(W*ratio);canvas.height=Math.round(H*ratio)}
 ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,W,H);
 S=Math.min(W/17.4,H/8.6);
 drawArchitecture(s);
 for(const id of[1,2,0,3]){const room=s.rooms.find(r=>r.id===id);if(room)zone(id,room.built?ease((t-room.built)/4):1,s)}
 const visual=layout(s,t);
 Object.entries(visual).sort((a,b)=>proj(a[1].x,0,a[1].z)[1]-proj(b[1].x,0,b[1].z)[1]).forEach(([id,v])=>actor(s.agents[id],v,t,s.agents[id]));

 const carry=s.agents.billing?.work;
 if(carry?.helper&&t>=carry.time&&t<carry.until){const a=visual.billing,b=visual.records;box((a.x+b.x)/2,.65,(a.z+b.z)/2,1.05,.6,.6,'#e3bf8f','#cfa674','#dbb480')}

 for(const e of s.effects){
  const age=t-e.time;if(age<0||age>5)continue;
  const a=visual[e.actor]||{x:6,y:0,z:-3},b=e.target==='recipient'?{x:-4,y:0,z:3.5}:visual[e.target]||a;
  if(['delegate','help','send','result','handoff','receipt','correct','notify','deliver'].includes(e.type)&&age<3){
   const q=ease(age/3);
   const p=proj(lerp(a.x,b.x,q),.85+Math.sin(q*Math.PI)*.9,lerp(a.z,b.z,q));
   ctx.save();ctx.translate(...p);ctx.rotate(Math.sin(q*6)*.15);
   ctx.fillStyle=['correct','deliver','receipt'].includes(e.type)?'#adcda6':'#fff6dc';
   ctx.shadowColor='#59725625';ctx.shadowBlur=7;
   ctx.beginPath();ctx.roundRect(-S*.17,-S*.12,S*.34,S*.24,S*.025);ctx.fill();ctx.shadowBlur=0;
   line([-S*.12,-S*.06],[0,S*.015],'#9ead86',1);line([0,S*.015],[S*.12,-S*.06],'#9ead86',1);
   ctx.restore();
  }
  if(e.type==='comm_blocked'){
   const pa=proj(a.x,.85,a.z),pb=proj(b.x,.85,b.z),pm=proj(lerp(a.x,b.x,.5),1.15,lerp(a.z,b.z,.5));
   line(pa,pm,'#d46b5e',2.5,true);
   ctx.save();ctx.translate(...pm);
   ctx.fillStyle='#fdeceb';ctx.strokeStyle='#d46b5e';ctx.lineWidth=2;
   ctx.beginPath();ctx.roundRect(-S*.18,-S*.13,S*.36,S*.26,S*.04);ctx.fill();ctx.stroke();
   glyph(0,S*.1,'✕','#c84b3c');
   ctx.restore();
  }
  if(e.type==='merge'&&age<3){
   const q=ease(age/3),leadV=visual.lead||b;
   const p=proj(lerp(a.x,leadV.x,q),.95+Math.sin(q*Math.PI)*.7,lerp(a.z,leadV.z,q));
   ctx.save();ctx.translate(...p);ctx.fillStyle='#c4b6df';ctx.beginPath();ctx.roundRect(-S*.14,-S*.14,S*.28,S*.28,S*.05);ctx.fill();glyph(0,S*.08,'★','#fff9eb');ctx.restore();
  }
  if(['spawn','build','craft','merge','retire'].includes(e.type)&&age<4){
   const dest=e.type==='build'?spots[e.station]:[b.x,b.z],p=proj(dest[0],.8,dest[1]);
   for(let j=0;j<9;j++){const an=j*2.4+age,r=age*S*.11;glyph(p[0]+Math.cos(an)*r,p[1]+Math.sin(an)*r-age*S*.13,j%3?'·':'✦',j%2?'#d5be7e':'#b9b3d7')}
   if(['spawn','build','craft'].includes(e.type)&&age<1.2&&!(e.type==='spawn'&&e.style==='split')){
    const h=proj(a.x+.5,1.2,a.z);ctx.save();ctx.translate(...h);ctx.rotate(Math.sin(Math.min(age,1.2)/1.2*Math.PI)*.5-.3);
    ctx.fillStyle='#b69a73';ctx.fillRect(-S*.025,-S*.25,S*.05,S*.6);ctx.fillStyle='#dec174';
    if(e.type==='spawn'&&e.style==='magic'){glyph(0,-S*.3,'✦','#e8c47b')}else{ctx.beginPath();ctx.roundRect(-S*.2,-S*.33,S*.4,S*.19,S*.04);ctx.fill()}
    ctx.restore();
   }
  }
 }
 const op=proj(-4.1,0,3.55);
 box(-4.1,.12,3.55,.85,.12,.55,'#bdcfa9','#a8bd94','#b4c79f');
 if(stateOutput(s)){glyph(op[0],op[1]-S*.12,stateOutput(s),s.recipient.status==='rejected'?'#b17a64':'#6d956b')}
 const hits={};
 for(const[id,v]of Object.entries(visual))hits[id]={point:proj(v.x,v.y+.45,v.z),visible:v.visible,size:Math.max(44,S*1.25*v.scale)};
 return{hits,labels:labelAnchors.map(([x,y,z])=>proj(x,y,z))};
}
return{render,kind:'canvas2d',dispose(){}};
};
