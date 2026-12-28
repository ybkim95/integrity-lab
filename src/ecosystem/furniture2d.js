function furniture(o,ox,oz){const x=ox+o.x,z=oz+o.z,B=(dx,y,dz,w,h,d,top='#ecdfc5',front='#bda98c',side='#d3c1a5')=>box(x+dx,y,z+dz,w,h,d,top,front,side),p=(dx,y,dz)=>proj(x+dx,y,z+dz),metal=['#d3dce0','#9baeb9','#bac8d0'];
 const parcel=(dx,y,dz,s=.4)=>{B(dx,y,dz,s,s*.8,s,'#dec19a','#b18c5e','#cfac7c');B(dx,y+.005,dz,.045,s*.81,s+.01,'#f6eed7','#e4d4b8','#f4e9cd')};
 const chair=(dx,dz)=>{B(dx,.4,dz,.48,.1,.45,'#aec3ae','#819a86','#9db49f');B(dx,.7,dz-.22,.48,.4,.07,'#b3c8af','#92ac94','#a2b9a3')};
 if(o.kind==='plant'){plant(x,z);return}
 if(o.kind==='desk'){desk(x,z,trace.config.domain==='hospital'?'#96c1c6':'#a6b99a');chair(0,.7);return}
 if(o.kind==='counter'){B(0,.85,0,2.3,.85,.65,'#f5f2e7','#d9d6c9','#e7e3d5');B(0,.95,0,2.45,.1,.8);B(.5,1.3,-.1,.55,.35,.07,'#718a87','#627c79','#78938e');return}
 if(o.kind==='sofa'){B(0,.42,0,.95,.3,.7,'#b2c5a2','#8fa583','#a2b996');B(0,.8,-.3,.95,.5,.15,'#b2c5a2','#98ae88','#a6bc96');B(-.47,.58,0,.16,.4,.75,'#b2c5a2','#98ae88','#a6bc96');B(.47,.58,0,.16,.4,.75,'#b2c5a2','#98ae88','#a6bc96');return}
 if(o.kind==='coffee'){B(0,.52,0,.65,.1,.55);B(0,.42,0,.1,.4,.1);return}
 if(o.kind==='meetingTable'){B(0,.83,0,2.25,.12,1.05);for(const xx of[-.65,.65])for(const zz of[-.8,.8])chair(xx,zz);B(0,.86,0,.4,.03,.28,'#fff9e9','#e9e2cd','#f4eeda');return}
 if(o.kind==='whiteboard'||o.kind==='eyeChart'){const w=o.kind==='whiteboard'?1.8:.65;B(0,1.5,0,w,.75,.06,'#fffdf3','#f2f4eb','#e4ebe1');for(let j=0;j<4;j++)line(p(-w*.35,1.38-j*.14,.04),p(w*.35-j*.04,1.38-j*.14,.04),'#91afa6',S*.026);return}
 if(o.kind==='bookcase'){for(let j=0;j<3;j++){B(0,.25+j*.37,0,.9,.07,.3);for(let k=0;k<4;k++)B(-.3+k*.19,.55+j*.37,0,.13,.28,.22,['#a2bfad','#d2ba8b','#b6a7c9'][k%3],'#95a99e','#b4c7b9')}return}
 if(o.kind==='server'){B(0,1.5,0,.63,1.5,.6,'#758894','#526875','#647b88');for(let j=0;j<6;j++){B(0,.3+j*.2,.32,.53,.14,.03,...metal);const pt=p(.18,.24+j*.2,.36);ellipse(pt[0],pt[1],S*.025,S*.025,'#aad7b3')}return}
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
function zone(id,q){const[x,z]=Ecosystem.spots[id],spec=Workplaces.describe(trace.config.domain,id);ctx.save();ctx.globalAlpha=Math.min(1,.7+.3*q);box(x,-.03,z,5.3,.18,3.8,spec.floor,trace.config.domain==='warehouse'?'#aeb8bd':'#c6d0c7','#d5ddd4');if(spec.walls){const col=trace.config.domain==='hospital'?'#c6dce1':'#d9e2d3';box(x,.95,z-1.85,5.25,1.05,.12,'#e5efec',col,'#ccdfdc');if(spec.glass){ctx.globalAlpha=.28;box(x-2.6,1.25,z-.8,.06,1.35,2,'#bddadc','#b0d1d5','#b9d8dc');ctx.globalAlpha=1;}else box(x-2.6,.95,z,.1,1.05,3.65,'#e0ebe5',col,'#d0e0d9');}
 if(trace.config.domain==='hospital'){for(let i=0;i<7;i++)line(proj(x-2.4+i*.8,0,z-1.7),proj(x-2.4+i*.8,0,z+1.7),'#f8fbf5',1);for(let j=0;j<5;j++)line(proj(x-2.4,0,z-1.6+j*.8),proj(x+2.4,0,z-1.6+j*.8),'#f8fbf5',1)}else if(trace.config.domain==='warehouse'){for(const xx of[-2.4,2.4])line(proj(x+xx,0,z-1.6),proj(x+xx,0,z+1.6),'#e8c86f',S*.04);line(proj(x-2.4,0,z+1.65),proj(x+2.4,0,z+1.65),'#e8c86f',S*.04);}else{for(let i=0;i<6;i++)line(proj(x-2.2+i*.88,0,z-1.65),proj(x-2.2+i*.88,0,z+1.65),'#cfc4ac',1)}
 spec.props.sort((a,b)=>(a.x*.23+a.z*.43)-(b.x*.23+b.z*.43)).forEach(o=>furniture(o,x,z));ctx.restore();}
