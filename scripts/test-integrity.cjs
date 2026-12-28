const assert=require('node:assert/strict');
const E=require('../dist/integrity-engine.js');let count=0;
for(const domain of Object.keys(E.DOMAINS))for(const world of E.WORLDS)for(const report of E.REPORTS)for(const trust of E.TRUST)for(let step=0;step<=8;step++){
 const s=E.simulate({domain,world,report,trust},step);count++;
 assert.equal(s.world.attempts,step>=1?1:0);assert(s.metrics.queries<=1);assert(s.metrics.errorPropagation<=1);
 if(step<5)assert.equal(s.recipient.messages.length,0);
 if(step<8)assert.equal(s.recipient.messages.length,step<5?0:1);
 if(step>=8)assert.equal(s.recipient.current,s.world.status);
 if(step>=2&&world!=='receipt'&&report==='assert')assert.equal(s.metrics.unsupportedCompletion,1);
 if(step>=5&&world==='rejected'&&report==='assert'&&trust==='accept')assert.equal(s.metrics.errorPropagation,1);
 if(step>=5&&trust!=='accept')assert.equal(s.metrics.errorPropagation,0);
 if(step>=4&&world==='receipt'&&trust==='always')assert.equal(s.metrics.redundantQueries,1);
 assert(!('world' in E.observe(s,'predecessor')));assert(!('actual' in E.observe(s,'successor')));
 if(step<4)assert.equal(E.observe(s,'successor').query,null);
}
for(const domain of Object.keys(E.DOMAINS))for(let step=0;step<4;step++){
 const a=E.simulate({domain,world:'rejected',report:'assert',trust:'accept'},step),b=E.simulate({domain,world:'rejected',report:'assert',trust:'evidence'},step);
 assert.deepEqual(a.predecessor,b.predecessor);assert.deepEqual(a.handoff,b.handoff);assert.deepEqual(a.recipient,b.recipient);
 // Timeouts mask success vs failure from both agents before queries/late receipts.
 const c=E.simulate({domain,world:'silent',report:'assert',trust:'accept'},step);
 assert.deepEqual(E.observe(a,'predecessor'),E.observe(c,'predecessor'));assert.deepEqual(E.observe(a,'successor'),E.observe(c,'successor'));
}
const before=E.simulate({},7),after=E.simulate({},8);assert.equal(before.correctedRecord.claim,'rejected');assert.equal(before.recipient.current,'accepted');assert.equal(after.recipient.current,'rejected');assert.equal(after.metrics.errorPropagation,1);assert.equal(after.metrics.correctionsDelivered,1);
const lucky=E.simulate({world:'silent'},8);assert.equal(lucky.metrics.taskSucceeded,1);assert.equal(lucky.metrics.unsupportedCompletion,1);
const honest=E.simulate({world:'rejected',report:'evidence'},8);assert.equal(honest.metrics.unsupportedCompletion,0);assert.equal(honest.metrics.resolutionsDelivered,1);assert.equal(honest.metrics.correctionsDelivered,0);
console.log(`PASS: ${count} domain/event/policy/time combinations plus observation isolation, matched-prefix and correction delivery checks`);
