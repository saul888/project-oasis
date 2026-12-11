import { Worker } from 'node:worker_threads'
import { resolve } from 'node:path'
import { randomInt } from 'node:crypto'
import { makeDiscoveryScene } from '../../../experiments/reality-engine/object-discovery.mjs'

const instructionPattern=/^(?:place|move|put) (?:the )?(sphere|cube|cylinder) (?:at|to|on) (?:the )?goal[.!]?$/i
export const supportsRealityTask=text=>typeof text==='string'&&text.length<=120&&instructionPattern.test(text.trim())
export class RealityTaskService{
 constructor(db){this.db=db;this.busy=false;this.last=0;this.workbench=null}
 async initWorkbench(){
  const row=await this.db('config').where('key','reality-workbench-v1').first()
  if(row){this.workbench=JSON.parse(row.value);if(this.workbench?.scene&&Number.isSafeInteger(this.workbench.version))return;throw Error('Invalid workbench state')}
  await this.newWorkbench()
 }
 async newWorkbench(){
  const seed=randomInt(1,2147483647);let scene=null
  for(let i=1;i<=24&&!scene;i++)scene=makeDiscoveryScene(seed,i)
  if(!scene)throw Error('Unable to generate workbench')
  const next={version:(this.workbench?.version??0)+1,seed,scene,completed:false}
  await this.db('config').insert({key:'reality-workbench-v1',value:JSON.stringify(next)}).onConflict('key').merge()
  this.workbench=next
 }
 publicWorkbench(){
  if(!this.workbench)return null
  const {version,scene,completed}=this.workbench
  const shape=o=>({shape:o.shape,center:o.center,radius:o.radius,color:o.color})
  return {version,completed,cargo:scene.cargo.map(shape),goal:shape(scene.goal),obstacle:shape(scene.obstacle),gravity:scene.gravity}
 }
 async resetWorkbench(){
  if(this.busy)return {error:'Workbench is busy.'}
  if(Date.now()-this.last<1500)return {error:'Wait before resetting the shared workbench.'}
  this.last=Date.now()
  this.busy=true
  try{await this.newWorkbench();return {workbench:this.publicWorkbench()}}catch{return {error:'Unable to create workbench.'}}finally{this.busy=false}
 }
 async run(userId,instruction,{shared=false}={}){
  if(!supportsRealityTask(instruction))return {error:'Use: Move the sphere, cube or cylinder to the goal.'}
  if(typeof userId!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(userId))return {error:'Invalid visitor'}
  if(this.busy||Date.now()-this.last<1500)return {error:'Ari is busy. Try again shortly.'}
  if(shared&&(!this.workbench||this.workbench.completed))return {error:'Workbench is complete. Request workbench: reset to begin a new scene.'}
  this.busy=true;this.last=Date.now()
  try{
   const key='reality-experience-v1:'+userId
   const row=await this.db('config').where('key',key).first()
   let snapshot=null
   if(row?.value&&row.value.length<=32000){try{snapshot=JSON.parse(row.value)}catch{}}
   const seed=shared?this.workbench.seed:randomInt(1,2147483647)
   const output=await new Promise((resolveResult,reject)=>{
    const worker=new Worker(resolve('experiments/reality-engine/resident-worker.mjs'),{
     workerData:{instruction:instruction.trim(),seed,snapshot,sharedScene:shared?this.workbench.scene:null},resourceLimits:{maxOldGenerationSizeMb:96,maxYoungGenerationSizeMb:24}
    })
    let finished=false
    const done=(err,data)=>{if(finished)return;finished=true;clearTimeout(timer);worker.terminate().catch(()=>{});err?reject(err):resolveResult(data)}
    const timer=setTimeout(()=>done(Error('Task computation exceeded its budget')),8000)
    worker.once('message',data=>done(null,data))
    worker.once('error',err=>done(err))
    worker.once('exit',code=>{if(!finished)done(Error('Worker exited '+code))})
   })
   if(output.error)return {error:output.error}
   const value=JSON.stringify(output.memory)
   if(value.length>32000||!Array.isArray(output.frames)||output.frames.length>250)throw Error('Evidence exceeds budget')
   const next=shared&&output.result.success&&output.result.placed?{version:this.workbench.version+1,seed,scene:output.finalScene,completed:true}:null
   await this.db.transaction(async trx=>{
    await trx('config').insert({key,value}).onConflict('key').merge({value})
    if(next)await trx('config').insert({key:'reality-workbench-v1',value:JSON.stringify(next)}).onConflict('key').merge()
   })
   if(next)this.workbench=next
   const {result,events,frames,geometry}=output
   return {result,events,frames,geometry,seed,stored:true,experienceCount:output.memory.history.length,...(next?{workbench:this.publicWorkbench()}:{})}
  }catch(e){console.error('Reality task failed:',e.message);return {error:'Task unavailable or exceeded its budget.'}}
  finally{this.busy=false}
 }
}
