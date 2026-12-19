"""072: vertical ray strips challenge horizontal coverage; preserve 071 policy."""
import argparse,itertools,json,time
from pathlib import Path
import numpy as np
import pybullet as p
from enclosure_witness_robot import EnclosureWorld,EnclosureIO,acquire as acquire071,FAMILIES as OLD_FAMILIES,missing,corrupt
from enclosure_witness import LOW,N,STEP,TILE,choices,initial,update
from cross_view_witness import evaluate,choose,exhausted_impossible
from diameter_task import predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK
from support_release import ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW

FAMILIES=OLD_FAMILIES+('vertical-two-bad','thin-crossfault','needle','thin-offset')
MODES=('horizontal-071','vertical-only','hybrid-full','hybrid-active')
SEEDS=(72051,72052,72053,72054)
def basefamily(f):
    return {'vertical-two-bad':'oversize','thin-crossfault':'thin-wing','needle':'thin-wing','thin-offset':'thin-wing'}.get(f,f)
def vmissing(f,b):return f=='all-missing' or f=='common-drop0' and b==0
def vcorrupt(f,b,a,i,clear):
    if f=='common-bad0' and b==0:return True
    if f in ('vertical-two-bad','thin-crossfault') and b in (0,1) and a==0:
        if not .465<=LOW[a]+STEP*(i+.5)<=.515:return True
    return clear
class CrossWorld(EnclosureWorld):
    def __init__(self,s,f):
        super().__init__(s,basefamily(f));self.family072=f
        self.vertical_queries=self.vertical_rays=self.vertical_blocked=0
        if f in ('needle','thin-offset'):
            # Slender attached crossbar, 1.6 mm tall and 1.6 mm wide.
            # Deliberately narrower than the vertical transverse sample pitch.
            pp=[('box',(0.,0.,0.),(.025,.018,.025)),('box',(0.,.006,.018),(.105,.0008,.0008))] if f=='needle' else [('box',(0.,0.,0.),(.025,.018,.025)),('box',(.044,0.,.018),(.069,.013,.0008))]
            p.removeBody(self.obj);self.parts=pp;rgba=[.95,.025,.025,1] if self.cfg['color']=='red' else [.95,.025,.9,1]
            col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],collisionFramePositions=[q[1] for q in pp])
            vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],visualFramePositions=[q[1] for q in pp],rgbaColors=[rgba]*len(pp))
            self.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[*self.cfg['initial'][:2],.026])
            p.changeDynamics(self.obj,-1,lateralFriction=.8,rollingFriction=.002);self._settle(100)
    def vertical(self,b,a,k,air,phase):
        self.vertical_queries+=1;other=1-a
        n=min(TILE,N[a]-k*TILE);cross=N[other]
        unavailable=vmissing(self.family072,b);raw=rep=None;blocked=[];nr=robot=otherhit=0
        if not unavailable:
            # Public independently staggered XY grid, vertical line through
            # fixed bounded height interval (not a hidden target height).
            x=LOW[a]+STEP*(np.arange(k*TILE,k*TILE+n)+.5)+(b-1)*.002
            y=LOW[other]+STEP*(np.arange(cross)+.5)+(1-b)*.002
            starts=np.zeros((n*cross,3));ends=starts.copy()
            starts[:,a]=ends[:,a]=np.repeat(x,cross)
            starts[:,other]=ends[:,other]=np.tile(y,n)
            starts[:,2]=.281 if air else .060
            ends[:,2]=.150 if air else .001
            hits=p.rayTestBatch(starts.tolist(),ends.tolist(),numThreads=1);nr=len(hits)
            ids=np.array([h[0] for h in hits]);mask=(ids>=0)&(ids!=self.plane)
            blocked=np.flatnonzero(mask).tolist();robot=int(np.sum(ids==self.robot));otherhit=int(np.sum(mask&(ids!=self.robot)&(ids!=self.obj)))
            raw=(~mask.reshape(n,cross).any(1)).tolist();rep=[vcorrupt(self.family072,b,a,k*TILE+i,x) for i,x in enumerate(raw)]
            self.vertical_rays+=nr;self.vertical_blocked+=len(blocked)
        packet=dict(bank=b,axis=a,tile=k,clear=rep)
        self.mark('vertical-survey',phase=phase,air=air,packet=packet,raw_clear=raw,blocked_indices=blocked,rays=nr,robot_hits=robot,other_hits=otherhit,unavailable=unavailable)
        return packet

class CrossIO(EnclosureIO):
    def __init__(self,w):super().__init__(w);self.vertical=w.vertical

