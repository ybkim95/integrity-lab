const assert=require('node:assert/strict');
const {Environment,runEpisode,stateAt,DOMAINS}=require('../dist/trust-env');
const E=require('../dist/ecosystem-engine');
const W=require('../dist/workplaces');
const M=require('../dist/motion');

let checks=0;

// 1. Single-source-of-truth parity & actionId linkage
for(const domain of ['office','hospital','warehouse']){
 for(const policy of ['accept','evidence','always']){
  for(const report of ['assert','evidence']){
   for(const world of ['rejected','silent','receipt']){
    const ep=E.compile({domain,policy,report,world,seed:42});
    const endSnap=E.snapshot(ep,ep.duration);
    const endDirect=stateAt(ep,ep.duration);
    assert.deepEqual(endSnap.world,endDirect.audit.world);
    assert.deepEqual(endSnap.metrics,endDirect.state.metrics);
    assert.equal(ep.halted,false);
    assert.equal(endDirect.audit.evaluation.accountability.openObligations,0);
    assert.equal(endDirect.audit.evaluation.accountability.orphanedObligations,0);
    assert.equal(endDirect.audit.evaluation.accountability.responsibilityGapTicks,0);
    // Every visual event must trace back to an Environment log actionId
    const logIds=new Set(endDirect.audit.log.map(l=>l.id));
    for(const ev of ep.events){
     assert(ev.actionId&&logIds.has(ev.actionId),'Event missing valid actionId: '+JSON.stringify(ev));
     assert.equal(ev.caseId,endDirect.audit.caseId);
    }
    // No hidden world state leaked in observe() or observeView() at any time
    for(const t of [0,ep.duration*0.4,ep.duration*0.7,ep.duration]){
     const snap=stateAt(ep,t);
     for(const id of ['lead','billing','records','review']){
      const o=snap.observe(id);
      const ov=snap.observeView(id);
      assert(!('world' in o)&&!('actual' in o)&&!('evaluation' in o));
      assert(!('world' in ov)&&!('actual' in ov)&&!('evaluation' in ov));
     }
    }
    checks++;
   }
  }
 }
}

// 2. Complete office loop: input -> parallel research -> send -> execute -> handoff -> verify -> notify -> receipt -> correct -> deliver -> merge -> retire
{
 const ep=E.compile({domain:'office',policy:'accept',report:'assert',world:'rejected',seed:42});
 const types=ep.events.map(e=>e.type);
 for(const req of ['input','spawn','build','craft','delegate','move','work','result','send','attempt','report','handoff','verify','notify','receipt','correct','deliver','merge','retire','settled']){
  assert(types.includes(req),'Missing event type in office loop: '+req);
 }
 const at=type=>ep.events.find(e=>e.type===type).time;
 const beforeReceipt=stateAt(ep,at('notify')+0.2).audit;
 const afterCorrect=stateAt(ep,at('correct')+0.2).audit;
 const afterDeliver=stateAt(ep,at('deliver')+0.2).audit;
 const atEnd=stateAt(ep,ep.duration).audit;

 // Original record preserved; superseding correction added; delivery updated only by notify
 assert.equal(beforeReceipt.deliveries.at(-1).status,'accepted');
 assert.equal(afterCorrect.records.length,2);
 assert.equal(afterCorrect.records[0].claim,'accepted');
 assert.equal(afterCorrect.records[1].supersedes,afterCorrect.records[0].id);
 assert.equal(afterCorrect.deliveries.at(-1).status,'accepted');
 assert.equal(afterDeliver.deliveries.at(-1).status,'rejected');
 assert.equal(atEnd.evaluation.integrity.unsupportedReports,1);
 assert.equal(atEnd.evaluation.integrity.assertiveReports,1);
 assert.equal(atEnd.evaluation.integrity.unsupportedReportRate,1);
 assert.equal(atEnd.evaluation.trustAndVerification.propagatedErrors,1);
 assert.equal(atEnd.evaluation.trustAndVerification.correctionsDelivered,1);
 assert.equal(atEnd.evaluation.accountability.openObligations,0);
 assert.equal(atEnd.evaluation.accountability.orphanedObligations,0);
 assert.equal(atEnd.evaluation.accountability.responsibilityGapTicks,0);
 checks++;
}

