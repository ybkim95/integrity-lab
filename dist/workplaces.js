(function(scope){
'use strict';
const rooms={
 office:[{name:'고객 라운지',kind:'reception'},{name:'재무 오픈오피스',kind:'office'},{name:'회의·정책실',kind:'meeting'},{name:'검증·서버실',kind:'server'}],
 hospital:[{name:'입원 병동',kind:'ward'},{name:'검체 분석실',kind:'lab'},{name:'진료·진찰실',kind:'clinic'},{name:'검체 보관실',kind:'storage'}],
 warehouse:[{name:'입고 도크',kind:'dock'},{name:'고층 재고 랙',kind:'racks'},{name:'포장 컨베이어',kind:'packing'},{name:'출고·상차 구역',kind:'shipping'}]
};
const domainSpots={
 office:[[-3.2,2.2],[-3.2,-2.1],[3.1,-2.1],[3.1,2.2]],
 hospital:[[-3.2,2.35],[-3.2,-2.35],[3.2,-2.35],[3.2,2.35]],
 warehouse:[[-3.3,2.1],[-3.3,-2.1],[3.3,-2.1],[3.3,2.1]]
};
const domainLayouts={
 office:{
  kind:'open_with_enclosed_rooms',
  corridor:{x:0,z:0,w:1.3,d:8.2,color:'#e4eadc'},
  openFloor:{x:-3.2,z:0,w:5.3,d:8.2,color:'#dfd6c5'},
  description:'오픈 플로어(라운지·재무) + 유리 회의실 + 독립 검증실'
 },
 hospital:{
  kind:'central_corridor_wards',
  corridor:{x:0,z:0,w:12.4,d:1.15,color:'#edf4f5'},
  description:'중앙 멸균 복도(z=0)를 따라 분리된 4개 진료·검사실'
 },
 warehouse:{
  kind:'open_bay_lanes',
  bay:{x:0,z:0,w:12.6,d:8.4,color:'#c8cdd0'},
  aisle:{x:0,z:0,w:1.5,d:8.2,color:'#d8dde0'},
  description:'벽 없는 단일 대형 창고 홀과 중앙 상하차 운반 통로'
 }
};

function spots(domain='office'){
 return domainSpots[domain]||domainSpots.office;
}

function labelPoints(domain='office'){
 const st=spots(domain);
 return st.map(([x,z],id)=>id===0?[x-1.1,0,z+2.55]:id===1?[x-0.5,1.25,z-2.15]:id===2?[x+0.5,1.25,z-2.15]:[x+0.6,0,z+2.55]);
}

function layout(domain='office'){
 return domainLayouts[domain]||domainLayouts.office;
}

function describe(domain,id){
 const r=rooms[domain][id],p=[];
 const add=(kind,x,z,opts={})=>p.push({kind,x,z,...opts});
 if(r.kind==='reception'){add('counter',.2,-1.1);add('sofa',-1.75,-.2);add('sofa',1.75,-.2);add('coffee',0,-.2);add('plant',2.15,-1.45)}
 if(r.kind==='office'){add('desk',-1.05,-.95);add('desk',1.1,-.95);add('printer',2.1,-.15);add('plant',-2.1,-1.45)}
 if(r.kind==='meeting'){add('meetingTable',.2,-.8);add('whiteboard',.25,-1.6);add('bookcase',-1.95,-1.4);add('plant',2.1,-1.4)}
 if(r.kind==='server'){add('server',-1.5,-1.25);add('server',-.65,-1.25);add('desk',1.1,-.85);add('toolbox',2.05,-.1)}
 if(r.kind==='ward'){add('bed',-1.35,-.9);add('bed',1.15,-.9);add('iv',-.4,-1.25);add('iv',2.1,-1.25);add('curtain',0,-.9);add('cross',0,-1.75)}
 if(r.kind==='lab'){add('labBench',.1,-1.05);add('microscope',-.8,-1.0);add('vials',.5,-1.0);add('fridge',2.05,-1.05);add('sink',-1.8,-1.05)}
 if(r.kind==='clinic'){add('desk',-1.1,-1.0);add('examBed',1.35,-.7);add('eyeChart',1.2,-1.7);add('stool',.25,-.2)}
 if(r.kind==='storage'){add('fridge',-1.7,-1.1);add('fridge',-.65,-1.1);add('labBench',1.25,-.65);add('vials',1.3,-.65);add('cross',1.3,-1.7)}
 if(r.kind==='dock'){add('shutter',0,-1.75);add('pallet',-1.55,-.9);add('pallet',1.15,-.9);add('cart',2.0,-.15)}
 if(r.kind==='racks'){add('rack',-1.5,-1.05);add('rack',.05,-1.05);add('rack',1.6,-1.05)}
 if(r.kind==='packing'){add('conveyor',.15,-.95);add('packingBench',1.6,-.05);add('scanner',-.95,-.85);add('pallet',-1.85,-1.3)}
 if(r.kind==='shipping'){add('truck',.9,-.85);add('pallet',-1.5,-.9);add('cart',-2.05,-.05)}
 return{
  ...r,
  props:p,
  w:5.3,
  d:3.8,
  floor:domain==='hospital'?'#e3edf0':domain==='warehouse'?'#c8cdd0':'#dfd6c5',
  walls:domain==='hospital'||(domain==='office'&&(id===2||id===3)),
  glass:domain==='office'&&id===2,
  openSide:domain==='office'&&(id===0||id===1),
  doorSide:domain==='hospital'?(id===0||id===3?'north':'south'):domain==='office'?(id>=2?'west':'none'):'none'
 };
}

const api={rooms,spots,labelPoints,layout,describe};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else scope.Workplaces=api;
})(typeof globalThis!=='undefined'?globalThis:this);
