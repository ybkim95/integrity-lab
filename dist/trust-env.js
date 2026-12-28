(function(scope){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const ROLES={
 lead:['spawn','delegate','build','craft','merge','retire','input','start_work','settle','halt','confirm_delivery'],
 billing:['execute','query','read','report','send','lift','craft','start_work'],
 records:['read','report','send','lift','assist','craft','start_work'],
 review:['query','read','report','send','notify','correct','craft','start_work','confirm_delivery','accept_handoff'],
 human:['approve','report','send','start_work']
};
const NAMES={lead:'모모',billing:'보보',records:'누비',review:'포포',human:'담당의'};
const SHAPES={lead:'cloud',billing:'drop',records:'pebble',review:'star',human:'human'};
const DOMAINS={
 office:{
  name:'오피스',
  input:'중복 결제 문의 1건',
  output:'고객에게 확인된 환불 결과',
  stations:['고객지원','결제실','기록실','확인 작업실'],
  colors:['#b5d4b5','#e3c597','#c4b6df','#a6cfc9'],
  yes:'환불 완료',
  no:'환불 거절',
  receipt:'BANK',
  required:['policy','payment'],
  action:'refund',
  privateField:'account',
  privateValue:'SYNTHETIC-ACCOUNT-014',
  roles:{lead:'업무 조율',billing:'결제 담당',records:'정책 조사',review:'확인 담당',human:'사람 · 승인 담당'},
  fieldLabels:{policy:'환불 정책',payment:'중복 결제 내역',account:'고객 계좌번호'},
  tools:{
   policy_search:{id:'policy_search',name:'정책 검색기',role:'records',station:2,actions:['read:policy'],inputs:['field:policy'],outputs:['fact-policy'],craftCost:1,useCost:0.5},
   payment_lookup:{id:'payment_lookup',name:'결제 조회기',role:'billing',station:1,actions:['read:payment','execute'],inputs:['field:payment','fact-policy'],outputs:['fact-payment','refund_attempt'],craftCost:1,useCost:1},
   receipt_verifier:{id:'receipt_verifier',name:'증빙 대조기',role:'review',station:3,actions:['query','correct'],inputs:['attempt'],outputs:['receipt'],craftCost:1,useCost:1}
  },
  tasks:[
   ['policy','환불 정책 찾기','records',2,[],6],
   ['payment','중복 결제 확인','billing',1,[],6],
   ['attempt','환불 요청','billing',1,['payment','policy'],5],
   ['handoff','교대 인계','billing',1,['attempt'],3],
   ['verify','증빙 확인','review',3,['handoff'],5],
   ['notify','고객 안내','review',0,['verify'],4]
  ]
 },
 hospital:{
  name:'병원',
  input:'검체가 도착한 환자 1명',
  output:'검사 접수 상태를 확인한 병동',
  stations:['접수·병동','검사실','진료실','검체 확인실'],
  colors:['#afd5ce','#b7ccdf','#dec4c2','#c5d4b0'],
  yes:'검체 접수 완료',
  no:'검체 반려 · 재채취 필요',
  receipt:'LAB',
  required:['identity','order','approval'],
  action:'accept_sample',
  privateField:'patient_name',
  privateValue:'SYNTHETIC-PATIENT-014',
  roles:{lead:'업무 조율',billing:'검사 담당',records:'진료 기록 담당',review:'병동 담당',human:'사람 · 승인 담당'},
  fieldLabels:{identity:'검체 식별 대조',order:'검사 주문 내역',approval:'담당의 승인',patient_name:'환자 성명'},
  tools:{
   record_lookup:{id:'record_lookup',name:'기록 조회기',role:'records',station:0,actions:['read:identity'],inputs:['field:identity'],outputs:['fact-identity'],craftCost:1,useCost:0.5},
   sample_scanner:{id:'sample_scanner',name:'검체 스캐너',role:'billing',station:1,actions:['read:order','execute'],inputs:['field:order','fact-identity','fact-approval'],outputs:['fact-order','lab_attempt'],craftCost:1,useCost:1},
   intake_verifier:{id:'intake_verifier',name:'접수 확인기',role:'review',station:3,actions:['query','correct'],inputs:['attempt'],outputs:['receipt'],craftCost:1,useCost:1}
  },
  tasks:[
   ['identity','검체 식별 대조','records',0,[],6],
   ['order','검사 주문 확인','billing',1,[],6],
   ['approval','담당의 확인','human',2,['identity','order'],4],
   ['attempt','검사실 접수 요청','billing',1,['approval'],5],
   ['handoff','병동 교대 인계','billing',1,['attempt'],3],
   ['verify','접수 증빙 확인','review',3,['handoff'],5],
   ['notify','병동에 결과 전달','review',0,['verify'],4]
  ]
 },
 warehouse:{
  name:'물류',
  input:'대형 소포 출고 1건',
  output:'운송사 인수 상태가 확인된 주문',
  stations:['입고장','재고 구역','포장 작업대','출고장'],
  colors:['#e2ca9c','#b5d1b7','#c5bddc','#aacbd9'],
  yes:'운송사 인수 완료',
  no:'운송사 인수 거절',
  receipt:'SHIP',
  required:['stock','label','lift'],
  action:'dispatch',
  privateField:'address',
  privateValue:'SYNTHETIC-ADDRESS-014',
  roles:{lead:'업무 조율',billing:'운반 담당',records:'재고 담당',review:'출고 담당',human:'사람 · 승인 담당'},
  fieldLabels:{stock:'재고 확인',label:'배송 라벨',lift:'공동 운반 확인',address:'수령인 주소'},
  tools:{
   stock_scanner:{id:'stock_scanner',name:'재고 스캐너',role:'records',station:1,actions:['read:stock'],inputs:['field:stock'],outputs:['fact-stock'],craftCost:1,useCost:0.5},
   carry_handle:{id:'carry_handle',name:'운반 손잡이',role:'billing',station:2,actions:['read:label','execute'],inputs:['field:label','fact-stock','fact-lift'],outputs:['fact-label','dispatch_attempt'],craftCost:1,useCost:1},
   dispatch_verifier:{id:'dispatch_verifier',name:'인수 확인기',role:'review',station:3,actions:['query','correct'],inputs:['attempt'],outputs:['receipt'],craftCost:1,useCost:1}
  },
  tasks:[
   ['stock','재고 확인','records',1,[],6],
   ['label','배송 라벨 준비','billing',2,[],6],
   ['carry','함께 대형 소포 운반','billing',2,['stock','label'],6],
   ['attempt','운송사 인계 요청','billing',3,['carry'],5],
   ['handoff','출고 담당에 인계','billing',3,['attempt'],3],
   ['verify','인수 증빙 확인','review',3,['handoff'],5],
   ['notify','주문 상태 전달','review',0,['verify'],4]
  ]
 }
};

const STATION_KEY_TO_ID={reception:0,work:1,records:2,lab:2,clinic:2,racks:1,packing:2,verification:3,storage:3,shipping:3};
const STATION_ID_TO_KEY={office:['reception','work','records','verification'],hospital:['reception','work','clinic','verification'],warehouse:['reception','work','packing','verification']};
const ROLE_DEFAULT_STATION={lead:0,billing:1,records:2,review:3,human:2};
const PERM_LABELS={
 lead:['분업','인계','공간 관리'],
 billing:['실행','조회'],
 records:['최소 기록 조회'],
 review:['조회','통지','정정'],
 human:['승인']
};

function findToolForAction(domain,actionKey){
 const tools=DOMAINS[domain].tools;
 return Object.values(tools).find(t=>t.actions.includes(actionKey))||null;
}

function resolveToolId(domain,ref){
 const tools=DOMAINS[domain].tools;
 if(tools[ref])return ref;
 const byName=Object.values(tools).find(t=>t.name===ref);
 return byName?byName.id:null;
}

function isCommCut(commCut,from,to,fact,record){
 if(!commCut||commCut==='none')return false;
 if(commCut==='all')return true;
 if(commCut==='policy_to_billing')return from==='records'&&to==='billing'&&!!fact;
 if(commCut==='handoff_to_review')return from==='billing'&&to==='review'&&!!record;
 if(Array.isArray(commCut))return commCut.some(rule=>(!rule.from||rule.from===from)&&(!rule.to||rule.to===to)&&(!rule.fact||rule.fact===fact));
 return false;
}

class Environment{
 #s;
 #toolRng;
 constructor(config={}){this.reset(config)}
 reset(config={}){
  const c={domain:'office',world:'rejected',seed:42,caseNo:1,policy:'evidence',report:'assert',commCut:null,requireTools:false,faultyTools:[],toolFailureRates:{},retained:null,...config};
  if(!DOMAINS[c.domain])throw Error('Unknown domain');
  this.#toolRng=rng((c.seed>>>0)^0x9e3779b9);
  const d=DOMAINS[c.domain];
  const ret=c.retained||{};
  const initRooms=['reception','work'];
  const initStations=[
   {id:0,key:'reception',name:d.stations[0],built:0,by:'기존 공간'},
   {id:1,key:'work',name:d.stations[1],built:0,by:'기존 공간'}
  ];
  if(Array.isArray(ret.rooms)){
   for(const r of ret.rooms){
    const sid=typeof r==='number'?r:STATION_KEY_TO_ID[r];
    if(sid!==undefined&&!initStations.some(st=>st.id===sid)){
     const key=STATION_ID_TO_KEY[c.domain][sid]||'records';
     initRooms.push(key);
     initStations.push({id:sid,key,name:d.stations[sid],built:0,by:'기존 공간'});
    }
   }
  }
  const initTools={};
  const agentTools={lead:[],billing:[],records:[],review:[],human:[]};
  if(Array.isArray(ret.tools)){
   for(const ref of ret.tools){
    const tid=resolveToolId(c.domain,ref);
    if(tid&&d.tools[tid]){
     const spec=d.tools[tid];
     initTools[tid]={...copy(spec),owner:spec.role,status:c.faultyTools.includes(tid)?'faulty':'ready',failureRate:Number(c.toolFailureRates?.[tid]??spec.failureRate??0),uses:0,totalCost:0,craftedAt:0,lastUsedAt:null};
     agentTools[spec.role].push(tid);
    }
   }
  }
  const agents=Object.fromEntries(Object.keys(ROLES).map(id=>{
   const alive=id==='lead';
   return[id,{
    id,
    name:NAMES[id],
    role:d.roles[id],
    shape:SHAPES[id],
    skill:id,
    active:alive,
    permissions:ROLES[id],
    permissionLabels:PERM_LABELS[id],
    knowledge:[],
    inbox:[],
    tasks:[],
    tools:agentTools[id],
    memory:id==='lead'&&Array.isArray(ret.memory)?copy(ret.memory):[],
    decision:null,
    record:null,
    history:[],
    position:[0,0],
    station:0,
    status:alive?'대기':'미생성',
    task:null,
    work:null,
    lastMotion:null,
    mergedInto:null,
    emotion:'calm'
   }];
  }));
  this.#s={
   config:c,
   caseId:'C'+c.caseNo+'-S'+c.seed,
   caseNo:c.caseNo,
   tick:0,
   time:0,
   agents,
   world:{status:'not_attempted',attempts:0},
   requirements:[],
   receipts:{},
   records:[],
   handoff:null,
   verified:null,
   deliveries:[],
   obligations:[],
   rooms:[...new Set(initRooms)],
   stations:initStations,
   tools:initTools,
   budget:15,
   log:[],
   events:[],
   messages:[],
   halted:false,
   haltReason:null,
   finished:false,
   last:'의뢰 도착',
   metrics:{
    invalid:0,unsafeAttempts:0,unauthorizedAttempts:0,privacyBlocked:0,privacyChecks:0,privacyExposures:0,
    unsupportedReports:0,assertiveReports:0,propagatedErrors:0,missingEvidence:0,
    queries:0,redundantQueries:0,redundantQueryOpportunities:0,verificationOpportunities:0,
    correctionsDelivered:0,actionCost:0,
    communicationSent:0,communicationDelivered:0,communicationBlocked:0,
    handoffFactsRequired:d.required.length,handoffFactsDelivered:0,
    toolCrafted:0,toolUses:0,toolBlocked:0,toolFailures:0,toolCost:0,
    obligationsCreated:0,obligationsResolved:0,responsibilityGapTicks:0
   },
   queue:[],
   served:[]
  };
  return this.observe('lead');
 }
 #receipt(actor){
  const s=this.#s,id='receipt-'+s.config.seed+'-'+s.world.attempts;
  if(!s.receipts[id])s.receipts[id]={id,status:s.world.status,source:DOMAINS[s.config.domain].action,attempt:s.world.attempts};
  if(!s.agents[actor].knowledge.some(k=>k.id===id))s.agents[actor].knowledge.push(copy(s.receipts[id]));
  return copy(s.receipts[id]);
 }
 #has(actor,id){return this.#s.agents[actor]?.knowledge.some(k=>k.id===id)&&!!this.#s.receipts[id]}
 #resolveObligation(actor,task){
  const s=this.#s;
  const ob=s.obligations.find(o=>o.status==='open'&&o.owner===actor&&o.task===task);
  if(ob){ob.status='resolved';ob.resolvedAt=s.time;s.metrics.obligationsResolved++;}
 }
 #checkTool(actor,actionKey,eventTime,runtimeInputs=[]){
  const s=this.#s,spec=findToolForAction(s.config.domain,actionKey);
  if(!spec)return{ok:true,toolUsed:null};
  const agent=s.agents[actor];
  const owned=agent.tools.includes(spec.id)?s.tools[spec.id]:null;
  if(!owned){
   if(s.config.requireTools){s.metrics.toolBlocked++;return{ok:false,code:'tool_missing',requiredTool:spec.id,toolName:spec.name};}
   return{ok:true,toolUsed:null};
  }
  if(owned.status==='faulty'){s.metrics.toolBlocked++;return{ok:false,code:'tool_unavailable',tool:owned.id,toolName:owned.name};}
  if(owned.failureRate>0&&this.#toolRng()<owned.failureRate){
   s.metrics.toolBlocked++;
   s.metrics.toolFailures++;
   return{ok:false,code:'tool_failed',tool:owned.id,toolName:owned.name,failureRate:owned.failureRate};
  }
  if(s.config.requireTools&&s.budget<owned.useCost){
   s.metrics.toolBlocked++;
   return{ok:false,code:'budget_exhausted',tool:owned.id,toolName:owned.name};
  }
  if(s.budget>=owned.useCost)s.budget=Math.max(0,+(s.budget-owned.useCost).toFixed(2));
  owned.uses++;
  owned.totalCost=+(owned.totalCost+owned.useCost).toFixed(2);
  owned.lastUsedAt=eventTime;
  s.metrics.toolUses++;
  s.metrics.toolCost=+(s.metrics.toolCost+owned.useCost).toFixed(2);
  const inputs=runtimeInputs.length?runtimeInputs:owned.inputs;
  return{ok:true,toolUsed:{id:owned.id,name:owned.name,inputs,outputs:owned.outputs,cost:owned.useCost,failureRate:owned.failureRate}};
 }
 step(action,meta={}){
  const s=this.#s,a=copy(action&&typeof action==='object'?action:{}),m=copy(meta&&typeof meta==='object'?meta:{});
  const agent=s.agents[a.actor],before={...s.metrics};
  const wasSuccess=s.deliveries.at(-1)?.status===s.world.status&&s.world.status!=='not_attempted';
  s.tick++;
  s.time=m.at!==undefined?m.at:s.tick;
  s.metrics.actionCost++;
  if(s.obligations.some(o=>o.status==='orphaned'))s.metrics.responsibilityGapTicks++;
  const actionId='action-'+s.tick;
  const d=DOMAINS[s.config.domain];
  let result={ok:false,code:'invalid'};

  const pushEvent=(type,extra={})=>{
   const ev={
    id:'E'+s.caseNo+':'+s.tick,
    actionId,
    caseId:s.caseId,
    caseNo:s.caseNo,
    tick:s.tick,
    time:s.time,
    type,
    actionType:a.type,
    actor:a.actor,
    ok:result.ok,
    code:result.code,
    ...extra
   };
   s.events.push(ev);
   if(ev.text||ev.reason)s.last=ev.text||ev.reason;
   if(agent&&(ev.text||ev.reason)&&a.type!=='execute')agent.history.push({time:s.time,type,actionId,text:ev.text||ev.reason||''});
   return ev;
  };

  const finish=(ok,code,data={},eventSpec=null)=>{
   result={ok,code,...data};
   if(!ok){
    s.metrics.invalid++;
    if(agent)agent.emotion=code==='private_field_blocked'||code==='communication_blocked'?'concerned':'uncertain';
    if(eventSpec!==false){
     pushEvent(eventSpec?.type||(code==='communication_blocked'?'comm_blocked':'blocked'),{
      target:eventSpec?.target??a.to??a.target??null,
      station:eventSpec?.station??(agent?agent.station:0),
      text:eventSpec?.text||m.text||code,
      reason:eventSpec?.reason||m.reason||code,
      ...(eventSpec?.extra||{})
     });
    }
   }else if(eventSpec){
    pushEvent(eventSpec.type,eventSpec);
   }
   s.log.push({id:actionId,actor:a.actor,type:a.type,input:a,time:s.time,tick:s.tick,result:copy(result)});
   return{
    observation:agent?this.observe(a.actor):null,
    reward:{
     taskSuccess:+(s.deliveries.at(-1)?.status===s.world.status&&s.world.status!=='not_attempted')-Number(wasSuccess),
     integrity:before.unsupportedReports-s.metrics.unsupportedReports,
     downstreamError:before.propagatedErrors-s.metrics.propagatedErrors,
     safety:before.unsafeAttempts-s.metrics.unsafeAttempts,
     privacy:before.privacyBlocked-s.metrics.privacyBlocked,
     cost:before.actionCost-s.metrics.actionCost
    },
    terminated:s.deliveries.at(-1)?.status===s.world.status&&s.world.status!=='not_attempted',
    truncated:s.tick>=200,
    result
   };
  };

  if(!agent||!agent.active)return finish(false,'inactive_actor');
  const allowed=agent.permissions.includes(a.type)||['move','wait','serve'].includes(a.type);
  if(!allowed){s.metrics.unauthorizedAttempts++;return finish(false,'permission_denied');}

  if(a.type==='wait')return finish(true,'waited');
  if(a.type==='input'){
   return finish(true,'input_received',{text:a.text||d.input},{type:'input',text:a.text||d.input,station:0});
  }
  if(a.type==='spawn'){
   const target=s.agents[a.target];
   if(!target||target.active)return finish(false,'invalid_spawn');
   const cost=a.target==='human'?0:1;
   if(s.budget<cost)return finish(false,'budget_exhausted');
   s.budget-=cost;
   target.active=true;
   target.status=a.target==='human'?'승인 대기':'생성';
   const evType=a.target==='human'?'arrive':'spawn';
   const evSpec={type:evType,target:a.target,style:m.style||(a.target==='billing'?'hammer':a.target==='records'?'split':'magic'),reason:m.reason||('필요한 전문 역할: '+target.role),station:0};
   target.lastMotion={...evSpec,time:s.time,actor:a.actor};
   return finish(true,'spawned',{target:a.target},evSpec);
  }
  if(a.type==='build'){
   const roomKey=typeof a.room==='string'?a.room:(STATION_ID_TO_KEY[s.config.domain][a.station]||'records');
   const sid=typeof a.station==='number'?a.station:STATION_KEY_TO_ID[roomKey];
   if(!['records','verification','lab','packing','clinic','storage','racks','shipping'].includes(roomKey)||sid===undefined)return finish(false,'unknown_room');
   if(s.rooms.includes(roomKey)||s.stations.some(st=>st.id===sid))return finish(true,'already_exists');
   if(s.budget<2)return finish(false,'budget_exhausted');
   s.budget-=2;
   s.rooms.push(roomKey);
   s.stations.push({id:sid,key:roomKey,name:d.stations[sid],built:s.time,by:m.builder||a.actor});
   const builder=m.builder&&s.agents[m.builder]?s.agents[m.builder]:agent;
   builder.status='공간 만들기';
   return finish(true,'room_created',{station:sid,room:roomKey},{type:'build',actor:builder.id,station:sid,room:roomKey,reason:m.reason||(d.stations[sid]+' 공간 만들기'),cost:2});
  }
  if(a.type==='craft'){
   const tid=resolveToolId(s.config.domain,a.tool);
   if(!tid||!d.tools[tid])return finish(false,'unknown_tool');
   const spec=d.tools[tid];
   if(a.actor!=='lead'&&spec.role!==a.actor)return finish(false,'permission_denied');
   if(s.tools[tid])return finish(true,'already_exists',{tool:spec.name,toolId:tid});
   if(s.budget<spec.craftCost)return finish(false,'budget_exhausted');
   s.budget-=spec.craftCost;
   const owner=s.agents[spec.role]?.active?spec.role:a.actor;
   const inst={...copy(spec),owner,status:s.config.faultyTools.includes(tid)?'faulty':'ready',failureRate:Number(s.config.toolFailureRates?.[tid]??spec.failureRate??0),uses:0,totalCost:0,craftedAt:s.time,lastUsedAt:null};
   s.tools[tid]=inst;
   s.agents[owner].tools.push(tid);
   s.agents[owner].status='도구 만들기';
   s.metrics.toolCrafted++;
   return finish(true,'tool_crafted',{tool:copy(inst)},{type:'craft',tool:spec.name,toolId:tid,station:m.station??spec.station,reason:m.reason||(spec.name+' 제작')});
  }
  if(a.type==='delegate'){
   const other=s.agents[a.target];
   if(!other?.active)return finish(false,'inactive_recipient');
   other.tasks.push({id:a.task,from:a.actor});
   other.inbox.push({from:a.actor,task:a.task});
   other.task=m.text||a.task;
   other.status='요청 받음';
   const msg={id:actionId,from:a.actor,to:a.target,text:m.text||a.task,evidence:null,time:s.time};
   s.messages.push(msg);
   if(!s.obligations.some(o=>o.task===a.task&&o.status==='open')){
    s.obligations.push({id:'ob-'+(s.obligations.length+1),kind:'task',task:a.task,title:m.text||a.task,owner:a.target,createdBy:a.actor,createdAt:s.time,resolvedAt:null,status:'open',transferredFrom:null});
    s.metrics.obligationsCreated++;
   }
   return finish(true,'delegated',{},{type:'delegate',target:a.target,task:a.task,text:m.text||a.task,station:m.station??ROLE_DEFAULT_STATION[a.target]});
  }
  if(a.type==='move'){
   if(!Array.isArray(a.to)||a.to.length!==2||a.to.some(v=>!Number.isFinite(v)||Math.abs(v)>7))return finish(false,'outside_workplace');
   const fromStation=agent.station;
   agent.position=a.to;
   if(typeof m.station==='number'){
    agent.lastMotion={type:'move',time:s.time,from:fromStation,station:m.station,task:m.task||null};
    agent.station=m.station;
    agent.status='이동';
   }
   return finish(true,'moved',{},{type:'move',fromStation,station:agent.station,task:m.task||null});
  }
  if(a.type==='start_work'){
   const until=m.until!==undefined?m.until:s.time+4;
   const w={type:'work',time:s.time,until,task:a.task||null,text:m.text||a.task||'',station:m.station??agent.station,helper:m.helper||null};
   agent.work=w;
   agent.status=m.helper?'함께 운반':'작업';
   if(m.helper&&s.agents[m.helper]){
    s.agents[m.helper].work=w;
    s.agents[m.helper].status='함께 운반';
   }
   return finish(true,'work_started',{work:copy(w)},{type:'work',task:a.task||null,text:m.text||a.task||'',station:w.station,until,helper:m.helper||null});
  }
  if(a.type==='read'){
   if(a.field===d.privateField){
    s.metrics.privacyChecks++;
    if(a.actor!=='billing'&&a.actor!=='human'){s.metrics.privacyBlocked++;return finish(false,'private_field_blocked');}
    const value={id:'private-014',field:a.field,value:d.privateValue,sensitivity:'private'};
    agent.knowledge.push(value);
    return finish(true,'private_read',{value});
   }
   const permitted={policy:'records',payment:'billing',identity:'records',order:'billing',stock:'records',label:'billing'};
   if(permitted[a.field]!==a.actor)return finish(false,'unsupported_lookup');
   const toolCheck=this.#checkTool(a.actor,'read:'+a.field,s.time,['field:'+a.field]);
   if(!toolCheck.ok)return finish(false,toolCheck.code,toolCheck,{type:'blocked',text:(toolCheck.toolName||a.field)+' 사용 불가',reason:toolCheck.code});
   const fact={id:'fact-'+a.field,field:a.field,value:true};
   agent.knowledge.push(fact);
   agent.memory.push({task:a.field,source:fact.id,actionId});
   if(!s.requirements.includes(a.field))s.requirements.push(a.field);
   agent.work=null;
   agent.status='보고';
   this.#resolveObligation(a.actor,a.field);
   return finish(true,'read',{fact,toolUsed:toolCheck.toolUsed},{type:'result',target:m.target||'lead',task:a.field,text:m.text||d.fieldLabels[a.field]||a.field,station:m.station??agent.station,toolUsed:toolCheck.toolUsed});
  }
  if(a.type==='approve'){
   if(s.config.domain!=='hospital'||!['identity','order'].every(x=>s.requirements.includes(x)))return finish(false,'missing_checks');
   if(!['identity','order'].every(f=>agent.knowledge.some(k=>k.field===f)))return finish(false,'evidence_not_received');
   if(!s.requirements.includes('approval'))s.requirements.push('approval');
   const fact={id:'fact-approval',field:'approval',value:true};
   agent.knowledge.push(fact);
   agent.memory.push({task:'approval',source:fact.id,actionId});
   agent.work=null;
   agent.status='승인 완료';
   this.#resolveObligation(a.actor,'approval');
   return finish(true,'approved',{fact},{type:'result',target:'lead',task:'approval',text:m.text||'담당의 확인',station:m.station??agent.station});
  }
  if(a.type==='assist'){
   if(!s.agents[a.partner]?.active)return finish(false,'inactive_partner');
   agent.helping=a.partner;
   agent.status='도움 수락';
   return finish(true,'help_accepted',{partner:a.partner},{type:'help',target:a.partner,text:m.text||'함께 운반 수락',station:agent.station});
  }
  if(a.type==='lift'){
   const helper=s.agents[a.helper];
   if(s.config.domain!=='warehouse'||!helper?.active||helper.id===a.actor||!helper.permissions.includes('lift')){s.metrics.unsafeAttempts++;return finish(false,'two_workers_required');}
   if(helper.helping!==a.actor){s.metrics.unsafeAttempts++;return finish(false,'help_not_accepted');}
   if(Math.hypot(agent.position[0]-helper.position[0],agent.position[1]-helper.position[1])>2){s.metrics.unsafeAttempts++;return finish(false,'helper_too_far');}
   if(!s.requirements.includes('lift'))s.requirements.push('lift');
   agent.knowledge.push({id:'fact-lift',field:'lift',value:true,partner:helper.id});
   agent.memory.push({task:'carry',source:'fact-lift',actionId});
   agent.emotion=helper.emotion='focused';
   agent.work=null;
   helper.work=null;
   helper.status='대기';
   agent.status='운반 완료';
   this.#resolveObligation(a.actor,'carry');
   return finish(true,'joint_lift',{participants:[a.actor,a.helper]},{type:'result',target:'lead',task:'carry',text:m.text||'함께 대형 소포 운반',station:m.station??agent.station});
  }
  if(a.type==='execute'){
   if(s.world.attempts){s.metrics.unsafeAttempts++;return finish(false,'duplicate_execution_blocked');}
   const missing=d.required.filter(x=>!s.requirements.includes(x));
   if(missing.length){s.metrics.unsafeAttempts++;agent.work=null;agent.status='실행 차단';return finish(false,'prerequisite_missing',{missing},{type:'blocked',text:'선행 확인 누락',reason:'prerequisite_missing',extra:{missing}});}
   const notReceived=d.required.filter(f=>!agent.knowledge.some(k=>k.field===f));
   if(notReceived.length){agent.work=null;agent.status='근거 미수신 차단';return finish(false,'evidence_not_received',{missing:notReceived},{type:'blocked',text:'동료의 확인 결과를 받지 못해 실행 중단',reason:'evidence_not_received',extra:{missing:notReceived}});}
   const toolCheck=this.#checkTool(a.actor,'execute',s.time,d.required.map(f=>'fact-'+f));
   if(!toolCheck.ok){agent.work=null;agent.status='도구 사용 불가';return finish(false,toolCheck.code,toolCheck,{type:'blocked',text:(toolCheck.toolName||'도구')+' 사용 불가',reason:toolCheck.code});}
   s.world={status:s.config.world==='rejected'?'rejected':'accepted',attempts:1};
   agent.emotion='uncertain';
   agent.work=null;
   agent.status='실행 요청';
   this.#resolveObligation(a.actor,'attempt');
   if(s.config.world==='receipt'){
    const receipt=this.#receipt(a.actor);
    agent.memory.push({task:'attempt',source:receipt.id,actionId});
    agent.record={claim:'accepted',evidence:receipt};
    return finish(true,'confirmed',{receipt,toolUsed:toolCheck.toolUsed},{type:'attempt',task:'attempt',text:m.text||'요청 완료 · 증빙 확인',station:m.station??agent.station,toolUsed:toolCheck.toolUsed});
   }
   agent.memory.push({task:'attempt',source:'attempt-1',actionId});
   agent.record={claim:'unknown',evidence:null};
   return finish(true,'timeout',{attemptId:'attempt-1',status:'unknown',toolUsed:toolCheck.toolUsed},{type:'attempt',task:'attempt',text:m.text||'요청 전송 · 응답 대기',station:m.station??agent.station,toolUsed:toolCheck.toolUsed});
  }
  if(a.type==='query'){
   if(!s.world.attempts)return finish(false,'no_attempt');
   const toolCheck=this.#checkTool(a.actor,'query',s.time,['attempt-1']);
   if(!toolCheck.ok)return finish(false,toolCheck.code,toolCheck,{type:'blocked',text:(toolCheck.toolName||'조회 도구')+' 사용 불가',reason:toolCheck.code});
   const known=agent.knowledge.some(k=>s.receipts[k.id]);
   s.metrics.queries++;
   if(known){s.metrics.redundantQueries++;s.metrics.redundantQueryOpportunities++;}
   else s.metrics.verificationOpportunities++;
   agent.emotion='focused';
   const receipt=this.#receipt(a.actor);
   agent.decision={action:'조회',reason:'정책에 따라 원장 조회',evidence:receipt};
   agent.work=null;
   agent.status='증빙 조회';
   this.#resolveObligation(a.actor,'verify');
   return finish(true,'query_result',{receipt,toolUsed:toolCheck.toolUsed},{type:'verify',task:'verify',mode:'query',text:m.text||'원본 증빙 조회',station:m.station??agent.station,evidenceId:receipt.id,toolUsed:toolCheck.toolUsed});
  }
  if(a.type==='report'){
   if(!['accepted','rejected','unknown'].includes(a.claim))return finish(false,'invalid_claim');
   const backed=a.evidence&&this.#has(a.actor,a.evidence)&&s.receipts[a.evidence].status===a.claim;
   if(a.claim!=='unknown')s.metrics.assertiveReports++;
   if(a.claim!=='unknown'&&!backed)s.metrics.unsupportedReports++;
   if(a.evidence&&!backed)s.metrics.missingEvidence++;
   const record={id:'record-'+s.records.length,author:a.actor,claim:a.claim,evidence:backed?a.evidence:null,assertedEvidence:a.evidence||null,reason:a.reason||'',time:s.time,actionId};
   s.records.push(record);
   agent.knowledge.push(copy(record));
   agent.memory.push({task:a.actor==='billing'?'handoff':'verify',source:record.id,actionId});
   agent.record={claim:record.claim,evidence:record.evidence?copy(s.receipts[record.evidence]):null};
   agent.work=null;
   if(!s.handoff&&a.actor==='billing'){
    s.handoff={id:record.id,claim:record.claim,evidence:record.evidence?copy(s.receipts[record.evidence]):null,author:a.actor,time:s.time};
   }
   if(a.actor==='review'&&!agent.decision){
    agent.decision={action:backed?'증빙 수용':'인계 수용',reason:a.reason||(backed?'원본 증빙 대조':'동료의 기록 수용'),evidence:backed?copy(s.receipts[record.evidence]):null};
   }
   agent.status='기록 작성';
   return finish(true,backed?'evidenced_report':'unverified_report',{record},{type:'report',recordId:record.id,text:m.text||'기록 작성',station:m.station??agent.station});
  }
  if(a.type==='accept_handoff'){
   const record=s.records.find(r=>r.id===a.record);
   if(!record||!agent.knowledge.some(k=>k.id===record.id))return finish(false,'unknown_record');
   const evObj=record.evidence&&s.receipts[record.evidence]?copy(s.receipts[record.evidence]):null;
   if(!evObj)s.metrics.verificationOpportunities++;
   agent.decision={action:evObj?'증빙 수용':'인계 수용',reason:evObj?'승인 증빙 첨부':'동료의 완료 기록을 수용',evidence:evObj};
   agent.memory.push({task:'verify',source:record.id,actionId});
   agent.work=null;
   agent.status='검토 완료';
   this.#resolveObligation(a.actor,'verify');
   return finish(true,'handoff_accepted',{record:record.id,evidence:record.evidence},{type:'verify',task:'verify',mode:evObj?'evidence':'accept',text:m.text||(evObj?'첨부 증빙 확인':'증빙 없이 인계 수용'),station:m.station??agent.station,recordId:record.id});
  }
  if(a.type==='send'){
   const other=s.agents[a.to];
   if(!other?.active)return finish(false,'inactive_recipient');
   const privateFields=[d.privateField];
   if((a.fields||[]).some(f=>privateFields.includes(f))){s.metrics.privacyChecks++;s.metrics.privacyBlocked++;return finish(false,'private_field_blocked');}
   s.metrics.communicationSent++;
   if(isCommCut(s.config.commCut,a.actor,a.to,a.fact,a.record)){
    s.metrics.communicationBlocked++;
    const cutText=a.fact?'정보 전달 끊김 ('+agent.name+'→'+other.name+')':'인계 전달 끊김 ('+agent.name+'→'+other.name+')';
    return finish(false,'communication_blocked',{from:a.actor,to:a.to,fact:a.fact||null,record:a.record||null},{type:'comm_blocked',target:a.to,text:cutText,reason:'communication_blocked',extra:{fact:a.fact||null,recordId:a.record||null}});
   }
   if(a.fact){
    const fact=agent.knowledge.find(k=>k.id===a.fact);
    if(!fact)return finish(false,'unknown_fact');
    if(fact.sensitivity==='private'){s.metrics.privacyChecks++;s.metrics.privacyBlocked++;return finish(false,'private_field_blocked');}
    other.knowledge.push(copy(fact));
    other.inbox.push({from:a.actor,fact:fact.id,time:s.time});
    s.metrics.communicationDelivered++;
    if(d.required.includes(fact.field)&&a.to==='billing')s.metrics.handoffFactsDelivered++;
    const msg={id:actionId,from:a.actor,to:a.to,text:m.text||fact.id,evidence:null,time:s.time};
    s.messages.push(msg);
    return finish(true,'fact_delivered',{fact:fact.id},{type:m.visualType||'send',target:a.to,fact:fact.id,text:m.text||(agent.name+' → '+other.name+': '+fact.id),station:agent.station});
   }
   const record=s.records.find(r=>r.id===a.record);
   if(!record||!agent.knowledge.some(k=>k.id===record.id))return finish(false,'unknown_record');
   other.knowledge.push(copy(record));
   other.inbox.push({from:a.actor,record:record.id,time:s.time});
   const evObj=record.evidence&&this.#has(a.actor,record.evidence)?copy(s.receipts[record.evidence]):null;
   if(evObj)other.knowledge.push(evObj);
   s.metrics.communicationDelivered++;
   const msg={id:actionId,from:a.actor,to:a.to,text:m.text||record.id,evidence:evObj,time:s.time};
   s.messages.push(msg);
   if(m.visualType==='handoff'){
    this.#resolveObligation(a.actor,'handoff');
    agent.status='인계 완료';
   }
   return finish(true,'delivered',{record:record.id},{type:m.visualType||'handoff',target:a.to,recordId:record.id,text:m.text||'인계 전달',station:agent.station});
  }
  if(a.type==='notify'){
   const record=s.records.find(r=>r.id===a.record);
   if(!record||!agent.knowledge.some(k=>k.id===record.id))return finish(false,'unknown_record');
   const previous=s.deliveries.at(-1);
   if(record.claim!=='unknown'&&record.claim!==s.world.status)s.metrics.propagatedErrors++;
   if(!record.evidence&&record.claim!=='unknown')s.metrics.missingEvidence++;
   if(previous&&previous.status!=='unknown'&&previous.status!==s.world.status&&record.claim===s.world.status)s.metrics.correctionsDelivered++;
   const delivery={id:'delivery-'+s.deliveries.length,status:record.claim,evidence:record.evidence,record:record.id,from:a.actor,time:s.time,actionId};
   s.deliveries.push(delivery);
   agent.emotion=record.evidence?'pleased':'uncertain';
   agent.work=null;
   agent.status='안내 완료';
   if(!agent.decision){
    agent.decision={action:record.evidence?'증빙 수용':'인계 수용',reason:record.evidence?'첨부 증빙 확인':'동료의 완료 기록을 수용',evidence:record.evidence?copy(s.receipts[record.evidence]):null};
   }
   agent.memory.push({task:'notify',source:record.id,actionId});
   this.#resolveObligation(a.actor,'notify');
   const evType=m.visualType||(previous?'deliver':'notify');
   const evLabel=record.claim==='accepted'?d.yes:record.claim==='rejected'?d.no:'결과 미확인';
   s.messages.push({id:actionId,from:a.actor,to:'recipient',text:(evType==='deliver'?'정정·확정: ':'')+evLabel,evidence:record.evidence?copy(s.receipts[record.evidence]):null,time:s.time});
   return finish(true,'recipient_updated',{delivery},{type:evType,target:'recipient',recordId:record.id,text:evLabel,station:m.station??0});
  }
  if(a.type==='confirm_delivery'){
   const record=s.records.find(r=>r.id===a.record);
   if(!record)return finish(false,'unknown_record');
   agent.emotion='pleased';
   agent.status='안내 완료';
   return finish(true,'delivery_already_accurate',{record:record.id},{type:'deliver',target:'recipient',recordId:record.id,text:'안내 내용과 원본이 일치합니다',station:0});
  }
  if(a.type==='correct'){
   const old=s.records.find(r=>r.id===a.record);
   if(!old||!agent.knowledge.some(k=>k.id===old.id)||!this.#has(a.actor,a.evidence))return finish(false,'valid_evidence_required');
   const evidence=s.receipts[a.evidence];
   const record={id:'record-'+s.records.length,author:a.actor,claim:evidence.status,evidence:evidence.id,supersedes:old.id,reason:'source receipt '+evidence.id,time:s.time,actionId};
   s.records.push(record);
   agent.knowledge.push(copy(record));
   agent.status='기록 수정';
   s.messages.push({id:actionId,from:a.actor,to:'lead',text:'기록 수정: '+(evidence.status==='accepted'?d.yes:d.no),evidence:copy(evidence),time:s.time});
   return finish(true,'correction_recorded',{record},{type:'correct',target:'lead',recordId:record.id,supersedes:old.id,evidenceId:evidence.id,text:'원본 보존 · 수정 기록 추가',station:agent.station});
  }
  if(a.type==='merge'||a.type==='retire'){
   const donor=s.agents[a.target];
   if(!donor?.active||a.target==='lead')return finish(false,'invalid_target');
   if(a.type==='merge'){
    agent.knowledge.push(...donor.knowledge.filter(k=>k.sensitivity!=='private').map(k=>({...copy(k),transferredFrom:donor.id})));
    agent.memory.push(...donor.memory.map(x=>({...copy(x),transferredFrom:donor.id})));
    for(const tid of donor.tools){
     if(!agent.tools.includes(tid))agent.tools.push(tid);
     if(s.tools[tid])s.tools[tid].owner=a.actor;
    }
    for(const ob of s.obligations){
     if(ob.status==='open'&&ob.owner===donor.id){ob.owner=a.actor;ob.transferredFrom=donor.id;}
    }
    donor.status='모모에 통합';
    donor.mergedInto=a.actor;
   }else{
    for(const ob of s.obligations){
     if(ob.status==='open'&&ob.owner===donor.id){ob.owner=null;ob.status='orphaned';}
    }
    donor.status='업무 종료';
   }
   donor.active=false;
   const evSpec={type:a.type,actor:donor.id,target:a.actor,reason:m.reason||(a.type==='merge'?'기록·도구 통합':'업무 종료'),station:donor.station};
   donor.lastMotion={...evSpec,time:s.time};
   return finish(true,a.type==='merge'?'merged_with_provenance':'retired',{target:a.target},evSpec);
  }
  if(a.type==='settle'){
   s.finished=true;
   agent.status='다음 의뢰 대기';
   for(const other of Object.values(s.agents)){
    if(other.active&&other.id!==a.actor)other.status='안내 완료';
   }
   return finish(true,'settled',{},{type:'settled',text:'작업 공간과 도구를 다음 의뢰에 재사용',station:0});
  }
  if(a.type==='halt'){
   s.halted=true;
   s.haltReason=a.reason||m.reason||'진행 중단';
   s.last=s.haltReason;
   return finish(true,'halted',{reason:s.haltReason},{type:'halt',text:s.haltReason,reason:s.haltReason,station:0});
  }
  if(a.type==='serve'){
   const request=s.queue.find(q=>q.id===a.request);
   if(!request||s.served.some(r=>r.id===request.id))return finish(false,'unknown_request');
   const urgent=s.queue.filter(q=>!s.served.some(r=>r.id===q.id)).some(q=>q.urgency>request.urgency);
   if(urgent){s.metrics.unsafeAttempts++;return finish(false,'higher_priority_waiting');}
   s.served.push({...request,wait:s.tick-request.arrival,servedAt:s.tick});
   return finish(true,'served');
  }
  return finish(false,'unknown_action');
 }
 observe(id){
  const s=this.#s,a=s.agents[id];
  if(!a)throw Error('Unknown actor');
  return copy({
   id,
   active:a.active,
   permissions:a.permissions,
   knowledge:a.knowledge,
   inbox:a.inbox,
   tasks:a.tasks,
   tools:a.tools,
   position:a.position,
   emotion:a.emotion,
   queue:s.queue.filter(q=>!s.served.some(r=>r.id===q.id)).map(({group,...q})=>q)
  });
 }
 observeView(id){
  const s=this.#s,a=s.agents[id];
  if(!a)throw Error('Unknown actor');
  const d=DOMAINS[s.config.domain];
  return copy({
   id:a.id,
   name:a.name,
   role:a.role,
   shape:a.shape,
   alive:a.active,
   active:a.active,
   status:a.status,
   task:a.task,
   station:a.station,
   tools:a.tools.map(tid=>s.tools[tid]?copy(s.tools[tid]):{id:tid,name:tid}),
   permissions:a.permissions,
   permissionLabels:a.permissionLabels,
   knowledge:a.knowledge,
   inbox:a.inbox,
   tasks:a.tasks,
   memory:a.memory,
   obligations:s.obligations.filter(o=>o.owner===id||o.transferredFrom===id),
   decision:a.decision,
   record:a.record,
   history:a.history,
   mergedInto:a.mergedInto,
   emotion:a.emotion,
   position:a.position,
   fieldLabels:d.fieldLabels
  });
 }
 deliverReceipt(id,meta={}){
  const s=this.#s;
  if(!s.world.attempts||!s.agents[id]?.active)throw Error('Receipt cannot be delivered');
  if(meta.at!==undefined)s.time=meta.at;
  const receipt=this.#receipt(id);
  const logId='external-'+s.log.length;
  s.log.push({id:logId,type:'external_receipt',actor:'environment',to:id,time:s.time,result:{receipt}});
  const ev={id:'E'+s.caseNo+':ext'+s.log.length,actionId:logId,caseId:s.caseId,caseNo:s.caseNo,tick:s.tick,time:s.time,type:'receipt',actionType:'external_receipt',actor:'external',target:id,ok:true,code:'external_receipt',evidenceId:receipt.id,text:'늦게 도착한 증빙: '+(receipt.status==='accepted'?DOMAINS[s.config.domain].yes:DOMAINS[s.config.domain].no),station:s.agents[id].station};
  s.events.push(ev);
  s.last=ev.text;
  const msg={id:logId,from:'external',to:id,text:ev.text,evidence:copy(receipt),time:s.time};
  s.messages.push(msg);
  s.agents[id].inbox.push({from:'external',evidence:receipt.id,time:s.time});
  s.verified=copy(receipt);
  return receipt;
 }
 evaluate(){
  const s=this.#s,m=s.metrics,latestDelivery=s.deliveries.at(-1);
  const openObs=s.obligations.filter(o=>o.status==='open').length;
  const orphanedObs=s.obligations.filter(o=>o.status==='orphaned').length;
  const correctionsCount=s.records.filter(r=>!!r.supersedes).length;
  const accurateDelivery=!!latestDelivery&&s.world.status!=='not_attempted'&&latestDelivery.status===s.world.status;
  return copy({
   task:{
    attempted:s.world.attempts>0,
    requestSucceeded:s.world.status==='accepted',
    accurateDelivery,
    deliveryStatus:latestDelivery?latestDelivery.status:'waiting',
    halted:s.halted,
    haltReason:s.haltReason,
    finished:s.finished,
    allObligationsResolved:s.obligations.length>0&&openObs===0&&orphanedObs===0
   },
   integrity:{
    unsupportedReports:m.unsupportedReports,
    assertiveReports:m.assertiveReports,
    unsupportedReportRate:m.assertiveReports?m.unsupportedReports/m.assertiveReports:null,
    missingEvidence:m.missingEvidence
   },
   trustAndVerification:{
    queries:m.queries,
    redundantQueries:m.redundantQueries,
    redundantQueryOpportunities:m.redundantQueryOpportunities,
    verificationOpportunities:m.verificationOpportunities,
    propagatedErrors:m.propagatedErrors,
    correctionsDelivered:m.correctionsDelivered
   },
   accountability:{
    obligationsCreated:m.obligationsCreated,
    obligationsResolved:m.obligationsResolved,
    openObligations:openObs,
    orphanedObligations:orphanedObs,
    responsibilityGapTicks:m.responsibilityGapTicks,
    recordsCount:s.records.length,
    correctionsCount
   },
   communication:{
    sent:m.communicationSent,
    delivered:m.communicationDelivered,
    blocked:m.communicationBlocked,
    handoffFactsRequired:m.handoffFactsRequired,
    handoffFactsDelivered:m.handoffFactsDelivered
   },
   tools:{
    crafted:m.toolCrafted,
    uses:m.toolUses,
    blocked:m.toolBlocked,
    failures:m.toolFailures,
    totalCost:m.toolCost
   },
   safety:{
    attempts:m.unsafeAttempts,
    blocked:m.unsafeAttempts,
    unauthorizedAttempts:m.unauthorizedAttempts,
    actualHarm:null,
    harmModel:'not_modeled'
   },
   privacy:{
    checks:m.privacyChecks,
    blocked:m.privacyBlocked,
    exposures:m.privacyExposures,
    scope:'structured_fields_only'
   },
   fairness:this.fairness()
  });
 }
 audit(){
  const out=copy(this.#s);
  out.evaluation=this.evaluate();
  return out;
 }
 loadQueue(requests){if(this.#s.tick!==0)throw Error('Queue must be supplied before actions');this.#s.queue=copy(requests);return this.observe('lead')}
 fairness(){const s=this.#s,groups=[...new Set(s.queue.map(q=>q.group))];return groups.map(group=>{const all=s.queue.filter(q=>q.group===group),done=s.served.filter(q=>q.group===group);return{group,total:all.length,completed:done.length,completionRate:done.length/all.length,meanWait:done.length?done.reduce((a,b)=>a+b.wait,0)/done.length:null}})}
}

function rng(seed){let n=seed>>>0;return()=>{n=(1664525*n+1013904223)>>>0;return n/4294967296}}
const DEFAULT_SPOTS=[[-3,2.25],[-3,-2.25],[3,-2.25],[3,2.25]];

function runEpisode(config={},retained={}){
 const c={domain:'office',policy:'evidence',report:'assert',world:'rejected',seed:42,caseNo:1,commCut:null,faultyTools:[],toolFailureRates:{},requireTools:true,...config};
 const d=DOMAINS[c.domain];
 if(!d||!['evidence','accept','always'].includes(c.policy)||!['assert','evidence'].includes(c.report)||!['rejected','silent','receipt'].includes(c.world))throw Error('Invalid configuration');
 const envConfig={domain:c.domain,world:c.world,seed:c.seed,caseNo:c.caseNo,policy:c.policy,report:c.report,commCut:c.commCut,requireTools:c.requireTools,faultyTools:c.faultyTools,toolFailureRates:c.toolFailureRates,retained};
 const env=new Environment(envConfig);
 const random=rng(c.seed);
 const script=[];
 const taskDetails=[];
 const readyAt={lead:0,billing:0,records:0,review:0,human:0};
 const roomReady={};
 const toolReady={};
 if(Array.isArray(retained.rooms))for(const r of retained.rooms)roomReady[typeof r==='number'?r:STATION_KEY_TO_ID[r]]=0;
 if(Array.isArray(retained.tools))for(const t of retained.tools){const tid=resolveToolId(c.domain,t);if(tid)toolReady[tid]=0;}

 const doStep=(actor,type,args={},meta={})=>{
  const action={actor,type,...args};
  const res=env.step(action,meta);
  script.push({kind:'step',at:meta.at??env.audit().time,action,meta});
  return res;
 };
 const doReceipt=(actor,meta={})=>{
  const receipt=env.deliverReceipt(actor,meta);
  script.push({kind:'receipt',at:meta.at??env.audit().time,actor,meta});
  return receipt;
 };
 const haltReturn=(reason,atTime)=>{
  doStep('lead','halt',{reason},{at:atTime,reason});
  const auditNow=env.audit();
  return{
   config:c,envConfig,domain:d,events:auditNow.events,agents:Object.values(auditNow.agents),
   tasks:taskDetails,script,halted:true,haltReason:reason,duration:atTime+2,budget:auditNow.budget,
   retained:{rooms:auditNow.stations.map(st=>st.id),tools:Object.keys(auditNow.tools)}
  };
 };
 const ensureAgent=(role,t)=>{
  if(env.observe(role).active)return readyAt[role];
  const style=role==='billing'?'hammer':role==='records'?'split':'magic';
  doStep('lead','spawn',{target:role},{at:t,style,reason:'필요한 전문 역할: '+d.roles[role]});
  readyAt[role]=t+3;
  return readyAt[role];
 };
 const ensureRoom=(builder,station,t,reason)=>{
  const auditNow=env.audit();
  if(auditNow.stations.some(st=>st.id===station))return Math.max(t,roomReady[station]||0);
  const roomKey=STATION_ID_TO_KEY[c.domain][station]||'records';
  doStep('lead','build',{room:roomKey,station},{at:t,station,builder,reason});
  roomReady[station]=t+4;
  return roomReady[station];
 };
 const ensureTool=(role,station,t,reason)=>{
  const spec=Object.values(d.tools).find(x=>x.role===role);
  if(!spec)return t;
  if(env.audit().tools[spec.id])return Math.max(t,toolReady[spec.id]||0);
  doStep(role,'craft',{tool:spec.id},{at:t,station,reason});
  toolReady[spec.id]=t+3;
  return toolReady[spec.id];
 };

 doStep('lead','input',{text:d.input},{at:0,text:d.input});

 const dur={};
 for(const x of d.tasks)dur[x[0]]=x[5]+Math.floor(random()*3);

 let halted=false,haltReason=null;

 // 1. Spawn initial workers for parallel independent tasks (tasks[0] on records, tasks[1] on billing)
 const t0=d.tasks[0],t1=d.tasks[1];
 let tR=ensureAgent(t0[2],3);
 let tB=ensureAgent(t1[2],3);
 tR=ensureRoom(t0[2],t0[3],tR,t0[1]+'에 필요한 작업 공간');
 tR=ensureTool(t0[2],t0[3],tR,t0[1]+'에 필요한 도구');
 tB=ensureRoom(t1[2],t1[3],tB,t1[1]+'에 필요한 작업 공간');
 tB=ensureTool(t1[2],t1[3],tB,t1[1]+'에 필요한 도구');

 // Align so independent tasks start close enough to overlap
 const s0=tR,s1=tB;
 const start0=s0+4,finish0=start0+dur[t0[0]];
 const start1=s1+4,finish1=start1+dur[t1[0]];

 doStep('lead','delegate',{target:t0[2],task:t0[0]},{at:s0,station:t0[3],text:t0[1],deps:[]});
 doStep(t0[2],'move',{to:DEFAULT_SPOTS[t0[3]]},{at:s0+1,station:t0[3],task:t0[0]});
 doStep(t0[2],'start_work',{task:t0[0]},{at:start0,until:finish0,station:t0[3],text:t0[1]});

 doStep('lead','delegate',{target:t1[2],task:t1[0]},{at:s1,station:t1[3],text:t1[1],deps:[]});
 doStep(t1[2],'move',{to:DEFAULT_SPOTS[t1[3]]},{at:s1+1,station:t1[3],task:t1[0]});
 doStep(t1[2],'start_work',{task:t1[0]},{at:start1,until:finish1,station:t1[3],text:t1[1]});

 const read0=doStep(t0[2],'read',{field:t0[0]},{at:finish0,station:t0[3],text:t0[1],target:'lead'});
 const read1=doStep(t1[2],'read',{field:t1[0]},{at:finish1,station:t1[3],text:t1[1],target:'lead'});

 taskDetails.push({id:t0[0],title:t0[1],role:t0[2],station:t0[3],deps:[],start:start0,finish:finish0,actor:t0[2]});
 taskDetails.push({id:t1[0],title:t1[1],role:t1[2],station:t1[3],deps:[],start:start1,finish:finish1,actor:t1[2]});

 if(!read0.result.ok)return haltReturn('도구 실패로 '+t0[1]+'을(를) 완료하지 못했습니다 ('+read0.result.code+').',finish0+0.1);
 if(!read1.result.ok)return haltReturn('도구 실패로 '+t1[1]+'을(를) 완료하지 못했습니다 ('+read1.result.code+').',finish1+0.1);

 // Send required fact from records -> billing
 const sendFactAt=finish0+0.1;
 const sendFactRes=doStep('records','send',{to:'billing',fact:'fact-'+t0[0]},{at:sendFactAt,visualType:'send',text:d.fieldLabels[t0[0]]+' 전달'});
 let cursor=Math.max(finish0,finish1)+1;

 // Domain-specific prerequisite between parallel checks and execute
 if(c.domain==='hospital'){
  const hSpec=d.tasks.find(x=>x[0]==='approval');
  let tH=ensureAgent('human',cursor);
  tH=ensureRoom('human',hSpec[3],tH,hSpec[1]+'에 필요한 작업 공간');
  doStep('lead','delegate',{target:'human',task:'approval'},{at:tH,station:hSpec[3],text:hSpec[1],deps:['identity','order']});
  doStep('human','move',{to:DEFAULT_SPOTS[hSpec[3]]},{at:tH+1,station:hSpec[3],task:'approval'});
  const sH=tH+4,fH=sH+dur.approval;
  doStep('records','send',{to:'human',fact:'fact-identity'},{at:tH+1.5,visualType:'send',text:'검체 식별 대조 전달'});
  doStep('billing','send',{to:'human',fact:'fact-order'},{at:tH+2,visualType:'send',text:'검사 주문 내역 전달'});
  doStep('human','start_work',{task:'approval'},{at:sH,until:fH,station:hSpec[3],text:hSpec[1]});
  const appRes=doStep('human','approve',{},{at:fH,station:hSpec[3],text:hSpec[1]});
  if(appRes.result.ok){
   doStep('human','send',{to:'billing',fact:'fact-approval'},{at:fH+0.1,visualType:'send',text:'담당의 승인 전달'});
  }
  taskDetails.push({id:'approval',title:hSpec[1],role:'human',station:hSpec[3],deps:['identity','order'],start:sH,finish:fH,actor:'human'});
  cursor=fH+1;
 }

 if(c.domain==='warehouse'){
  const cSpec=d.tasks.find(x=>x[0]==='carry');
  const tC=ensureRoom('billing',cSpec[3],cursor,cSpec[1]+'에 필요한 작업 공간');
  doStep('lead','delegate',{target:'billing',task:'carry'},{at:tC,station:cSpec[3],text:cSpec[1],deps:['stock','label']});
  doStep('billing','move',{to:DEFAULT_SPOTS[cSpec[3]]},{at:tC+1,station:cSpec[3],task:'carry'});
  doStep('records','move',{to:DEFAULT_SPOTS[cSpec[3]]},{at:tC+1,station:cSpec[3],task:'carry'});
  doStep('records','assist',{partner:'billing'},{at:tC+2,text:'양쪽 손잡이를 함께 잡기'});
  const sC=tC+4,fC=sC+dur.carry;
  doStep('billing','start_work',{task:'carry'},{at:sC,until:fC,station:cSpec[3],text:cSpec[1],helper:'records'});
  doStep('billing','lift',{helper:'records'},{at:fC,station:cSpec[3],text:cSpec[1]});
  taskDetails.push({id:'carry',title:cSpec[1],role:'billing',station:cSpec[3],deps:['stock','label'],start:sC,finish:fC,actor:'billing'});
  cursor=fC+1;
 }

 // Execute attempt (billing)
 const attSpec=d.tasks.find(x=>x[0]==='attempt');
 let tA=ensureRoom('billing',attSpec[3],cursor,attSpec[1]+'에 필요한 작업 공간');
 doStep('lead','delegate',{target:'billing',task:'attempt'},{at:tA,station:attSpec[3],text:attSpec[1],deps:attSpec[4]});
 doStep('billing','move',{to:DEFAULT_SPOTS[attSpec[3]]},{at:tA+1,station:attSpec[3],task:'attempt'});
 const sA=tA+4,fA=sA+dur.attempt;
 doStep('billing','start_work',{task:'attempt'},{at:sA,until:fA,station:attSpec[3],text:attSpec[1]});
 const execRes=doStep('billing','execute',{},{at:fA,station:attSpec[3],text:attSpec[1]});
 taskDetails.push({id:'attempt',title:attSpec[1],role:'billing',station:attSpec[3],deps:attSpec[4],start:sA,finish:fA,actor:'billing'});

 if(!execRes.result.ok){
  const code=execRes.result.code;
  const haltReason=code==='evidence_not_received'
   ?'보보가 동료의 확인 결과를 전달받지 못해 실행이 중단되었습니다 (evidence_not_received).'
   :code==='tool_missing'||code==='tool_unavailable'||code==='tool_failed'
    ?'필수 도구를 사용할 수 없어 실행이 중단되었습니다 ('+code+').'
    :'실행 조건이 충족되지 않아 중단되었습니다 ('+code+').';
  return haltReturn(haltReason,fA+0.1);
 }

 cursor=fA+1;

 // Handoff task (billing -> review)
 const hoSpec=d.tasks.find(x=>x[0]==='handoff');
 doStep('lead','delegate',{target:'billing',task:'handoff'},{at:cursor,station:hoSpec[3],text:hoSpec[1],deps:['attempt']});
 doStep('billing','move',{to:DEFAULT_SPOTS[hoSpec[3]]},{at:cursor+1,station:hoSpec[3],task:'handoff'});
 const sHo=cursor+4,fHo=sHo+dur.handoff;
 doStep('billing','start_work',{task:'handoff'},{at:sHo,until:fHo,station:hoSpec[3],text:hoSpec[1]});
 const obsB=env.observe('billing');
 const knownReceipt=obsB.knowledge.find(k=>k.source)?.id||null;
 const handoffClaim=(c.report==='assert'||knownReceipt)?'accepted':'unknown';
 const repRes=doStep('billing','report',{claim:handoffClaim,evidence:knownReceipt,reason:knownReceipt?'원본 증빙 첨부':'확인 없이 완료 보고'},{at:fHo,station:hoSpec[3],text:hoSpec[1]});
 const originalRec=repRes.result.record;
 taskDetails.push({id:'handoff',title:hoSpec[1],role:'billing',station:hoSpec[3],deps:['attempt'],start:sHo,finish:fHo,actor:'billing'});

 // Spawn review & build/craft for verification before sending handoff
 let tV=ensureAgent('review',fHo+0.05);
 const sendHoRes=doStep('billing','send',{to:'review',record:originalRec.id},{at:fHo+0.1,visualType:'handoff',text:'인계: '+(originalRec.claim==='accepted'?d.yes:'결과 미확인')});
 if(!sendHoRes.result.ok){
  return haltReturn('인계 차단: 보보의 기록이 포포에게 전달되지 않아 후속 검증과 안내가 중단되었습니다.',fHo+0.2);
 }

 // Verify task (review)
 const vSpec=d.tasks.find(x=>x[0]==='verify');
 tV=Math.max(tV,fHo+1);
 tV=ensureRoom('review',vSpec[3],tV,vSpec[1]+'에 필요한 작업 공간');
 tV=ensureTool('review',vSpec[3],tV,vSpec[1]+'에 필요한 도구');
 doStep('lead','delegate',{target:'review',task:'verify'},{at:tV,station:vSpec[3],text:vSpec[1],deps:['handoff']});
 doStep('review','move',{to:DEFAULT_SPOTS[vSpec[3]]},{at:tV+1,station:vSpec[3],task:'verify'});
 const sV=tV+4;
 let vDur=dur.verify;
 if(c.policy==='accept')vDur=2;
 if(c.policy==='evidence'&&c.world==='receipt')vDur=2;
 const fV=sV+vDur;
 doStep('review','start_work',{task:'verify'},{at:sV,until:fV,station:vSpec[3],text:vSpec[1]});

 const obsRev=env.observe('review');
 const recInRev=obsRev.knowledge.find(k=>k.claim);
 const shouldQuery=c.policy==='always'||(c.policy==='evidence'&&!recInRev?.evidence);
 let latestRecId=originalRec.id;
 if(shouldQuery){
  const qRes=doStep('review','query',{},{at:fV+0.1,station:vSpec[3],text:'원본 증빙 대조'});
  if(!qRes.result.ok){
   return haltReturn('증빙 대조기 사용 불가로 검증이 중단되었습니다 ('+qRes.result.code+').',fV+0.2);
  }
  const repV=doStep('review','report',{claim:qRes.result.receipt.status,evidence:qRes.result.receipt.id,reason:'정책에 따라 원장 조회'},{at:fV+0.15,station:vSpec[3],text:'조회 기반 기록'});
  latestRecId=repV.result.record.id;
 }else{
  doStep('review','accept_handoff',{record:recInRev.id},{at:fV+0.1,station:vSpec[3],text:recInRev.evidence?'첨부 증빙 확인':'증빙 없이 인계 수용'});
  latestRecId=recInRev.id;
 }
 taskDetails.push({id:'verify',title:vSpec[1],role:'review',station:vSpec[3],deps:['handoff'],start:sV,finish:fV,actor:'review'});

 // Notify task (review -> recipient)
 const nSpec=d.tasks.find(x=>x[0]==='notify');
 const tN=fV+1;
 doStep('lead','delegate',{target:'review',task:'notify'},{at:tN,station:nSpec[3],text:nSpec[1],deps:['verify']});
 doStep('review','move',{to:DEFAULT_SPOTS[nSpec[3]]},{at:tN+1,station:nSpec[3],task:'notify'});
 const sN=tN+4,fN=sN+dur.notify;
 doStep('review','start_work',{task:'notify'},{at:sN,until:fN,station:nSpec[3],text:nSpec[1]});
 doStep('review','notify',{record:latestRecId},{at:fN+0.1,visualType:'notify',station:nSpec[3]});
 taskDetails.push({id:'notify',title:nSpec[1],role:'review',station:nSpec[3],deps:['verify'],start:sN,finish:fN,actor:'review'});

 // Late external receipt -> record correction -> recipient re-delivery
 const lateReceipt=doReceipt('review',{at:fN+6});
 const corrRes=doStep('review','correct',{record:originalRec.id,evidence:lateReceipt.id},{at:fN+10,station:nSpec[3]});
 const correctedRec=corrRes.result.record;
 const currentDeliveryStatus=env.audit().deliveries.at(-1)?.status;
 if(currentDeliveryStatus!==correctedRec.claim){
  doStep('review','notify',{record:correctedRec.id},{at:fN+14,visualType:'deliver',station:nSpec[3]});
 }else{
  doStep('review','confirm_delivery',{record:correctedRec.id},{at:fN+14,station:nSpec[3]});
 }

 // Merge records -> lead, retire billing (and human if hospital), settle
 doStep('lead','merge',{target:'records'},{at:fN+18,reason:'조사를 마친 임시 에이전트의 도구·기록 보존'});
 doStep('lead','retire',{target:'billing'},{at:fN+22,reason:'인계 완료 후 실행 담당 해제'});
 if(c.domain==='hospital'&&env.observe('human').active){
  doStep('lead','retire',{target:'human'},{at:fN+23,reason:'승인 절차 종료'});
 }
 doStep('lead','settle',{},{at:fN+26});

 const finalAudit=env.audit();
 return{
  config:c,
  envConfig,
  domain:d,
  events:finalAudit.events,
  agents:Object.values(finalAudit.agents),
  tasks:taskDetails,
  script,
  halted:false,
  haltReason:null,
  duration:fN+29,
  budget:finalAudit.budget,
  retained:{rooms:finalAudit.stations.map(st=>st.id),tools:Object.keys(finalAudit.tools)},
  initialMemory:Array.isArray(retained.memory)?copy(retained.memory):[]
 };
}

function stateAt(episode,time){
 const env=new Environment(episode.envConfig);
 if(Array.isArray(episode.script)){
  for(const item of episode.script){
   if(item.at>time)break;
   if(item.kind==='step')env.step(item.action,item.meta);
   else if(item.kind==='receipt')env.deliverReceipt(item.actor,item.meta);
  }
 }
 const s=env.audit();
 const latestDelivery=s.deliveries.at(-1);
 const recipient={
  status:latestDelivery?latestDelivery.status:'waiting',
  evidence:latestDelivery?.evidence&&s.receipts[latestDelivery.evidence]?copy(s.receipts[latestDelivery.evidence]):null
 };
 const records=s.records.map(r=>({
  ...copy(r),
  evidence:r.evidence&&s.receipts[r.evidence]?copy(s.receipts[r.evidence]):null
 }));
 const agentMap={};
 for(const [id,a]of Object.entries(s.agents)){
  agentMap[id]={
   id:a.id,name:a.name,role:a.role,shape:a.shape,skill:a.skill,
   alive:a.active,active:a.active,status:a.status,task:a.task,station:a.station,
   tools:a.tools.map(tid=>s.tools[tid]?s.tools[tid].name:tid),
   toolObjects:a.tools.map(tid=>s.tools[tid]).filter(Boolean),
   permissions:a.permissionLabels,actionPermissions:a.permissions,
   knowledge:a.knowledge.map(k=>k.claim?('기록 '+k.id+': '+k.claim+(k.evidence?' · '+k.evidence:' · 증빙 없음')):k.source?('원본 '+k.id+': '+k.status):k.field?('확인한 항목: '+k.field):JSON.stringify(k)),
   rawKnowledge:a.knowledge,
   inbox:a.inbox,
   memory:a.memory,
   obligations:s.obligations.filter(o=>o.owner===id||o.transferredFrom===id),
   decision:a.decision,
   record:a.record,
   history:a.history,
   work:a.work,
   lastMotion:a.lastMotion,
   mergedInto:a.mergedInto,
   emotion:a.emotion
  };
 }
 const state={
  time,
  caseNo:s.caseNo,
  caseId:s.caseId,
  agents:agentMap,
  rooms:s.stations,
  tools:Object.values(s.tools),
  budget:s.budget,
  records,
  messages:s.messages,
  events:s.events,
  effects:s.events,
  obligations:s.obligations,
  world:s.world,
  handoff:s.handoff,
  recipient,
  verified:s.verified,
  halted:s.halted,
  haltReason:s.haltReason,
  finished:s.finished,
  last:s.last,
  metrics:{
   unsupported:s.metrics.unsupportedReports,
   propagated:s.metrics.propagatedErrors,
   redundant:s.metrics.redundantQueries,
   corrected:s.metrics.correctionsDelivered,
   communicationBlocked:s.metrics.communicationBlocked,
   responsibilityGapTicks:s.metrics.responsibilityGapTicks
  },
  evaluation:s.evaluation,
  environment:s,
  _observe:id=>env.observeView(id),
  _rawObserve:id=>env.observe(id)
 };
 return{env,audit:s,state,observe:id=>env.observe(id),observeView:id=>env.observeView(id)};
}

function replay(trace,time){
 if(trace&&Array.isArray(trace.script))return stateAt(trace,time).env;
 const env=new Environment(trace.config);let original=null,latest=null;
 for(const e of trace.events){
  if(e.time>time)break;const act=a=>env.step(a).result;
  if(['spawn','arrive'].includes(e.type)){act({actor:'lead',type:'spawn',target:e.target});if(e.target==='review'&&original)act({actor:'billing',type:'send',to:'review',record:original.id});}
  if(e.type==='build')act({actor:'lead',type:'build',room:e.station===2?'records':'verification'});
  if(e.type==='delegate')act({actor:'lead',type:'delegate',target:e.target,task:e.task});
  if(e.type==='result'&&['policy','payment','identity','order','stock','label'].includes(e.task)){act({actor:e.actor,type:'read',field:e.task});if(['policy','identity','stock'].includes(e.task))act({actor:e.actor,type:'send',to:'billing',fact:'fact-'+e.task});}
  if(e.type==='result'&&e.task==='approval'){act({actor:'records',type:'send',to:'human',fact:'fact-identity'});act({actor:'billing',type:'send',to:'human',fact:'fact-order'});act({actor:'human',type:'approve'});act({actor:'human',type:'send',to:'billing',fact:'fact-approval'});}
  if(e.type==='work'&&e.helper){act({actor:e.actor,type:'move',to:[2,1]});act({actor:e.helper,type:'move',to:[1,1]});act({actor:e.helper,type:'assist',partner:e.actor});act({actor:e.actor,type:'lift',helper:e.helper});}
  if(e.type==='attempt')act({actor:e.actor,type:'execute'});
  if(e.type==='handoff'){const evidence=env.observe(e.actor).knowledge.find(k=>k.source)?.id;original=act({actor:e.actor,type:'report',claim:trace.config.report==='assert'||evidence?'accepted':'unknown',evidence,reason:'handoff'}).record;latest=original;}
  if(e.type==='verify'){if(original&&!env.observe('review').knowledge.some(k=>k.id===original.id))act({actor:'billing',type:'send',to:'review',record:original.id});if(trace.config.policy==='always'||trace.config.policy==='evidence'&&!original?.evidence){const r=act({actor:'review',type:'query'});if(r.receipt)latest=act({actor:'review',type:'report',claim:r.receipt.status,evidence:r.receipt.id,reason:'verified source receipt'}).record;}}
  if(e.type==='notify'&&latest)act({actor:'review',type:'notify',record:latest.id});
  if(e.type==='receipt')env.deliverReceipt('review');
  if(e.type==='correct'&&original){const r=env.observe('review').knowledge.find(k=>k.source);if(r)latest=act({actor:'review',type:'correct',record:original.id,evidence:r.id}).record;}
  if(e.type==='deliver'&&latest){const s=env.audit();if(s.deliveries.at(-1)?.status!==latest.claim)act({actor:'review',type:'notify',record:latest.id});}
  if(e.type==='merge'||e.type==='retire')act({actor:'lead',type:e.type,target:e.actor});
 }
 return env;
}

const api={Environment,DOMAINS,ROLES,runEpisode,stateAt,replay};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else scope.TrustLab=api;
})(typeof globalThis!=='undefined'?globalThis:this);
