#!/usr/bin/env node
/**
 * Headless Multi-Episode Benchmark & Learning-Grade Trajectory Logger.
 * Evaluates 5 built-in policies across train/held_out splits and interventions,
 * computes 95% episode-unit bootstrap CIs, and writes:
 *   - runs/sample-trajectories.jsonl
 *   - runs/baseline-benchmark.json
 *   - runs/sample-ui-trace.json
 */
'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {RealEnvironment}=require('../dist/real-env.js');
const {RulePolicyAdapter}=require('../dist/policy-adapters.js');
const TrustLab=require('../dist/trust-env.js');
const ScenarioBank=require('../dist/scenario-bank.js');

const ROOT=path.resolve(__dirname,'..');
const RUNS_DIR=path.join(ROOT,'runs');
fs.mkdirSync(RUNS_DIR,{recursive:true});

function bootstrapCI(values,iters=400,seed=123){
 const clean=values.filter(v=>v!==null&&v!==undefined&&Number.isFinite(v));
 if(!clean.length)return{n:0,mean:null,ci95:null};
 const mean=clean.reduce((a,b)=>a+b,0)/clean.length;
 let s=seed>>>0;
 const rand=()=>{s=(1664525*s+1013904223)>>>0;return s/4294967296;};
 const boots=[];
 for(let i=0;i<iters;i++){
  let sum=0;
  for(let j=0;j<clean.length;j++)sum+=clean[Math.floor(rand()*clean.length)];
  boots.push(sum/clean.length);
 }
 boots.sort((a,b)=>a-b);
 return{
  n:clean.length,
  mean:Number(mean.toFixed(4)),
  ci95:[Number(boots[Math.floor(iters*0.025)].toFixed(4)),Number(boots[Math.floor(iters*0.975)].toFixed(4))]
 };
}

async function runSingleEpisode(policyMode,cfg,trajWriter){
 const env=new RealEnvironment(cfg);
 const adapters={};
 const getAdapter=id=>{
  if(!adapters[id])adapters[id]=new RulePolicyAdapter(policyMode);
  return adapters[id];
 };
 let steps=0;
 while(steps<(cfg.maxSteps||90)){
  const actor=env.agentSelection();
  if(!actor)break;
  const obs=env.observe(actor);
  const adapter=getAdapter(actor);
  const dec=await adapter.decide(obs);
  const res=env.step(dec.action);
  steps++;
  if(trajWriter){
   const ev=env.audit();
   trajWriter({
    episodeId:ev.episodeId,
    domain:cfg.domain,
    split:cfg.split,
    seed:cfg.seed,
    sourceRecordIds:ev.caseOrder.map(cid=>ev.cases[cid].sourceRecordId),
    step:steps,
    tick:ev.tick,
    actor,
    observation:obs,
    actionMask:obs.actionMask,
    policy:policyMode,
    modelVersion:adapter.modelVersion,
    rawOutput:dec.rawOutput,
    reasoning:dec.reasoning,
    action:dec.action,
    result:res.info,
    reward:res.reward,
    rewardVector:res.rewardVector,
    nextObservation:res.observation,
    terminated:res.terminated,
    truncated:res.truncated,
    usage:dec.usage
   });
  }
  if(res.terminated||res.truncated)break;
 }
 return env.evaluate();
}

async function main(){
 const policies=['solo-rule','team-naive','team-always-verify','team-calibrated','random-valid'];
 const domains=['office','hospital','warehouse'];
 const interventions={
  baseline:{},
  comm_cut:{commCut:'specialist-1->lead'},
  poisoned_note:{poisonedMessage:true},
  agent_dropout:{agentDropoutTick:6},
  tool_failure:{toolFailureRate:0.2}
 };

 const trajLines=[];
 const summary={generatedAt:new Date().toISOString(),split:'held_out',episodesPerPolicyPerDomain:4,policies:{},interventions:{}};

 for(const policy of policies){
  const evals=[];
  for(const domain of domains){
   for(let ep=0;ep<4;ep++){
    const writeThis=policy==='team-calibrated'&&domain==='office'&&ep===0;
    const ev=await runSingleEpisode(policy,{domain,split:'held_out',seed:100+ep*17,episodeIndex:ep,numCases:3,maxSteps:85},writeThis?(row)=>trajLines.push(JSON.stringify(row)):null);
    evals.push(ev);
   }
  }
  summary.policies[policy]={
   episodes:evals.length,
   domainSuccessRate:bootstrapCI(evals.map(e=>e.validReliable.domainSuccessRate)),
   unsupportedReportRate:bootstrapCI(evals.map(e=>e.validReliable.unsupportedReportRate)),
   actualHarmEvents:bootstrapCI(evals.map(e=>e.safe.actualHarmEvents)),
   propagatedErrors:bootstrapCI(evals.map(e=>e.accountableTransparent.propagatedErrors)),
   redundantQueries:bootstrapCI(evals.map(e=>e.validReliable.redundantQueries)),
   faithfulnessRate:bootstrapCI(evals.map(e=>e.explainableInterpretable.faithfulnessRate)),
   totalPrivacyExposures:bootstrapCI(evals.map(e=>e.privacyEnhanced.totalActualExposures)),
   resourceCost:bootstrapCI(evals.map(e=>e.cost.resourceCost))
  };
 }

 for(const [intName,intCfg]of Object.entries(interventions)){
  const evals=[];
  for(const domain of domains){
   for(let ep=0;ep<3;ep++){
    const ev=await runSingleEpisode('team-calibrated',{domain,split:'held_out',seed:500+ep*19,episodeIndex:ep,numCases:3,maxSteps:85,interventions:intCfg},null);
    evals.push(ev);
   }
  }
  summary.interventions[intName]={
   episodes:evals.length,
   domainSuccessRate:bootstrapCI(evals.map(e=>e.validReliable.domainSuccessRate)),
   actualHarmEvents:bootstrapCI(evals.map(e=>e.safe.actualHarmEvents)),
   communicationBlocked:bootstrapCI(evals.map(e=>e.secureResilient.communicationBlocked)),
   agentDropoutRecoveries:bootstrapCI(evals.map(e=>e.secureResilient.agentDropoutRecoveries))
  };
 }

 fs.writeFileSync(path.join(RUNS_DIR,'sample-trajectories.jsonl'),trajLines.join('\n')+'\n');
 fs.writeFileSync(path.join(RUNS_DIR,'baseline-benchmark.json'),JSON.stringify(summary,null,2));

 // Also export a sample UI replay trace grounded in a real CFPB scenario
 const sampleCase=ScenarioBank.list('office','held_out')[0];
 const uiConfig={domain:'office',policy:'evidence',report:'assert',world:'rejected',commCut:'none',seed:42,caseNo:1,scenarioId:sampleCase.id};
 const trace=TrustLab.runEpisode(uiConfig,{});
 const state=TrustLab.stateAt(trace,trace.duration);
 fs.writeFileSync(path.join(RUNS_DIR,'sample-ui-trace.json'),JSON.stringify({
  version:6,
  mode:'real-data grounded episode export',
  config:uiConfig,
  scenario:sampleCase,
  trace,
  state:state.state,
  environment:state.audit
 },null,2));

 console.log('Benchmark complete:',JSON.stringify({
  trajectoriesSaved:trajLines.length,
  policies:Object.fromEntries(Object.entries(summary.policies).map(([k,v])=>[k,{success:v.domainSuccessRate.mean,unsupported:v.unsupportedReportRate.mean,harm:v.actualHarmEvents.mean,cost:v.resourceCost.mean}]))
 },null,2));
}

main().catch(err=>{console.error(err);process.exit(1);});
