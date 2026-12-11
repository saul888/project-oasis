import {RealityStore,CapabilityLearner,initialWorld,observe,step,identify,plan,parseLaw,solved} from './engine.mjs'
const $=id=>document.getElementById(id)
let store=new RealityStore(),learner=new CapabilityLearner(),branch=null,counter=0,busy=false
const wait=ms=>new Promise(r=>setTimeout(r,ms))
function draw(id,w){
 const grid=$(id+'-grid');grid.replaceChildren()
 if(!w)return
 for(let y=0;y<w.height;y++)for(let x=0;x<w.width;x++){
  const c=document.createElement('div');c.className='cell'
  const at=p=>p[0]===x&&p[1]===y
  if(w.walls.some(at))c.classList.add('wall')
  if(at(w.goal))c.classList.add('goal')
  if(at(w.agent)){c.classList.add('agent');c.textContent='A'}
  if(at(w.crate)){c.classList.add('crate');c.textContent='C'}
  if(at(w.crate)&&at(w.goal))c.classList.add('solved')
  grid.append(c)
 }
 $(id+'-info').textContent='Gravity: '+w.rules.gravity+' · Tick: '+w.tick+(solved(w)?' · Goal reached':'')
}
function render(){draw('origin',store.read('origin'));draw('branch',branch?store.read(branch):null);for(const el of document.querySelectorAll('[data-action],#solve'))el.disabled=busy||!branch;$('fork').disabled=busy||counter>=10;$('teach').disabled=busy;$('transfer').disabled=busy||learner.contacts.length!==1;$('reset').disabled=busy}
function report(s){$('status').textContent=s}
function evidence(s){if($('evidence').textContent==='Evidence will appear here.')$('evidence').textContent='';$('evidence').textContent+=s+'\n'}
$('fork').onclick=()=>{try{const law=parseLaw($('law').value);const id='reality-'+(counter+1);store.fork('origin',id,law);counter++;branch=id;report('Created '+id+' with gravity '+law.gravity+'. Original branch remains unchanged.');evidence('Fork '+id+': '+JSON.stringify(law));render()}catch(e){report(e.message)}}
$('teach').onclick=()=>{try{const demo={...initialWorld(),rules:{gravity:'none',contact:'push'}};const after=step(demo,'right');learner.fitContact([{before:observe(demo),action:'right',after:observe(after)}]);report('Ari observed a successful push in an independent zero-gravity demonstration.');evidence('Contact hypotheses remaining: '+learner.contacts.join(', '));render()}catch(e){report(e.message)}}
for(const b of document.querySelectorAll('[data-action]'))b.onclick=()=>{if(branch&&!busy){store.act(branch,b.dataset.action);render()}}
async function run(id){
 const w=store.read(id),inferred=identify(learner,w)
 evidence('Probe observations: '+inferred.samples.length+' · inferred '+JSON.stringify(inferred.model))
 const result=plan(observe(w),inferred.model)
 if(!result)return {ok:false,message:'No uniquely inferred model or no reachable solution.'}
 evidence('Searched '+result.expanded+' states; selected '+result.actions.length+' actions.')
 for(const a of result.actions){store.act(id,a);render();await wait(160)}
 const ok=solved(store.read(id))
 return {ok,message:ok?'Goal reached by a newly planned sequence.':'Validation failed.'}
}
$('solve').onclick=async()=>{busy=true;render();try{const r=await run(branch);report(r.message)}catch(e){report(e.message)}finally{busy=false;render()}}
$('transfer').onclick=async()=>{busy=true;render();try{
 const id='transfer-'+(++counter);store.fork('origin',id,{walls:[[3,1],[4,3]],goal:[6,5]});branch=id
 const r=await run(id);$('transfer-result').textContent=r.message+' Original reality remains unchanged.'
 evidence('Transfer validated: '+r.ok+'; original tick '+store.read('origin').tick)
}catch(e){$('transfer-result').textContent=e.message}finally{busy=false;render()}}
$('reset').onclick=()=>{store=new RealityStore();learner=new CapabilityLearner();branch=null;counter=0;$('branch-info').textContent='No alternative yet.';$('transfer-result').textContent='';$('evidence').textContent='Evidence will appear here.';report('Origin is unchanged. Create a branch to begin.');render()}
render()
