import { Worker } from 'node:worker_threads'
import { resolve } from 'node:path'
import { randomInt } from 'node:crypto'

const instructionPattern=/^(?:place|move|put) (?:the )?(sphere|cube|cylinder) (?:at|to|on) (?:the )?goal[.!]?$/i
export const supportsRealityTask=text=>typeof text==='string'&&text.length<=120&&instructionPattern.test(text.trim())
export class RealityTaskService{
 constructor(db){this.db=db;this.busy=false;this.last=0}
 async run(userId,instruction){
  if(!supportsRealityTask(instruction))return {error:'Use: Move the sphere, cube or cylinder to the goal.'}
  if(typeof userId!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(userId))return {error:'Invalid visitor'}
  if(this.busy||Date.now()-this.last<1500)return {error:'Ari is busy. Try again shortly.'}
  this.busy=true;this.last=Date.now()
  try{
   const key='reality-experience-v1:'+userId
   const row=await this.db('config').where('key',key).first()
   let snapshot=null
   if(row?.value&&row.value.length<=32000){try{snapshot=JSON.parse(row.value)}catch{}}
   const seed=randomInt(1,2147483647)
   const output=await new Promise((resolveResult,reject)=>{
    const worker=new Worker(resolve('experiments/reality-engine/resident-worker.mjs'),{
     workerData:{instruction:instruction.trim(),seed,snapshot},resourceLimits:{maxOldGenerationSizeMb:96,maxYoungGenerationSizeMb:24}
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
   await this.db('config').insert({key,value}).onConflict('key').merge({value})
   const {result,events,frames,geometry}=output
   return {result,events,frames,geometry,seed,stored:true,experienceCount:output.memory.history.length}
  }catch(e){console.error('Reality task failed:',e.message);return {error:'Task unavailable or exceeded its budget.'}}
  finally{this.busy=false}
 }
}
