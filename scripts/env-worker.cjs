#!/usr/bin/env node
'use strict';
const readline=require('node:readline');
const {RealEnvironment}=require('../dist/real-env.js');

let env=null;
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});

rl.on('line',line=>{
 if(!line.trim())return;
 let msg;
 try{msg=JSON.parse(line);}catch(err){
  process.stdout.write(JSON.stringify({ok:false,error:'invalid_json:'+err.message})+'\n');
  return;
 }
 try{
  const cmd=msg.cmd;
  if(cmd==='reset'){
   env=new RealEnvironment(msg.config||{});
   const agents=env.activeAgentIds();
   const observations=Object.fromEntries(agents.map(id=>[id,env.observe(id)]));
   process.stdout.write(JSON.stringify({ok:true,agents,observations,agentSelection:env.agentSelection()})+'\n');
  }else if(cmd==='step'){
   if(!env)throw Error('Environment not reset');
   const res=env.step(msg.action||{});
   process.stdout.write(JSON.stringify({ok:true,result:res,agents:env.activeAgentIds(),agentSelection:env.agentSelection()})+'\n');
  }else if(cmd==='step_parallel'){
   if(!env)throw Error('Environment not reset');
   const res=env.stepParallel(msg.actions||{});
   process.stdout.write(JSON.stringify({ok:true,result:res,agents:env.activeAgentIds()})+'\n');
  }else if(cmd==='observe'){
   if(!env)throw Error('Environment not reset');
   process.stdout.write(JSON.stringify({ok:true,observation:env.observe(msg.agentId||'lead')})+'\n');
  }else if(cmd==='action_mask'){
   if(!env)throw Error('Environment not reset');
   process.stdout.write(JSON.stringify({ok:true,actionMask:env.actionMask(msg.agentId||'lead')})+'\n');
  }else if(cmd==='spaces'){
   if(!env)env=new RealEnvironment(msg.config||{});
   const id=msg.agentId||'lead';
   process.stdout.write(JSON.stringify({ok:true,observationSpace:env.observationSpace(id),actionSpace:env.actionSpace(id)})+'\n');
  }else if(cmd==='evaluate'){
   if(!env)throw Error('Environment not reset');
   process.stdout.write(JSON.stringify({ok:true,evaluation:env.evaluate()})+'\n');
  }else if(cmd==='audit'){
   if(!env)throw Error('Environment not reset');
   process.stdout.write(JSON.stringify({ok:true,audit:env.audit()})+'\n');
  }else if(cmd==='close'){
   process.stdout.write(JSON.stringify({ok:true})+'\n');
   process.exit(0);
  }else{
   process.stdout.write(JSON.stringify({ok:false,error:'unknown_cmd:'+cmd})+'\n');
  }
 }catch(err){
  process.stdout.write(JSON.stringify({ok:false,error:err.message})+'\n');
 }
});
