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
