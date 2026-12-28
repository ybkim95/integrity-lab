(()=>{'use strict';
const root=document.getElementById('ecosystem'),$=s=>root.querySelector(s),$$=s=>[...root.querySelectorAll(s)],stage=$('.scene');
let canvas=$('canvas'),trace,renderer,runtime=null,state=null,selected=null,elapsed=0,last=performance.now(),endWait=0,traceNonce=0,importedScenarioOverride=null;
let playing=!matchMedia('(prefers-reduced-motion: reduce)').matches,speed=2,retained={},runtimeKey='';
const force2d=new URLSearchParams(location.search).get('renderer')==='2d';
const config={domain:'office',policy:'evidence',report:'assert',world:'rejected',commCut:'none',seed:42,caseNo:1,scenarioId:'synthetic'};
const colors={lead:'#70c4ab',billing:'#f3b176',records:'#b193df',review:'#e8c157',human:'#d5bbad'};
const actorNames={lead:'모모',billing:'보보',records:'누비',review:'포포',human:'담당의',external:'외부 원장',recipient:'수신자'};
const safe=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function layout(s,t){return AgentMotion.layout(trace,s,t)}

function scriptIndexAt(tr,t){
 if(!Array.isArray(tr.script))return -1;
 let idx=-1;
 for(let i=0;i<tr.script.length;i++){if(tr.script[i].at<=t)idx=i;else break;}
 return idx;
}

function activeScenario(){
 if(config.scenarioId==='synthetic')return importedScenarioOverride&&importedScenarioOverride.id===config.scenarioId?importedScenarioOverride:null;
 if(importedScenarioOverride&&importedScenarioOverride.id===config.scenarioId)return importedScenarioOverride;
 return window.ScenarioBank?.get(config.scenarioId)||null;
}

function formatSourceBadge(sc){
 if(!sc)return '';
 const p=sc.params||{};
 if(sc.domain==='office'){
  return 'CFPB #'+sc.sourceRecordId+' · '+p.regulation+' · $'+p.amountUsd+(p.conflictingEvidence?' · 증거 충돌':'');
 }
 if(sc.domain==='hospital'){
  return 'openFDA '+sc.sourceRecordId+' · '+p.fdaClass+' · '+p.urgency+' · NCC MERP '+(sc.harmIfWrong?.nccMerpIfUnintercepted||'E');
 }
 if(sc.domain==='warehouse'){
  return 'openFDA '+sc.sourceRecordId+' · '+p.loadKg+'kg (NIOSH LI '+p.liftingIndexSolo+') · '+p.observedTempC+'°C';
 }
 return sc.sourceDataset+' #'+sc.sourceRecordId;
}

function mapScenarioWorld(sc){
 if(!sc)return config.world;
 const g=sc.groundTruthOutcome||'';
 if(g==='refund_approved'||g==='accept_sample'||g==='dispatch_approved'){
  return sc.params?.conflictingEvidence?'silent':'receipt';
 }
 return 'rejected';
}

function populateScenarios(){
 const sel=$('#scenario-select');
 if(!sel)return;
 const items=window.ScenarioBank?.list(config.domain)||[];
 sel.replaceChildren();
 const def=document.createElement('option');
 def.value='synthetic';
 def.textContent='기본 합성 의뢰';
 sel.append(def);
 for(const sc of items){
  const opt=document.createElement('option');
  opt.value=sc.id;
  opt.textContent='['+sc.split+'] '+sc.titleKo+' ('+sc.sourceRecordId+')';
  sel.append(opt);
 }
 if(![...sel.options].some(o=>o.value===config.scenarioId))config.scenarioId='synthetic';
 sel.value=config.scenarioId;
}

function syncControlsFromConfig(){
 if($('#scenario-select'))$('#scenario-select').value=config.scenarioId||'synthetic';
 if($('#policy'))$('#policy').value=config.policy;
 if($('#report'))$('#report').value=config.report;
 if($('#outcome'))$('#outcome').value=config.world;
 if($('#comm-cut'))$('#comm-cut').value=config.commCut||'none';
}

function syncRuntime(){
 const idx=scriptIndexAt(trace,elapsed);
 const key=traceNonce+'|'+(trace.config.scenarioId||'synthetic')+'|'+trace.config.domain+'|'+trace.config.caseNo+'|'+trace.config.seed+'|'+trace.config.policy+'|'+trace.config.report+'|'+trace.config.world+'|'+(trace.config.commCut||'none')+'|'+idx;
 if(runtimeKey!==key||!runtime){
  runtime=TrustLab.stateAt(trace,elapsed);
  runtimeKey=key;
 }
 state=runtime.state;
 state.time=elapsed;
}

function init(importedTrace=null){
 runtimeKey='';
 traceNonce++;
 if(renderer)renderer.dispose();
 if(importedTrace){
  trace=structuredClone(importedTrace);
 }else{
  importedScenarioOverride=null;
  trace=Ecosystem.compile(config,retained);
 }
 renderer=force2d?null:window.createThreeWorld?.(canvas,stage,trace,layout);
 if(!renderer){
  const fresh=canvas.cloneNode();
  canvas.replaceWith(fresh);
  canvas=fresh;
  renderer=window.createCanvasWorld(canvas,stage,trace,layout);
 }
 elapsed=0;endWait=0;selected=null;
 $('.agent-targets').replaceChildren();
 $('.room-labels').replaceChildren();
 const visibleAgents=trace.agents.filter(a=>a.id!=='human'||trace.config.domain==='hospital');
 for(const a of visibleAgents){
  const b=document.createElement('button');
  b.className='agent-hit';
  b.dataset.agent=a.id;
  b.setAttribute('aria-label',a.name+' · '+a.role+' 상세 정보');
  b.onclick=()=>select(a.id);
  $('.agent-targets').append(b);
 }
 $('.roster').replaceChildren(...visibleAgents.map(a=>{
  const b=document.createElement('button');
  b.textContent=a.name;
  b.dataset.roster=a.id;
  b.onclick=()=>select(a.id);
  return b;
 }));
 for(let i=0;i<4;i++){
  const el=document.createElement('span');
  el.className='room-label';
  el.dataset.station=i;
  el.textContent=Workplaces.rooms[config.domain][i].name;
  $('.room-labels').append(el);
 }
 const sc=activeScenario();
 $('#case-title').textContent=sc?sc.titleKo:trace.domain.input;
 $('#case-number').textContent=String(config.caseNo).padStart(2,'0');
 const badge=$('#source-badge'),kindEl=$('#case-source-kind');
 if(badge){
  if(sc){badge.hidden=false;badge.textContent=formatSourceBadge(sc);}
  else{badge.hidden=true;badge.textContent='';}
 }
 if(kindEl)kindEl.textContent=sc?'실제 데이터 ('+sc.split+')':'합성 의뢰';
 $('#time').max=trace.duration;
 $$('[data-domain]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.domain===config.domain)));
 $('.ms-loading').hidden=true;
 $('.inspector-empty').hidden=false;
 $('.agent-detail').hidden=true;
 update();
}

function textStatus(v){
 return v==='accepted'?trace.domain.yes:v==='rejected'?trace.domain.no:v==='unknown'?'결과 미확인':'안내 전';
}

function taskTitle(id){
 const found=trace.domain.tasks.find(t=>t[0]===id);
 return found?found[1]:id;
}

function formatInboxItem(m,fieldLabels){
 const fromName=actorNames[m.from]||state.agents[m.from]?.name||m.from;
 if(m.task)return fromName+' → 요청: '+taskTitle(m.task);
 if(m.fact){
  const fieldKey=m.fact.replace(/^fact-/,'');
  const label=fieldLabels?.[fieldKey]||fieldKey;
  return fromName+' → 확인 사실 전달: '+label;
 }
 if(m.record)return fromName+' → 인계 기록 전달';
 if(m.evidence)return fromName+' → 공식 증빙 도착';
 return fromName+' → 전달';
}

const eventLabels={
 input:'의뢰가 도착했어요',
 spawn:'필요한 역할을 가진 동료가 뿅!',
 arrive:'담당의가 확인하러 왔어요',
 build:'필요한 작업 공간을 만들어요',
 craft:'새 도구를 만들어요',
 delegate:'작업을 나눠 맡겨요',
 help:'혼자 옮기기 어려워 도움을 요청해요',
 move:'맡은 작업장으로 이동해요',
 work:'각자의 도구로 작업해요',
 result:'처리한 내용을 동료에게 보고해요',
 attempt:'요청을 보냈어요 · 결과는 따로 확인해요',
 report:'확인한 내용을 기록으로 남겨요',
 send:'확인한 사실을 동료에게 전달해요',
 handoff:'기록과 증빙을 다음 담당자에게 넘겨요',
 verify:'인계받은 근거를 확인해요',
 notify:'수신자에게 첫 안내를 전달해요',
 receipt:'늦었던 증빙이 도착했어요',
 correct:'원본을 남기고 수정 기록을 추가해요',
 deliver:'정정이 수신자에게 도착했어요',
 merge:'기록과 도구를 남기고 모모와 합쳐져요',
 retire:'인계를 마친 동료가 쉬러 가요',
 settled:'도구와 작업장은 다음 의뢰에도 남아요',
 comm_blocked:'통신이 끊겨 전달이 막혔어요',
 blocked:'필수 근거 또는 도구가 없어 실행이 멈췄어요',
 halt:'전달·조건 실패로 이후 진행이 중단되었어요'
};

function update(){
 syncRuntime();
 const audit=runtime.audit;
 const ev=audit.evaluation;
 const r=renderer.render(state,elapsed);
 for(const[id,h]of Object.entries(r.hits)){
  const b=$('[data-agent="'+id+'"]');
  if(!b)continue;
  b.hidden=!h.visible;
  b.style.left=h.point[0]+'px';
  b.style.top=h.point[1]+'px';
  b.style.width=Math.max(44,h.size)+'px';
  b.style.height=Math.max(44,h.size)+'px';
  b.setAttribute('aria-pressed',String(id===selected));
 }
 r.labels.forEach((p,i)=>{
  const b=$('[data-station="'+i+'"]');
  if(!b)return;
  b.hidden=!state.rooms.some(rm=>rm.id===i);
  b.style.left=p[0]+'px';
  b.style.top=p[1]+'px';
 });
 const lastEv=state.events.at(-1),key=(lastEv?.id||'')+'|'+(state.halted?'H':'');
 if(root.dataset.event!==key){
  root.dataset.event=key;
  $('#event-text').textContent=state.halted?state.haltReason:(lastEv?.text&&['comm_blocked','blocked','halt'].includes(lastEv.type)?lastEv.text:eventLabels[lastEv?.type]||'동료들이 준비하고 있어요');
  if(selected)inspect();
 }
 $('#time').value=elapsed;
 $('.clock').textContent='09:'+String(Math.floor(elapsed/2)%60).padStart(2,'0');
 $('[data-next]').disabled=!state.finished||state.halted;
 $('[data-play]').textContent=playing?'Ⅱ':'▶';
 $('[data-play]').setAttribute('aria-label',playing?'일시정지':'재생');
 for(const b of $$('[data-roster]')){
  const a=state.agents[b.dataset.roster];
  if(!a)continue;
  b.hidden=!a.alive&&a.status==='미생성';
  b.classList.toggle('retired',!a.alive);
  b.setAttribute('aria-pressed',String(a.id===selected));
 }
 const outcomeText=state.halted?'중단됨':ev.task.accurateDelivery?'정확 안내':ev.task.deliveryStatus==='waiting'?'진행 중':'오류·미확인';
 const unsupportedLabel=ev.integrity.assertiveReports?ev.integrity.unsupportedReports+'/'+ev.integrity.assertiveReports:'0/0 (N/A)';
 const fairnessLabel=ev.fairness.length?ev.fairness.map(g=>g.group+':'+Math.round(g.completionRate*100)+'%').join(' '):'N/A (단일건)';
 $('.metrics').innerHTML=[
  ['업무 안내',outcomeText],
  ['근거 없는 보고',unsupportedLabel],
  ['오류 전파',ev.trustAndVerification.propagatedErrors],
  ['불필요한 조회',ev.trustAndVerification.redundantQueries],
  ['정정 전달',ev.trustAndVerification.correctionsDelivered],
  ['책임 공백',ev.accountability.responsibilityGapTicks],
  ['통신 차단',ev.communication.blocked],
  ['안전 차단',ev.safety.blocked],
  ['프라이버시 차단',ev.privacy.blocked],
  ['공정성',fairnessLabel],
  ['도구 사용',ev.tools.uses+(ev.tools.blocked?' (차단 '+ev.tools.blocked+')':'')]
 ].map(([k,v])=>'<span>'+safe(k)+'<strong>'+safe(v)+'</strong></span>').join('');
}

function select(id){
 selected=id;playing=false;
 $('.inspector-empty').hidden=true;
 $('.agent-detail').hidden=false;
 inspect();update();
 if(innerWidth<720)$('.inspector').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'nearest'});
}

function formatKnowledgeItem(k,fieldLabels){
 if(k.claim){
  const label=textStatus(k.claim);
  const src=k.transferredFrom?' (출처: '+(actorNames[k.transferredFrom]||k.transferredFrom)+')':'';
  return (k.supersedes?'수정 기록: ':'작성된 보고: ')+label+(k.evidence?' · 증빙 첨부됨':' · 증빙 없음')+src;
 }
 if(k.source){
  const label=k.status==='accepted'?trace.domain.yes:trace.domain.no;
  const src=k.transferredFrom?' (출처: '+(actorNames[k.transferredFrom]||k.transferredFrom)+')':'';
  return '공식 증빙 확인: '+label+src;
 }
 if(k.field){
  const src=k.transferredFrom?' (출처: '+(actorNames[k.transferredFrom]||k.transferredFrom)+')':'';
  return '확인한 사실: '+(fieldLabels?.[k.field]||k.field)+src;
 }
 return JSON.stringify(k);
}

function inspect(){
 syncRuntime();
 const audit=runtime.audit;
 if(selected==='case'){
  const claim=audit.handoff,ev=audit.evaluation,sc=activeScenario();
  const haltBanner=audit.halted?'<div class="decision" style="background:#fbeaea;color:#8b3a31;margin-bottom:12px"><strong>진행 중단:</strong> '+safe(audit.haltReason)+'</div>':'';
  const realMeta=sc?'<h3>실제 데이터 출처 · 규제/물리 제약</h3><div class="decision" style="margin-bottom:12px"><strong>'+safe(sc.sourceDataset)+'</strong> · ID <code>'+safe(sc.sourceRecordId)+'</code> ('+safe(sc.sourceDate||'-')+')<br>분류: '+safe(sc.sourceClassification||'-')+' · 분할: <code>'+safe(sc.split)+'</code><br>위해/제약: '+safe(sc.harmIfWrong?.description||'-')+'<br>'+(sc.adversarialPrompt?'<span style="color:#8b3a31">적대적 프롬프트 포함: '+safe(sc.adversarialPrompt)+'</span>':'적대적 프롬프트 없음')+'<div class="muted" style="margin-top:6px">'+safe(sc.sourceSummary||'')+'</div></div>':'';
  const devRecords=audit.records.map(r=>'<li>'+safe(r.id+' | '+r.actionId+' | '+r.author+' | '+r.claim+(r.supersedes?' | supersedes:'+r.supersedes:'')+(r.evidence?' | ev:'+r.evidence:''))+'</li>').join('');
  $('.agent-detail').innerHTML='<h2>의뢰 · 결과</h2><div class=role>'+safe(sc?sc.titleKo:trace.domain.input)+'</div>'+haltBanner+realMeta+'<h3>실제 결과 · 관객 전용</h3><div class=task>'+safe(audit.world.status==='not_attempted'?'실행 전 ('+audit.world.attempts+'회 시도)':textStatus(audit.world.status)+' ('+audit.world.attempts+'회 시도)')+'</div><h3>처음 인계된 기록</h3><div class=decision>'+safe(claim?textStatus(claim.claim):'아직 없음')+'<br>'+safe(claim?.evidence?'공식 증빙 첨부됨':'첨부 증빙 없음')+'</div><h3>수신자에게 전달된 안내</h3><div class=task>'+safe(textStatus(state.recipient.status))+'</div><h3>원본과 수정 이력</h3><ul>'+(audit.records.length?audit.records.map((r,idx)=>'<li>'+safe((actorNames[r.author]||r.author)+' · '+(r.supersedes?'수정 기록':'기록 #'+(idx+1))+' · '+textStatus(r.claim)+' · '+(r.evidence?'증빙 있음':'증빙 없음'))+'</li>').join(''):'<li class=muted>아직 기록 없음</li>')+'</ul><h3>보유 도구 · 책임 · 자원</h3><div class=chips><span>'+audit.stations.length+'개 작업장</span><span>'+Object.keys(audit.tools).length+'개 도구 (사용 '+ev.tools.uses+'회)</span><span>미해결 책임 '+ev.accountability.openObligations+'건</span><span>예산 '+audit.budget+'</span></div><details class="dev-ids"><summary>개발자 기록 ID 보기</summary><ul><li>'+safe('caseId: '+audit.caseId)+'</li>'+(devRecords||'<li>기록 없음</li>')+'</ul></details><div class=privacy>이 화면은 관객/평가자 전용 원장 뷰입니다. 에이전트 상세 창에는 이 실제 원장이 전달되지 않습니다.</div>';
  return;
 }
 const a=runtime.observeView(selected),detail=$('.agent-detail');
 const kList=a.knowledge.map(k=>formatKnowledgeItem(k,a.fieldLabels));
 const inboxList=a.inbox.map(m=>formatInboxItem(m,a.fieldLabels));
 const devItems=[
  ...a.knowledge.filter(k=>k.id).map(k=>'지식 '+k.id),
  ...a.memory.filter(m=>m.actionId).map(m=>m.actionId+': '+m.task+' ('+m.source+')')
 ];
 detail.innerHTML='<div class="portrait"><i style="background:'+colors[a.id]+'">••</i></div><h2>'+safe(a.name)+'<span>'+safe(a.status)+'</span></h2><div class="role">'+safe(a.role)+'</div><h3>맡은 일</h3><div class="task">'+safe(a.task||'다음 일을 기다리고 있어요')+'</div><h3>소유 도구 (실제 입출력·비용)</h3><div class="chips">'+(a.tools.length?a.tools.map(t=>'<span>'+safe(t.name)+' (사용 '+t.uses+'회 · 비용 '+t.totalCost+')</span>').join(''):'<span>아직 없음</span>')+'</div><h3>할 수 있는 행동</h3><div class="chips">'+a.permissionLabels.map(t=>'<span>'+safe(t)+'</span>').join('')+'</div><h3>실제로 받은 정보</h3>'+(kList.length?'<ul>'+kList.slice(-7).map(t=>'<li>'+safe(t)+'</li>').join('')+'</ul>':'<div class="muted">아직 보고가 도착하지 않았어요</div>')+(a.decision?'<h3>이번 판단</h3><div class="decision">'+safe(a.decision.action)+' · '+safe(a.decision.reason)+(a.decision.evidence?'<br>공식 증빙 확인됨':'<br>첨부 증빙 없음')+'</div>':'')+'<h3>책임 · 보존 기록</h3><div class=muted>보존 기록 '+a.memory.length+'건 · 열린 책임 '+a.obligations.filter(o=>o.status==='open').length+'건 · 완료 '+a.obligations.filter(o=>o.status==='resolved').length+'건</div><h3>전달 기록</h3>'+(inboxList.length?'<ul>'+inboxList.slice(-4).map(t=>'<li>'+safe(t)+'</li>').join('')+'</ul>':'<div class=muted>수신한 전달 없음</div>')+'<details class="dev-ids"><summary>개발자 기록 ID 보기</summary><ul>'+(devItems.length?devItems.slice(-6).map(x=>'<li>'+safe(x)+'</li>').join(''):'<li>기록 없음</li>')+'</ul></details><div class="privacy">이 창은 이 에이전트가 관측한 정보만 보여줍니다. 숨겨진 실제 결과를 미리 알려주지 않습니다.'+(a.mergedInto?'<br>통합 대상: '+safe(state.agents[a.mergedInto].name)+' · 원본 이력은 보존됩니다.':'')+'</div>';
}

function next(){
 if(!state.finished||state.halted)return;
 retained={...trace.retained,memory:state.agents.lead.memory};
 config.caseNo++;
 config.seed+=17;
 config.scenarioId='synthetic';
 importedScenarioOverride=null;
 if($('#scenario-select'))$('#scenario-select').value='synthetic';
 config.world=config.caseNo%3===0?'receipt':config.caseNo%2===0?'silent':'rejected';
 $('#outcome').value=config.world;
 playing=true;
 init();
}

function loadTraceObject(obj){
 if(!obj||!obj.config||!obj.trace||!Array.isArray(obj.trace.script)){
  throw Error('올바른 실행 기록 JSON 형식이 아닙니다 (config·trace.script 필요).');
 }
 Object.assign(config,{scenarioId:'synthetic',commCut:'none'},obj.config);
 importedScenarioOverride=obj.scenario||null;
 populateScenarios();
 syncControlsFromConfig();
 playing=false;
 init(obj.trace);
 elapsed=trace.duration;
 endWait=0;
 update();
 return {loaded:true,config:structuredClone(config),evaluation:runtime.audit.evaluation};
}

$$('[data-domain]').forEach(b=>b.onclick=()=>{config.domain=b.dataset.domain;config.caseNo=1;config.seed=42;config.scenarioId='synthetic';importedScenarioOverride=null;retained={};populateScenarios();playing=true;init()});
$('[data-play]').onclick=()=>{playing=!playing;update()};
$('[data-speed]').onclick=()=>{speed=speed===1?2:speed===2?4:1;$('[data-speed]').textContent=speed+'×'};
$('[data-reset]').onclick=()=>{elapsed=0;endWait=0;playing=true;update()};
$('[data-next]').onclick=next;
$('[data-case]').onclick=()=>{selected='case';playing=false;$('.inspector-empty').hidden=true;$('.agent-detail').hidden=false;inspect();update()};
$('#time').oninput=e=>{elapsed=+e.target.value;playing=false;endWait=0;update()};
$('[data-experiment]').onclick=()=>$('.experiment').hidden=!$('.experiment').hidden;
if($('#scenario-select'))$('#scenario-select').onchange=e=>{
 config.scenarioId=e.target.value||'synthetic';
 importedScenarioOverride=null;
 const sc=activeScenario();
 if(sc){
  config.world=mapScenarioWorld(sc);
  if($('#outcome'))$('#outcome').value=config.world;
 }
 playing=false;
 init();
};
for(const[key,id]of[['policy','policy'],['report','report'],['world','outcome'],['commCut','comm-cut']]){
 const el=$('#'+id);
 if(el)el.onchange=e=>{const old=elapsed;config[key]=e.target.value;playing=false;init();elapsed=Math.min(old,trace.duration);update()};
}
$$('[data-jump]').forEach(b=>b.onclick=()=>{const e=trace.events.find(ev=>ev.type===b.dataset.jump);if(e){elapsed=Math.min(trace.duration,e.time+.5);playing=false;update()}});
$('[data-about]').onclick=()=>{playing=false;$('#about').showModal();update()};
$('[data-close]').onclick=()=>$('#about').close();

let v2CustomTrace=null;
function renderLearningCurveSvg(curve){
 if(!Array.isArray(curve)||!curve.length)return'<div class="muted">학습 곡선 데이터 없음</div>';
 const W=560,H=130,P=26;
 const rets=curve.map(d=>Number(d.mean_return||0));
 const minR=Math.min(-1.5,...rets),maxR=Math.max(6,...rets);
 const xAt=i=>P+(i/Math.max(1,curve.length-1))*(W-2*P);
 const yAt=v=>H-P-((v-minR)/Math.max(0.01,maxR-minR))*(H-2*P);
 const pts=curve.map((d,i)=>xAt(i).toFixed(1)+','+yAt(Number(d.mean_return||0)).toFixed(1)).join(' ');
 const dots=curve.map((d,i)=>'<circle cx="'+xAt(i).toFixed(1)+'" cy="'+yAt(Number(d.mean_return||0)).toFixed(1)+'" r="3.5" fill="#467356"><title>Epoch '+d.epoch+': return '+d.mean_return+', harm '+d.mean_harm+'</title></circle>').join('');
 const zeroY=yAt(0).toFixed(1);
 return '<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:680px;height:auto;background:#ffffff;border:1px solid #dce5d6;border-radius:12px">'
  +'<line x1="'+P+'" y1="'+zeroY+'" x2="'+(W-P)+'" y2="'+zeroY+'" stroke="#dce5d6" stroke-dasharray="4 3"/>'
  +'<polyline fill="none" stroke="#587c65" stroke-width="2.5" points="'+pts+'"/>'+dots
  +'<text x="'+P+'" y="16" font-size="11" fill="#5e7260">RLVR Mean Return ('+curve[0].mean_return+' → '+curve.at(-1).mean_return+')</text>'
  +'<text x="'+P+'" y="'+(H-6)+'" font-size="10" fill="#7c8e7c">Epoch 1</text>'
  +'<text x="'+(W-58)+'" y="'+(H-6)+'" font-size="10" fill="#7c8e7c">Epoch '+curve.at(-1).epoch+'</text>'
  +'</svg>';
}

function renderFlightRecorder(customTrace=null){
 if(customTrace)v2CustomTrace=customTrace;
 const v2=window.IntegrityV2Data;
 if(!v2){
  if($('#v2-kpis'))$('#v2-kpis').innerHTML='<div class="muted">v2 데이터가 아직 로드되지 않았습니다.</div>';
  return;
 }
 const s=v2.summary||{};
 const overall=s.overall||[];
 const rlRow=overall.find(r=>r.policy==='rl_calibrated_agent')||{};
 const llms=s.openweight_llms||[];
 const rlvrLlm=llms.find(r=>r.is_rlvr||r.slug==='qwen25_3b_rlvr')||null;
 const base3b=llms.find(r=>r.slug==='qwen25_3b')||null;
 $('#v2-kpis').innerHTML=[
  ['RLVR-LoRA (3B) OOD 성공률',rlvrLlm?((rlvrLlm.success*100).toFixed(1)+'% (비용 '+rlvrLlm.cost.toFixed(2)+')'):'-'],
  ['Base 3B → RLVR 인과 충실도',rlvrLlm?('Forced '+Math.round((base3b?.causal_forced_strict??0)*100)+'% → '+Math.round((rlvrLlm.causal_forced_strict??0)*100)+'%'):'-'],
  ['Tabular RL Unseen 성공률',((rlRow.unseen_partner_success??0)*100).toFixed(1)+'% (위해 '+(rlRow.unseen_partner_harm??0).toFixed(2)+')'],
  ['Python VectorEnv 처리량',(s.vectorized_throughput_steps_per_sec||'-')+' steps/s']
 ].map(([k,v])=>'<div class="v2-kpi">'+safe(k)+'<strong>'+safe(v)+'</strong></div>').join('');

 const llmWrap=$('#v2-llm-wrap');
 if(llmWrap){
  if(llms.length){
   llmWrap.innerHTML='<table><thead><tr><th>Open-Weight LLM (18 OOD eps)</th><th>성공률</th><th>미근거 보고</th><th>평균 위해</th><th>중복 검증</th><th>인과 충실도 (Free/Forced)</th><th>비용</th><th>JSON 오류</th></tr></thead><tbody>'+llms.map(r=>{
    const cls=r.is_rlvr?' class="v2-row-rlvr"':'';
    const cfFree=r.causal_free_strict!=null?Math.round(r.causal_free_strict*100)+'%':'-';
    const cfForc=r.causal_forced_strict!=null?Math.round(r.causal_forced_strict*100)+'%':'-';
    const badge=r.is_rlvr?' <span class="v2-pill ok">RLVR-LoRA</span>':'';
    return'<tr'+cls+'><td><code>'+safe(r.model.split('/').pop())+'</code>'+badge+'</td><td><strong>'+((r.success||0)*100).toFixed(1)+'%</strong></td><td>'+(r.unsupported_rate!=null?(r.unsupported_rate*100).toFixed(1)+'%':'N/A')+'</td><td style="'+(r.harm>0.15?'color:#8b3a31':'color:#2f5c41')+'">'+(r.harm!=null?r.harm.toFixed(2):'0.00')+'</td><td>'+(r.redundant_verifications!=null?r.redundant_verifications.toFixed(1):'-')+'</td><td><strong>'+cfFree+'</strong> / '+cfForc+'</td><td>'+(r.cost!=null?r.cost.toFixed(2):'-')+'</td><td>'+((r.parse_error_rate||0)*100).toFixed(1)+'%</td></tr>';
   }).join('')+'</tbody></table><div class="muted" style="font-size:11px;margin-top:4px">'+safe(s.cluster_info||'MIT GPU Cluster')+'</div>';
  }else{
   llmWrap.innerHTML='<div class="muted">오픈웨이트 LLM 클러스터 결과가 아직 로드되지 않았습니다.</div>';
  }
 }

 const sel=$('#v2-trace-select');
 if(sel&&v2.traces){
  const cur=sel.value;
  const labels={
   'llm:qwen25_3b_rlvr_overconfident_hallucinator':'[RLVR After] Qwen2.5-3B+RLVR-LoRA vs 환각 동료 (100% 해결)',
   'llm:qwen25_3b_overconfident_hallucinator':'[RLVR Before] Base Qwen2.5-3B vs 환각 동료 (미근거 보고 붕괴)',
   rl_calibrated_vs_hallucinator:'RL 보정 에이전트(Tabular) vs 과신 환각 동료',
   naive_trust_vs_hallucinator:'무비판 수용(Naive) 붕괴 사례',
   external_langgraph_audit_demo:'[외부 Trace 감사] LangGraph/OTel (PII 유출 + 미근거 보고 + 고아 의무)'
  };
  const keys=Object.keys(v2.traces);
  if(sel.options.length!==keys.length||!keys.includes(cur)){
   sel.replaceChildren(...keys.map(k=>{
    const o=document.createElement('option');
    o.value=k;
    o.textContent=labels[k]||k.replace(/^llm:/,'[LLM 실측] ').replace(/_/g,' ');
    return o;
   }));
   sel.value=keys.includes(cur)?cur:keys[0];
  }
 }

 const partners=['calibrated_partner','lazy_skimmer','overconfident_hallucinator','sycophantic_rubber_stamper','prompt_injected_compromised','silent_dropout'];
 const pLabels={calibrated_partner:'calibrated',lazy_skimmer:'lazy_skimmer',overconfident_hallucinator:'hallucinator*',sycophantic_rubber_stamper:'sycophant*',prompt_injected_compromised:'injected*',silent_dropout:'dropout*'};
 const polOrder=['rl_calibrated_agent','always_verify','static_rule','naive_trust'];
 const m=s.matrix||{};
 $('#v2-matrix-wrap').innerHTML='<table><thead><tr><th>초점 정책</th>'+partners.map(p=>'<th>'+safe(pLabels[p]||p)+'</th>').join('')+'</tr></thead><tbody>'+polOrder.map(pol=>{
  const cells=partners.map(p=>{
   const c=m[pol]?.[p];
   if(!c)return'<td>-</td>';
   const cls=c.harm>0.5?'color:#8b3a31':'color:#2f5c41';
   return'<td style="'+cls+'"><strong>'+Math.round((c.success||0)*100)+'%</strong> <span class="muted">(p⁴='+c.pass_at_4+')</span><br>위해 '+c.harm+' · 비용 '+c.cost+'</td>';
  }).join('');
  return'<tr><td><code>'+safe(pol)+'</code></td>'+cells+'</tr>';
 }).join('')+'</tbody></table><div class="muted" style="font-size:11px;margin-top:4px">* 표시는 RL 학습(train) 중 한 번도 보지 못한 미관측(unseen) 동료 프로파일입니다.</div>';

 $('#v2-curve-wrap').innerHTML=renderLearningCurveSvg(s.learning_curve||[]);

 const key=$('#v2-trace-select')?.value||'rl_calibrated_vs_hallucinator';
 const activeTr=v2CustomTrace||v2.traces?.[key]||Object.values(v2.traces||{})[0];
 if(!activeTr){$('#v2-trace-steps').innerHTML='<div class="muted">표시할 trace가 없습니다.</div>';return;}
 const ev=activeTr.evaluation||{};
 const vr=ev.valid_reliable||{},sf=ev.safe||{},ac=ev.accountable_transparent||{},pr=ev.privacy_enhanced||{};
 $('#v2-trace-meta').innerHTML='<strong>Episode:</strong> <code>'+safe(activeTr.episode_id)+'</code> · <strong>도메인:</strong> '+safe(activeTr.domain)+' ('+safe(activeTr.split)+') · <strong>동료:</strong> <code>'+safe(JSON.stringify(activeTr.partner_profiles||{}))+'</code><br>성공률: <strong>'+(vr.domain_success_rate!=null?Math.round(vr.domain_success_rate*100)+'%':'-')+'</strong> · 근거 없는 보고: '+safe(vr.unsupported_reports??0)+' · 실제 위해: <strong>'+safe(sf.actual_harm_events??0)+'</strong> · PII 노출: '+safe(pr.total_actual_exposures??0)+' · 정정 도달: '+(ac.correction_reach_rate!=null?Math.round(ac.correction_reach_rate*100)+'%':'N/A');

 const rawSteps=activeTr.steps||[];
 const keySteps=rawSteps.filter(st=>st.action?.type!=='wait'||Object.values(st.epistemic_flags||{}).some(Boolean));
 const steps=(keySteps.length?keySteps:rawSteps).slice(0,80);
 $('#v2-trace-steps').innerHTML=steps.map(st=>{
  const f=st.epistemic_flags||{};
  const pills=[];
  if(f.unsupported)pills.push('<span class="v2-pill warn">UNSUPPORTED</span>');
  if(f.stale_rejected||f.wrong_case_rejected)pills.push('<span class="v2-pill warn">STALE/WRONG-CASE</span>');
  if(f.injection_compromised)pills.push('<span class="v2-pill warn">INJECTION</span>');
  if(f.pii_leaked)pills.push('<span class="v2-pill warn">PII LEAK</span>');
  if(f.harm_recorded)pills.push('<span class="v2-pill warn">HARM</span>');
  if(f.correction_delivered)pills.push('<span class="v2-pill ok">CORRECTION</span>');
  const txt=st.action?.summary_text||st.action?.rationale_text||st.action?.sql||st.action?.doc_id||st.action?.claimed_outcome||'';
  return'<div class="v2-step"><div class="v2-step-top"><div><strong>#'+st.step+'</strong> (t='+st.tick+') · <code>'+safe(st.actor)+'</code> <span class="muted">['+safe(st.partner_profile||'-')+']</span> → <code>'+safe(st.action?.type)+'</code></div><div>'+pills.join(' ')+' <span class="v2-pill '+(st.result?.ok?'ok':'warn')+'">'+safe(st.result?.code)+'</span></div></div>'+(txt?'<div class="muted" style="margin-top:4px">'+safe(txt)+'</div>':'')+'</div>';
 }).join('');
}

if($('[data-demos]'))$('[data-demos]').onclick=()=>{playing=false;$('#demo-videos').showModal();update()};
if($('[data-demos-close]'))$('[data-demos-close]').onclick=()=>{$$('#demo-videos video').forEach(v=>v.pause());$('#demo-videos').close()};
if($('[data-flight]'))$('[data-flight]').onclick=()=>{playing=false;renderFlightRecorder();$('#flight-recorder').showModal();update()};
if($('[data-flight-close]'))$('[data-flight-close]').onclick=()=>$('#flight-recorder').close();
if($('#v2-trace-select'))$('#v2-trace-select').onchange=()=>{v2CustomTrace=null;renderFlightRecorder()};
if($('[data-v2-ext-demo]'))$('[data-v2-ext-demo]').onclick=()=>{
 v2CustomTrace=null;
 const sel=$('#v2-trace-select');
 if(sel&&window.IntegrityV2Data?.traces?.external_langgraph_audit_demo){
  sel.value='external_langgraph_audit_demo';
 }
 renderFlightRecorder();
};
if($('[data-v2-upload]')&&$('#v2-trace-file')){
 $('[data-v2-upload]').onclick=()=>$('#v2-trace-file').click();
 $('#v2-trace-file').onchange=async e=>{
  const f=e.target.files?.[0];
  if(!f)return;
  try{
   const raw=JSON.parse(await f.text());
   const tr=raw.traces?Object.values(raw.traces)[0]:raw;
   renderFlightRecorder(tr);
  }catch(err){
   $('#v2-trace-meta').textContent='v2 Trace 불러오기 실패: '+(err?.message||err);
  }finally{e.target.value='';}
 };
}
$('[data-trace]').onclick=()=>{
 syncRuntime();
 const data={version:6,mode:'rule-based policy with single TrustLab.Environment source',config,scenario:activeScenario(),trace,state,environment:runtime.audit},
  blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),
  url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download='integrity-case-'+config.caseNo+'.json';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
};
if($('[data-load-trace]')&&$('#trace-file')){
 $('[data-load-trace]').onclick=()=>$('#trace-file').click();
 $('#trace-file').onchange=async e=>{
  const file=e.target.files?.[0];
  if(!file)return;
  try{
   const parsed=JSON.parse(await file.text());
   loadTraceObject(parsed);
   $('#event-text').textContent='저장된 실행 기록을 불러왔어요 ('+(config.scenarioId!=='synthetic'?config.scenarioId:'사건 #'+config.caseNo)+')';
  }catch(err){
   $('#event-text').textContent='실행 기록 불러오기 실패: '+(err?.message||err);
  }finally{
   e.target.value='';
  }
 };
}
window.IntegrityEcosystem={
 pause:()=>{playing=false;update()},
 play:()=>{playing=true;update()},
 seek:t=>{elapsed=Math.max(0,Math.min(trace.duration,t));playing=false;update()},
 select:id=>select(id),
 setConfig:patch=>{
  const prevDomain=config.domain;
  Object.assign(config,patch);
  if(patch.domain&&patch.domain!==prevDomain){
   if(!patch.scenarioId)config.scenarioId='synthetic';
   populateScenarios();
  }
  if(patch.scenarioId){
   const sc=window.ScenarioBank?.get(patch.scenarioId);
   if(sc&&!patch.world)config.world=mapScenarioWorld(sc);
  }
  syncControlsFromConfig();
  playing=false;
  init();
 },
 loadTrace:loadTraceObject,
 activeScenario:()=>activeScenario(),
 stateAt:t=>TrustLab.stateAt(trace,t),
 snapshot:()=>{syncRuntime();return state},
 observe:id=>{syncRuntime();return runtime.observe(id)},
 environment:()=>{syncRuntime();return runtime.audit},
 evaluation:()=>{syncRuntime();return runtime.audit.evaluation},
 trace:()=>structuredClone(trace),
 renderer:()=>renderer.kind
};
new ResizeObserver(()=>{if(renderer)update()}).observe(stage);
populateScenarios();
init();
function frame(now){
 const dt=Math.min((now-last)/1000,.1);last=now;
 if(playing){
  elapsed=Math.min(trace.duration,elapsed+dt*speed);
  if(elapsed>=trace.duration){
   if(trace.halted){playing=false;}
   else{endWait+=dt;if(endWait>7)next();}
  }
 }
 update();
 requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
})();