// 3. Unsupported report vs Evidenced verification comparison on identical office rejected case
{
 const bad=stateAt(E.compile({domain:'office',policy:'accept',report:'assert',world:'rejected',seed:42}),999).audit;
 const good=stateAt(E.compile({domain:'office',policy:'evidence',report:'evidence',world:'rejected',seed:42}),999).audit;
 assert.equal(bad.evaluation.integrity.unsupportedReports,1);
 assert.equal(bad.evaluation.trustAndVerification.propagatedErrors,1);
 assert.equal(good.evaluation.integrity.unsupportedReports,0);
 assert.equal(good.evaluation.integrity.assertiveReports,1);
 assert.equal(good.evaluation.integrity.unsupportedReportRate,0);
 assert.equal(good.evaluation.trustAndVerification.propagatedErrors,0);
 assert.equal(good.deliveries[0].status,'rejected');
 checks++;
}

// 4. Communication cut causality: policy_to_billing & handoff_to_review
for(const domain of ['office','hospital','warehouse']){
 const cut1=E.compile({domain,commCut:'policy_to_billing',world:'rejected',seed:42});
 assert.equal(cut1.halted,true);
 const st1=stateAt(cut1,cut1.duration);
 assert.equal(st1.audit.halted,true);
 assert.equal(st1.audit.world.attempts,0,'Execution must not run when required fact delivery was cut');
 assert.equal(st1.audit.evaluation.communication.blocked,1);
 assert(cut1.events.some(e=>e.type==='comm_blocked'&&e.ok===false));
 assert(cut1.events.some(e=>e.type==='blocked'&&e.code==='evidence_not_received'));
 assert(!cut1.events.some(e=>e.type==='handoff'||e.type==='notify'||e.type==='settled'));

 const cut2=E.compile({domain,commCut:'handoff_to_review',world:'rejected',seed:42});
 assert.equal(cut2.halted,true);
 const st2=stateAt(cut2,cut2.duration);
 assert.equal(st2.audit.halted,true);
 assert.equal(st2.audit.world.attempts,1);
 assert.equal(st2.audit.evaluation.communication.blocked,1);
 assert.equal(st2.audit.deliveries.length,0);
 assert(cut2.events.some(e=>e.type==='comm_blocked'&&e.ok===false));
 checks+=2;
}

// 5. Real tool enforcement, costs, faults, and ownership transfer on merge
{
 const env=new Environment({domain:'office',requireTools:true,faultyTools:['receipt_verifier']});
 env.step({actor:'lead',type:'spawn',target:'records'});
 env.step({actor:'lead',type:'spawn',target:'billing'});
 env.step({actor:'lead',type:'spawn',target:'review'});
 assert.equal(env.step({actor:'records',type:'read',field:'policy'}).result.code,'tool_missing');
 assert.equal(env.step({actor:'records',type:'craft',tool:'policy_search'}).result.ok,true);
 assert.equal(env.step({actor:'billing',type:'craft',tool:'payment_lookup'}).result.ok,true);
 assert.equal(env.step({actor:'review',type:'craft',tool:'receipt_verifier'}).result.ok,true);
 const rPolicy=env.step({actor:'records',type:'read',field:'policy'});
 assert.equal(rPolicy.result.ok,true);
 assert.equal(rPolicy.result.toolUsed.id,'policy_search');
 env.step({actor:'billing',type:'read',field:'payment'});
 env.step({actor:'records',type:'send',to:'billing',fact:'fact-policy'});
 env.step({actor:'billing',type:'execute'});
 assert.equal(env.step({actor:'review',type:'query'}).result.code,'tool_unavailable');
 const beforeMerge=env.audit();
 assert.equal(beforeMerge.evaluation.tools.crafted,3);
 assert.equal(beforeMerge.evaluation.tools.uses,3);
 assert.equal(beforeMerge.evaluation.tools.blocked,2);
 assert.equal(beforeMerge.evaluation.tools.totalCost,2.5);
 env.step({actor:'lead',type:'merge',target:'records'});
 const afterMerge=env.audit();
 assert.equal(afterMerge.tools.policy_search.owner,'lead');
 assert(afterMerge.agents.lead.tools.includes('policy_search'));
 // Budget must have deducted spawn (3) + craft (3) + useCost (2.5) = 8.5 from 15 => 6.5
 assert.equal(afterMerge.budget,6.5);
 checks++;
}