def acquire(io,phase,mode,purpose,pad=0.):
    if mode=='horizontal-071':return acquire071(io,phase,'negative-selective',purpose,pad)
    io.set_phase(phase);air=purpose in ('translate','arrive');ar=io.contact() if air else io.pressure();old=ar['packet']
    gate=bool(old is not None and (old['zmin']>.12 if air else ar['load']>=.12 and not ar['robot_contact']))
    hint=io.tip()[:2] if air else [.48,.20]
    mods=('V',) if mode=='vertical-only' else ('H','V')
    raw={k:initial() for k in mods};remaining={k:choices() for k in mods}
    for rs in remaining.values():rs.sort(key=lambda z:(-abs(z[3]-hint[z[1]]),z[0],z[1],z[2]))
    packets=[];seq=[];history=[]
    h,states=evaluate(raw,gate,purpose,pad);history.append(h)
    stop='exhausted'
    while any(remaining.values()):
        if mode!='hybrid-full':
            if h['certified']:stop='certified';break
            if not gate:stop='physical-gate';break
            if h['bound']['status']=='inconsistent':stop='inconsistent';break
            if exhausted_impossible(remaining,states,purpose,pad):stop='exhausted-local';break
            item=choose(remaining,raw,states,hint,purpose,pad)
            if item is None:stop='no-eligible';break
        else:
            k=next(k for k in mods if remaining[k]);item=(k,remaining[k][0])
        k,z=item;remaining[k].remove(z);b,a,t,_=z
        p=io.survey(b,a,t,air,phase) if k=='H' else io.vertical(b,a,t,air,phase)
        update(raw[k],p);packets.append(p);seq.append([k,b,a,t])
        h,states=evaluate(raw,gate,purpose,pad);history.append(h)
    a=dict(phase=phase,purpose=purpose,pad=pad,air=air,mode=mode,anchor_record=ar,gate=gate,hint=hint,packets=packets,sequence=seq,history=history,stop=stop,**history[-1])
    io.mark('cross-acquisition',record=a);return a

def controller(io,mode):
    def get(phase,purpose,pad=0.):
        io.set_phase(phase)
        return acquire(io,phase,mode,purpose,pad)
    def finish(reason,lifted=False,release=False,withdraw=False,verified=False,attempted=False):
        return dict(reason=reason,lifted=lifted,release_authorized=release,withdrawal_authorized=withdraw,verified=verified,release_attempted=attempted)
    g=select_source(io)
    if g is None:return finish('no lift')
    a=get('carry','translate')
    if not a['certified']:retreat(io,g);return finish('carry unresolved',True)
    if not move_delta(io,a,a['translation']['command'],True):retreat(io,g);return finish('lost transport grasp',True)
    a=get('arrival','arrive')
    if not a['certified']:retreat(io,g);return finish('arrival unresolved',True)
    io.set_phase('pre-unload')
    if not ground(io,g,True):retreat(io,g);return finish('no supported descent',True)
    a=get('pre-unload','release',PAD_TOTAL)
    if not a['certified']:retreat(io,g);return finish('pre-unload gate refused',True)
    io.mark('unload-start',bound=a['bound'],pre_gate=True,certified=True,pad=PAD_TOTAL,predicted=predicted_footprint(a['bound'],[0.,0.],PAD_TOTAL))
    for force in SQUEEZE:
        io.fingers(0,force);t=io.tactile();pr=io.pressure();io.mark('unload-step',force=force,tactile=t,pressure=pr)
    io.mark('unload-end')
    a=get('withdraw','release',PAD_WITHDRAW)
    if not a['certified']:retreat(io,g);return finish('withdrawal gate refused',True,True,attempted=True)
    xy=io.tip()[:2];pred=predicted_footprint(a['bound'],[0.,0.],PAD_WITHDRAW)
    io.mark('withdraw-start',bound=a['bound'],certified=True,pad=PAD_WITHDRAW,predicted=pred)
    io.fingers(.04,2.);io.move([*xy,LIFT]);io.move(PARK);io.mark('withdraw-end',certified=True,predicted=pred)
    v=get('final','verify')
    return finish('verified' if v['certified'] else 'not verified',True,True,True,v['certified'],True)

def trial(seed,family,mode):
    w=CrossWorld(seed,family);start=time.perf_counter()
    try:
        r=controller(CrossIO(w),mode)
        return dict(seed=seed,family=family,mode=mode,**r,**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,ref_queries=w.ref_queries,ref_rays=w.ref_rays,ref_hits=w.ref_hits,enclosure_queries=w.enclosure_queries,enclosure_rays=w.enclosure_rays,enclosure_blocked=w.enclosure_blocked,vertical_queries=w.vertical_queries,vertical_rays=w.vertical_rays,vertical_blocked=w.vertical_blocked,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()
def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',type=int,nargs='+',default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
