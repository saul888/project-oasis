// Scene-cluster paired bootstrap; descriptive only, not a blinded confirmatory test.
import fs from 'node:fs'
import assert from 'node:assert/strict'
export function pairedAnalysis(rows,baseline,method,metrics,{replicates=5000,seed=314159}={}){
 const groups=new Map(),matches=new Map()
 for(const row of rows){
  if(row.generated===false)continue
  const label=row.label??row.mode??row.policy
  if(![baseline,method].includes(label))continue
  const cluster=JSON.stringify([row.env??null,row.seed,row.index??null])
  const key=JSON.stringify([cluster,row.condition??null])
  if(!matches.has(key))matches.set(key,{cluster})
  const p=matches.get(key)
  if(p[label])throw Error('Duplicate paired row: '+key)
  p[label]=row
 }
 for(const p of matches.values()){
  if(!p[baseline]||!p[method])throw Error('Unpaired trial')
  if(!groups.has(p.cluster))groups.set(p.cluster,[])
  groups.get(p.cluster).push(p)
 }
 const clusters=[...groups.values()]
 if(!clusters.length)throw Error('No paired clusters')
 const value=(r,m)=>m==='success'?Number(r.success):m.startsWith('searchStats.')?r.searchStats?.[m.split('.')[1]]:r[m]
 const diffs=clusters.map(g=>Object.fromEntries(metrics.map(m=>[m,g.map(p=>{
  const a=value(p[baseline],m),b=value(p[method],m)
  if(!Number.isFinite(a)||!Number.isFinite(b))throw Error('Missing numeric metric '+m)
  return b-a
 })])))
 let state=seed>>>0;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296}
 const avg=(arrays)=>{const a=arrays.flat();return a.reduce((x,y)=>x+y,0)/a.length}
 const samples=Object.fromEntries(metrics.map(m=>[m,[]]))
 for(let i=0;i<replicates;i++){
  const draw=Array.from({length:clusters.length},()=>diffs[Math.floor(rand()*clusters.length)])
  for(const m of metrics)samples[m].push(avg(draw.map(x=>x[m])))
 }
 const output={}
 for(const m of metrics){
  const a=samples[m].sort((a,b)=>a-b)
  output[m]={meanDifference:avg(diffs.map(x=>x[m])),percentile95:[a[Math.floor(.025*(a.length-1))],a[Math.ceil(.975*(a.length-1))]]}
 }
 return {baseline,method,clusters:clusters.length,pairs:matches.size,replicates,seed,difference:'method minus baseline',metrics:output,warning:'Exploratory scene-cluster bootstrap; small, public development samples, no multiplicity adjustment or noninferiority claim. Degenerate intervals do not imply zero uncertainty in the population.'}
}
if(process.argv[2]==='--self-test'){
 const rows=[{seed:1,index:1,condition:'a',mode:'full',success:true,x:5},{seed:1,index:1,condition:'a',mode:'selective',success:true,x:2},{seed:2,index:1,condition:'a',mode:'full',success:false,x:7},{seed:2,index:1,condition:'a',mode:'selective',success:true,x:4}]
 const a=pairedAnalysis(rows,'full','selective',['success','x'],{replicates:100})
 assert.equal(a.pairs,2);assert.equal(a.metrics.success.meanDifference,.5);assert.deepEqual(a.metrics.x.percentile95,[-3,-3])
 assert.throws(()=>pairedAnalysis(rows.slice(1),'full','selective',['x']))
 console.log('PASS paired bootstrap self-test')
}else{
 const [, ,input,baseline,method,...metrics]=process.argv
 if(!input||!baseline||!method||!metrics.length)throw Error('Usage: node scripts/oasis-paired-analysis.mjs <raw.json> <baseline> <method> <metric> ...')
 const data=JSON.parse(fs.readFileSync(input,'utf8'))
 console.log(JSON.stringify(pairedAnalysis(data.rows,baseline,method,metrics),null,2))
}