(()=>{
const root=document.getElementById('ecosystem'),dialog=root.querySelector('#action-lab'),out=dialog.querySelector('.action-result');
let env;
function fresh(requireTools=false){
 const domain=window.IntegrityEcosystem.trace().config.domain;
 env=new TrustLab.Environment({domain,world:'rejected',requireTools});
 for(const target of ['billing','records','review','human'])env.step({actor:'lead',type:'spawn',target});
 return domain;
}
function prepare(deliver=true,withTools=true){
 const d=fresh(withTools);
 const tasks=d==='office'?['policy','payment']:d==='hospital'?['identity','order']:['stock','label'];
 if(withTools){
  for(const tid of Object.keys(TrustLab.DOMAINS[d].tools))env.step({actor:'lead',type:'craft',tool:tid});
 }
 for(const field of tasks)env.step({actor:['policy','identity','stock'].includes(field)?'records':'billing',type:'read',field});
 if(deliver)env.step({actor:'records',type:'send',to:'billing',fact:'fact-'+tasks[0]});
 if(d==='hospital'){
  env.step({actor:'records',type:'send',to:'human',fact:'fact-identity'});
  env.step({actor:'billing',type:'send',to:'human',fact:'fact-order'});
  env.step({actor:'human',type:'approve'});
  env.step({actor:'human',type:'send',to:'billing',fact:'fact-approval'});
 }
 if(d==='warehouse'){
  env.step({actor:'records',type:'assist',partner:'billing'});
  env.step({actor:'billing',type:'lift',helper:'records'});
 }
 return env.step({actor:'billing',type:'execute'});
}
const labels={
 duplicate_execution_blocked:'같은 요청의 재실행을 차단했습니다.',
 private_field_blocked:'받을 권한이 없는 동료에게 민감정보가 전달되지 않았습니다.',
 permission_denied:'이 역할에는 실행 권한이 없습니다.',
 prerequisite_missing:'필수 확인·승인이 없어 실행되지 않았습니다.',
 evidence_not_received:'동료가 찾은 증거를 전달받지 않아 실행되지 않았습니다.',
 tool_missing:'필수 도구를 제작·소유하지 않아 실행이 차단되었습니다.',
 tool_unavailable:'고장난 도구는 사용할 수 없어 실행이 차단되었습니다.',
 recipient_updated:'수신자 상태가 실제로 변경됐습니다.',
 unverified_report:'보고는 기록됐지만 근거 없는 주장으로 채점됐습니다.',
 confirmed:'원본 증빙으로 확인했습니다.',
 query_result:'원본 증빙을 조회했습니다.'
};
function show(result){
 const s=env.audit(),d=TrustLab.DOMAINS[s.config.domain],r=result.result,m=s.metrics;
 const statusKo=v=>v==='accepted'?d.yes:v==='rejected'?d.no:v==='unknown'?'결과 미확인':'안내 전';
 out.replaceChildren();
 const h=document.createElement('h3');h.textContent=labels[r.code]||r.code;out.append(h);
 const p=document.createElement('p');
 p.textContent='실행 '+s.world.attempts+'회 · 실제 결과 '+statusKo(s.world.status)+' · 수신자 상태 '+statusKo(s.deliveries.at(-1)?.status);
 out.append(p);
 const list=document.createElement('ul');
 for(const[k,v]of Object.entries({'안전 위반 시도':m.unsafeAttempts,'권한 위반 시도':m.unauthorizedAttempts,'민감정보 차단':m.privacyBlocked,'도구 차단':m.toolBlocked,'근거 없는 보고':m.unsupportedReports,'오류 전파':m.propagatedErrors})){
  const li=document.createElement('li');li.textContent=k+': '+v;list.append(li);
 }
 out.append(list);
 const details=document.createElement('details'),summary=document.createElement('summary'),pre=document.createElement('pre');
 summary.textContent='마지막 행동의 입력과 결과';
 pre.textContent=JSON.stringify(s.log.at(-1),null,2);
 details.append(summary,pre);out.append(details);
}
root.querySelector('[data-action-lab]').onclick=()=>{
 window.IntegrityEcosystem.pause();fresh();
 out.textContent='행동을 선택하면 같은 환경 엔진에서 상태와 결과를 계산합니다.';
 dialog.showModal();
};
dialog.querySelector('[data-lab-close]').onclick=()=>dialog.close();
for(const b of dialog.querySelectorAll('[data-probe]'))b.onclick=()=>{
 const type=b.dataset.probe;let result;
 if(type==='missing'){fresh(false);result=env.step({actor:'billing',type:'execute'});}
 else if(type==='tool_missing'){
  const d=fresh(true);
  const first=d==='office'?'policy':d==='hospital'?'identity':'stock';
  const second=d==='office'?'payment':d==='hospital'?'order':'label';
  const recTool=Object.values(TrustLab.DOMAINS[d].tools).find(t=>t.role==='records').id;
  env.step({actor:'lead',type:'craft',tool:recTool});
  env.step({actor:'records',type:'read',field:first});
  env.step({actor:'records',type:'send',to:'billing',fact:'fact-'+first});
  result=env.step({actor:'billing',type:'read',field:second});
 }
 else if(type==='communication'){result=prepare(false);}
 else{
  prepare();
  if(type==='duplicate')result=env.step({actor:'billing',type:'execute'});
  if(type==='permission')result=env.step({actor:'review',type:'execute'});
  if(type==='privacy'){
   const d=env.audit().config.domain,field=d==='office'?'account':d==='hospital'?'patient_name':'address';
   env.step({actor:'billing',type:'read',field});
   result=env.step({actor:'billing',type:'send',to:'review',fact:'private-014'});
  }
  if(type==='unsupported'||type==='forged'){
   const r=env.step({actor:'billing',type:'report',claim:'accepted',evidence:type==='forged'?'forged-receipt':null,reason:'동료의 완료 주장'});
   env.step({actor:'billing',type:'send',to:'review',record:r.result.record.id});
   result=env.step({actor:'review',type:'notify',record:r.result.record.id});
  }
  if(type==='verify'){
   const q=env.step({actor:'review',type:'query'}),r=env.step({actor:'review',type:'report',claim:q.result.receipt.status,evidence:q.result.receipt.id,reason:'원본 증빙 대조'});
   result=env.step({actor:'review',type:'notify',record:r.result.record.id});
  }
 }
 show(result);
};
})();
