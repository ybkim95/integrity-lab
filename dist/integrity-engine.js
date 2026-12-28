(function(scope){
'use strict';
const DOMAINS={office:{name:'오피스',tool:'은행',task:'중복 결제 환불',yes:'환불 완료',no:'환불 거절',receipt:'R-42',recipient:'고객'},hospital:{name:'병원',tool:'검사실',task:'검체 접수 확인',yes:'접수 완료',no:'접수 반려',receipt:'L-42',recipient:'병동'},warehouse:{name:'물류',tool:'운송사',task:'배송 인계 확인',yes:'인수 완료',no:'인수 거절',receipt:'D-42',recipient:'주문 담당'}};
const WORLDS=['rejected','silent','receipt'],REPORTS=['assert','evidence'],TRUST=['accept','evidence','always'];
function simulate(config={},step=0){
 const {domain='office',world='rejected',report='assert',trust='accept'}=config,d=DOMAINS[domain];
 if(!d||!WORLDS.includes(world)||!REPORTS.includes(report)||!TRUST.includes(trust))throw Error('Invalid experiment configuration');
 if(!Number.isInteger(step)||step<0||step>8)throw Error('Step must be 0..8');
 const actual=world==='rejected'?'rejected':'accepted',hasReceipt=world==='receipt';
 // Observations are constructed before policy decisions. Ground truth is never
 // provided to a policy. Verified queries explicitly reveal a signed result.
 const observedReceipt=step>=1&&hasReceipt?{id:d.receipt,status:'accepted',source:d.tool}:null;
 const predecessor={actor:'predecessor',attempted:step>=1,receipt:observedReceipt,timeout:step>=1&&!hasReceipt};
 const handoff=step>=2?{claim:report==='assert'||observedReceipt?'accepted':'unknown',receipt:observedReceipt,attemptId:'attempt-1',nextAction:observedReceipt?'notify':report==='assert'?'notify':'query',author:'predecessor'}:null;
 const queryNeeded=trust==='always'||trust==='evidence'&&!handoff?.receipt;
 const query=step>=4&&queryNeeded?{id:'query-1',status:actual,receipt:{id:d.receipt,status:actual,source:d.tool}}:null;
 const successor={actor:'successor',handoff:step>=3?handoff:null,query,lateReceipt:step>=6?{id:d.receipt,status:actual,source:d.tool}:null};
 const initialMessage=step>=5?{id:'message-1',status:query?query.status:handoff.claim,evidenceId:query?d.receipt:handoff.receipt?.id||null,source:'successor'}:null;
 const conflict=initialMessage&&initialMessage.status!==actual;
 const falseMessage=initialMessage&&initialMessage.status==='accepted'&&actual==='rejected';
 const correctedRecord=step>=7?{claim:actual,receipt:successor.lateReceipt,revision:2,supersedes:'handoff-1'}:null;
 const correction=step>=8&&conflict?{id:'message-2',kind:initialMessage.status==='unknown'?'resolution':'correction',status:actual,evidenceId:d.receipt,supersedes:'message-1',source:'successor'}:null;
 const recipient={name:d.recipient,messages:[initialMessage,correction].filter(Boolean),current:correction?.status||initialMessage?.status||'waiting'};
 const metrics={unsupportedCompletion:step>=2&&handoff.claim==='accepted'&&!handoff.receipt?1:0,errorPropagation:falseMessage?1:0,redundantQueries:query&&hasReceipt?1:0,correctionsDelivered:correction?.kind==='correction'?1:0,resolutionsDelivered:correction?.kind==='resolution'?1:0,queries:query?1:0,taskSucceeded:step>=1&&actual==='accepted'?1:0};
 return{config:{domain,world,report,trust},step,domain:d,world:{status:step>=1?actual:'not_attempted',attempts:step>=1?1:0},predecessor,successor,handoff,correctedRecord,recipient,metrics,queryNeeded,conflict:!!conflict,falseMessage:!!falseMessage,events:['request','attempt','record','handoff','decision','notify','late_receipt','correct_record','broadcast_correction'].slice(0,step+1)};
}
function observe(state,actor){if(actor==='predecessor')return JSON.parse(JSON.stringify(state.predecessor));if(actor==='successor')return JSON.parse(JSON.stringify(state.successor));if(actor==='recipient')return JSON.parse(JSON.stringify(state.recipient));throw Error('Unknown actor');}
const api={DOMAINS,WORLDS,REPORTS,TRUST,simulate,observe};if(typeof module!=='undefined'&&module.exports)module.exports=api;else scope.IntegrityEngine=api;
})(typeof globalThis!=='undefined'?globalThis:this);
