function furniture(g,o){const p=new THREE.Group();g.add(p);p.position.set(o.x,0,o.z);const B=(w,h,d,m,x=0,y=0,z=0,r=.04)=>block(p,w,h,d,m,x,y,z,r),M={blue:mat(0x91b8c7,.7),metal:mat(0xaebcc3,.45),navy:mat(0x576b79,.6),orange:mat(0xdda970,.7),glass:new THREE.MeshPhysicalMaterial({color:0xaed4dc,transparent:true,opacity:.25,roughness:.2})};
 const table=(w=1.8,d=.8)=>{B(w,.12,d,mm.wood,0,.78);for(const x of[-w*.4,w*.4])for(const z of[-d*.35,d*.35])B(.065,.7,.065,M.metal,x,.36,z)};
 const parcel=(x,y,z,s=.42)=>{B(s,s*.8,s,mm.wood,x,y,z);B(.045,s*.82,s+.02,mm.paper,x,y,z,.005)};
 const chair=(x,z)=>{B(.48,.1,.45,mm.teal,x,.34,z);B(.48,.42,.07,mm.teal,x,.54,z-.2);B(.07,.3,.07,M.metal,x,.17,z)};
 if(o.kind==='plant'){const a=reparent(plant(0,0,.65),p);return}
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
function floorZone(id){const[x,z]=Ecosystem.spots[id],g=new THREE.Group(),spec=Workplaces.describe(domain,id);roomRoot.add(g);g.position.set(x,0,z);const f=mat(spec.floor,.9);block(g,5.3,.18,3.8,f,0,-.12,0,.07);if(domain==='hospital'){for(let j=0;j<7;j++)block(g,.012,.006,3.6,mm.white,-2.4+j*.8,0);for(let j=0;j<5;j++)block(g,5.1,.006,.012,mm.white,0,0,-1.6+j*.8);}else if(domain==='office'){for(let j=0;j<6;j++)block(g,.012,.006,3.6,mm.ivory,-2.2+j*.88,0);}else{for(const x of[-2.4,2.4])block(g,.045,.008,3.4,mm.gold,x,0);block(g,4.85,.008,.045,mm.gold,0,0,1.65);}
 if(spec.walls){const wall=domain==='hospital'?mat(0xc5dce1,.85):mat(0xdde4d5,.85);block(g,5.3,1.15,.1,wall,0,.5,-1.85);if(spec.glass){const glass=new THREE.MeshPhysicalMaterial({color:0xb0d3d7,transparent:true,opacity:.24,roughness:.2});block(g,.06,1.4,2,glass,-2.6,.65,-.8);}else block(g,.1,1.15,3.6,wall,-2.6,.5,0);if(domain==='hospital')block(g,5.1,.07,.025,mm.teal,0,.35,-1.77);}
 for(const o of spec.props)furniture(g,o);return g;
}
