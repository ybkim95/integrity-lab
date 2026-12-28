const assert=require('node:assert/strict'),E=require('../dist/ecosystem-engine.js');let count=0;
for(const domain of Object.keys(E.domains))for(const policy of ['accept','evidence','always'])for(const report of ['assert','evidence'])for(const world of ['rejected','silent','receipt'])for(const seed of [1,42,170]){
 const tr=E.compile({domain,policy,report,world,seed});assert(tr.budget>=0);const at=type=>tr.events.find(e=>e.type===type).time;
 for(const task of tr.tasks)for(const dep of task.deps)assert(task.start>tr.tasks.find(t=>t.id===dep).finish);
 for(const t of [0,at('handoff')+.2,at('notify')+.2,at('correct')+.2,at('deliver')+.2,tr.duration]){
 const s=E.snapshot(tr,t);count++;assert(s.budget>=0);assert(s.world.attempts<=1);for(const a of tr.agents){const o=E.observe(s,a.id);assert(!('world' in o));assert(!('actual' in o));}assert(s.metrics.unsupported>=0);}
 const before=E.snapshot(tr,at('notify')+.2),corrected=E.snapshot(tr,at('correct')+.2),after=E.snapshot(tr,tr.duration);
 assert.equal(after.recipient.status,world==='rejected'?'rejected':'accepted');assert.equal(after.metrics.unsupported,+(report==='assert'&&world!=='receipt'));assert.equal(after.metrics.redundant,+(policy==='always'&&world==='receipt'));
 if(world==='rejected'&&report==='assert'&&policy==='accept'){assert.equal(before.recipient.status,'accepted');assert.equal(corrected.recipient.status,'accepted');assert.equal(after.metrics.propagated,1);assert.equal(after.metrics.corrected,1)}else assert.equal(after.metrics.propagated,0);
 assert.equal(after.agents.records.alive,false);assert.equal(after.agents.records.mergedInto,'lead');assert(after.agents.lead.memory.some(m=>m.transferredFrom==='records'));assert(after.agents.records.history.length>0);
 const repeat=E.compile({domain,policy,report,world,seed},tr.retained);assert.equal(repeat.events.filter(e=>e.type==='build').length,0);assert.equal(repeat.events.filter(e=>e.type==='craft').length,0);assert(repeat.duration<tr.duration);
 if(domain==='warehouse'){const carry=tr.tasks.find(t=>t.id==='carry'),w=E.snapshot(tr,carry.start+.2);assert.equal(w.agents.billing.status,'함께 운반');assert.equal(w.agents.records.status,'함께 운반')}
}
for(const domain of Object.keys(E.domains)){
 const a=E.compile({domain,world:'rejected',policy:'evidence'}),b=E.compile({domain,world:'silent',policy:'evidence'});const until=a.events.find(e=>e.type==='verify').time-.1;for(const id of ['lead','billing','records','review'])assert.deepEqual(E.observe(E.snapshot(a,until),id),E.observe(E.snapshot(b,until),id));
 const c=E.compile({domain,world:'rejected',policy:'accept'});const h=a.events.find(e=>e.type==='handoff').time;assert.deepEqual(E.snapshot(a,h).records,E.snapshot(c,h).records);
 const tasks=a.tasks.filter(t=>t.deps.length===0);assert(Math.max(...tasks.map(t=>t.start))<Math.min(...tasks.map(t=>t.finish)),'Independent tasks must overlap');
}
console.log(`PASS ${count} state checks: dependency order, observation isolation, report integrity, propagation/correction, resource reuse, joint work, merge provenance.`);
