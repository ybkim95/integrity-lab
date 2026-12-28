(function(scope){
'use strict';
const TrustLab=typeof require==='function'?require('./trust-env.js'):scope.TrustLab;
const Workplaces=typeof require==='function'?require('./workplaces.js'):scope.Workplaces;
const clone=x=>JSON.parse(JSON.stringify(x));
const spots=[[-3,2.25],[-3,-2.25],[3,-2.25],[3,2.25]];
const domains=TrustLab.DOMAINS;

function compile(config={},retained={}){
 return TrustLab.runEpisode(config,retained);
}

function snapshot(trace,time){
 return TrustLab.stateAt(trace,time).state;
}

function observe(state,id){
 if(typeof state._observe==='function')return state._observe(id);
 const a=state.agents[id];
 if(!a)throw Error('Unknown agent');
 return clone({
  id:a.id,name:a.name,role:a.role,status:a.status,task:a.task,tools:a.tools,
  permissions:a.permissions,knowledge:a.knowledge,inbox:a.inbox,memory:a.memory,
  obligations:a.obligations||[],decision:a.decision||null,record:a.record,
  history:a.history,alive:a.alive,mergedInto:a.mergedInto||null
 });
}

function domainSpots(domain){
 return Workplaces?.spots?Workplaces.spots(domain):spots;
}

const api={domains,spots,domainSpots,compile,snapshot,observe};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else scope.Ecosystem=api;
})(typeof globalThis!=='undefined'?globalThis:this);
