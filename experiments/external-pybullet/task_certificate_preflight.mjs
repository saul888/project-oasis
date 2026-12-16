import assert from 'node:assert/strict'
import {createTaskBridge} from './task_certificate_agent.mjs'
const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
let pathsTested=0,decisions=0,checks=0;
const check=(p,m)=>{assert.ok(p,m);checks++};
for(let seed=61001;seed<61025;seed++){
 const r=rng(seed),n=4,initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),history=[],E=1,B=1,w=Array.from({length:n},()=>1+Math.floor(r()*3)),cost=Array.from({length:n},()=>1+Math.floor(r()*3)),threshold=Math.ceil(w.reduce((x,y)=>x+y,0)/2);
 for(let t=0;t<3;t++){truth[Math.floor(r()*n)]^=1;history.push({k:1,obs:[[t,truth[t]]]})}
 const cfg={op:"init",initial,history,E,B,w,cost,threshold};
 const handle=createTaskBridge(),first=handle(cfg);let z=first,reads=0;
 while(z.status==="observe"){check(Number.isInteger(z.i),"bad query");const y=truth[z.i]^Number(reads===0&&seed%2===0);z=handle({op:"read",i:z.i,y});reads++;decisions++;check(reads<=12,"cap")}
 check(z.status==="certified"&&z.answer===Number(w.reduce((s,x,i)=>s+x*truth[i],0)>=threshold),"wrong answer");pathsTested++;
 check(handle({op:"read",i:0,y:0}).status==="fault","post terminal");
 check(handle({op:"read",i:0,y:0}).status==="fault","fault latch");
 const bad=createTaskBridge();check(bad({op:"read",i:0,y:0}).status==="fault","unsolicited");
 const a=bad(cfg);if(a.status==="observe"){check(bad({op:"read",i:a.i,y:2}).status==="fault","malformed");check(bad({op:"read",i:a.i,y:0}).status==="fault","fault latch")}
 check(bad(cfg).status!=="fault","reset");
 const malformed={...cfg,cost:[0,1,1,1]};check(bad(malformed).status==="fault","invalid init");check(bad({op:"read",i:0,y:0}).status==="fault","old session leaked")
}
console.log(JSON.stringify({pathsTested,decisions,checks},null,2));
