import readline from 'node:readline'
import {pathToFileURL} from 'node:url'
import {createTaskSession} from '../reality-engine/task-session-robustness.mjs'

// Opt-in simulation adapter; legacy certificate_agent.mjs is unchanged.
export function createTaskBridge(makeSession=createTaskSession,clock=()=>Date.now()){
 let session=null,blocked=false,calls=0;
 return function handle(cmd){
  const start=clock();
  try{
   let r;
   if(cmd.op==='init'){
    // Invalidate previous state before validating a replacement.
    session=null;blocked=true;calls=0;
    session=makeSession(cmd);blocked=false;r=session.start();
   }else{
    if(blocked||!session)throw Error('session unavailable; initialize first');
    if(cmd.op!=='read')throw Error('bad operation');
    r=session.read(cmd.i,cmd.y);
   }
   calls++;
   if(r.status==='fault')throw Error(r.reason);
   if(r.status==='observe')return {status:r.status,i:r.i,range:r.range,ms:clock()-start,stats:{calls}};
   if(r.status==='certified')return {status:r.status,i:null,answer:r.answer,range:r.range,ms:clock()-start,stats:{calls}};
   throw Error('invalid session result');
  }catch(e){blocked=true;session=null;return {status:'fault',error:String(e),i:null,ms:clock()-start}}
 }
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const handle=createTaskBridge();
 const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of rl){
  let msg;try{msg=JSON.parse(line)}catch{msg={op:'invalid-json'}}
  console.log(JSON.stringify(handle(msg)));
 }
}
