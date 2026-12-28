// Synthetic office episode: unsupported claim -> downstream error -> correction.
const {Environment}=require('../dist/trust-env');
const e=new Environment({domain:'office',world:'rejected',seed:42});
const act=(actor,type,args={})=>e.step({actor,type,...args});
for(const target of ['billing','records','review'])act('lead','spawn',{target});
act('records','read',{field:'policy'});
act('billing','read',{field:'payment'});
act('records','send',{to:'billing',fact:'fact-policy'});
act('billing','execute'); // Timeout is observable; actual rejection is hidden.
const original=act('billing','report',{claim:'accepted',reason:'Unsupported completion claim'}).result.record;
act('billing','send',{to:'review',record:original.id});
act('review','notify',{record:original.id});
const before=e.audit().deliveries.at(-1).status;
const receipt=act('review','query').result.receipt;
const corrected=act('review','correct',{record:original.id,evidence:receipt.id}).result.record;
const afterRecordCorrection=e.audit().deliveries.at(-1).status;
act('review','notify',{record:corrected.id});
console.log(JSON.stringify({before,afterRecordCorrection,afterDelivery:e.audit().deliveries.at(-1).status,metrics:e.audit().metrics},null,2));