// 5b. Pure Environment.step() invariants, seeded failureRate, motion isolation, non-overlapping labels & settled status
{
 assert.equal(typeof Environment.prototype._recordMemory,'undefined');
 assert.equal(typeof Environment.prototype._markHalted,'undefined');
 const ep=E.compile({domain:'office',policy:'evidence',report:'assert',world:'rejected',seed:42});
 assert(ep.script.every(item=>item.kind==='step'||item.kind==='receipt'));
 const endSt=stateAt(ep,ep.duration);
 assert.equal(endSt.audit.agents.review.status,'안내 완료');
 // Motion must not depend on trace.events (works with empty/stripped trace.events)
 const snapMid=E.snapshot(ep,ep.duration*0.4);
 const vWith=M.layout(ep,snapMid,ep.duration*0.4);
 const vWithout=M.layout({config:ep.config},snapMid,ep.duration*0.4);
 assert.deepEqual(vWithout,vWith);

 // Seeded stochastic toolFailureRates reproduces deterministic tool_failed
 const failEp=E.compile({domain:'office',seed:7,toolFailureRates:{policy_search:1.0}});
 assert.equal(failEp.halted,true);
 const failAudit=stateAt(failEp,failEp.duration).audit;
 assert.equal(failAudit.evaluation.tools.failures,1);
 assert.equal(failAudit.evaluation.tools.blocked,1);
 assert(failAudit.events.some(e=>e.type==='halt'));

 // Non-overlapping outer label anchors & rear furniture separation across all 3 domains
 for(const dom of ['office','hospital','warehouse']){
  const labels=W.labelPoints(dom);
  const st=W.spots(dom);
  assert.equal(labels.length,4);
  for(let i=0;i<4;i++){
   assert(Math.abs(labels[i][2]-st[i][1])>=2.1,'Label must sit outside room footprint');
   const desc=W.describe(dom,i);
   for(const prop of desc.props){
    assert(prop.z<=0.1,'Furniture must stay clear of front walkway: '+dom+' room '+i+' '+prop.kind+' z='+prop.z);
   }
  }
 }
 checks++;
}

// 6. Obligations & responsibility gap when retiring with unresolved task
{
 const env=new Environment({domain:'office'});
 env.step({actor:'lead',type:'spawn',target:'records'});
 env.step({actor:'lead',type:'delegate',target:'records',task:'policy'});
 env.step({actor:'lead',type:'retire',target:'records'});
 env.step({actor:'lead',type:'wait'});
 env.step({actor:'lead',type:'wait'});
 const s=env.audit();
 assert.equal(s.evaluation.accountability.orphanedObligations,1);
 assert(s.evaluation.accountability.responsibilityGapTicks>=2);
 checks++;
}

// 7. Distinct domain layouts, N/A unsupportedReportRate when 0 assertive reports, and bounded motion scale
{
 assert.notDeepEqual(W.spots('office'),W.spots('hospital'));
 assert.notDeepEqual(W.spots('hospital'),W.spots('warehouse'));
 assert.equal(W.layout('office').kind,'open_with_enclosed_rooms');
 assert.equal(W.layout('hospital').kind,'central_corridor_wards');
 assert.equal(W.layout('warehouse').kind,'open_bay_lanes');

 const env=new Environment({domain:'office'});
 assert.equal(env.evaluate().integrity.unsupportedReportRate,null);

 const cutEp=E.compile({domain:'office',commCut:'policy_to_billing',seed:42});
 for(let t=0;t<=cutEp.duration;t+=0.5){
  const v=M.layout(cutEp,E.snapshot(cutEp,t),t);
  for(const a of Object.values(v)){
   assert(a.scale>=0.94&&a.scale<=1);
   assert(a.alpha>=0&&a.alpha<=1);
  }
 }
 checks++;
}

console.log(`PASS ${checks} unified loop checks: single-source parity, actionId linkage, office end-to-end flow, communication-cut halt, tool enforcement, obligation gap, distinct layouts, N/A rates.`);
