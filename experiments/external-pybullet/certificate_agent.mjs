// JSON-lines bridge: fixed task, past reports, and additional camera readings only.
import readline from 'node:readline'
import {createJointTracker} from '../reality-engine/joint-change-certificates.mjs'
import {compactPair} from '../reality-engine/compact-pair-bound.mjs'
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity})
let tracker,config,counts,memo,ranges,bounds,snapshot,stats
const sum=a=>a.reduce((x,y)=>x+y,0),key=c=>c.flat().join(','),inc=(c,i,y)=>c.map((v,j)=>j===i?v.map((x,k)=>x+Number(k===y)):v)
function range(c){const k=key(c);if(!ranges.has(k))ranges.set(k,tracker.noisyRange(config.w,config.E,config.B,c));return ranges.get(k)}
function lb(c){const k=key(c);if(!bounds.has(k))bounds.set(k,compactPair(snapshot,config.E,config.B,config.w,config.threshold,config.cost,c));return bounds.get(k)}
function solve(c){
 const k=key(c);if(memo.has(k))return memo.get(k)
 stats.nodes++
 const q=range(c),{threshold,E,w,cost}=config
 if(!q)throw Error('inconsistent transcript')
 if(q[0]>=threshold||q[1]<threshold){const z={answer:Number(q[0]>=threshold),i:null,v:0};memo.set(k,z);return z}
 const candidates=[]
 for(let i=0;i<w.length;i++)if(sum(c[i])<2*E+1){
  const kids=[0,1].map(y=>inc(c,i,y)).filter(x=>range(x))
  const width=Math.max(...kids.map(x=>range(x)[1]-range(x)[0]))
  candidates.push({i,kids,score:((q[1]-q[0])-width)/cost[i]})
 }
 candidates.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i)
 if(!candidates.length)throw Error('ambiguous beyond read cap')
 if(config.mode==='greedy')return {i:candidates[0].i}
 let best={v:Infinity,i:null}
 const worse=(v,i)=>v>best.v||(v===best.v&&best.i!==null&&i>best.i)
 for(const z of candidates){
  if(worse(cost[z.i],z.i))continue
  const kids=z.kids.map(x=>({x,v:lb(x)})).sort((a,b)=>b.v-a.v)
  if(worse(cost[z.i]+kids[0].v,z.i)){stats.pruned++;continue}
  stats.branches++;let v=0,cut=false
  for(const k of kids){v=Math.max(v,solve(k.x).v);if(worse(v+cost[z.i],z.i)){cut=true;break}}
  if(!cut){v+=cost[z.i];if(v<best.v||(v===best.v&&z.i<best.i))best={v,i:z.i}}
 }
 if(!Number.isFinite(best.v))throw Error('no finite plan')
 memo.set(k,best);return best
}
for await(const line of rl){
 try{
  const cmd=JSON.parse(line)
  if(cmd.op==='init'){
   config=cmd;tracker=createJointTracker(cmd.initial,cmd.E,cmd.B)
   for(const h of cmd.history)if(!tracker.update(h.k,h.obs))throw Error('inconsistent history')
   counts=cmd.initial.map(()=>[0,0]);memo=new Map();ranges=new Map();bounds=new Map();snapshot=tracker.snapshot()
   stats={nodes:0,branches:0,pruned:0}
  }else if(cmd.op==='read'){
   if(cmd.i<0||cmd.i>=counts.length||![0,1].includes(cmd.y)||sum(counts[cmd.i])>=2*config.E+1)throw Error('bad reading')
   counts=inc(counts,cmd.i,cmd.y)
  }else throw Error('bad operation')
  const start=performance.now(),result=solve(counts)
  console.log(JSON.stringify({...result,range:range(counts),stats:{...stats,rangeCalls:ranges.size,boundCalls:bounds.size},ms:performance.now()-start}))
 }catch(e){console.log(JSON.stringify({error:String(e)}))}
}
