"""071: binary full-column surveys, no target size prior.
Any ray hit except floor is blocked, including robot; never use target identity.
Three channels share surveyed horizontal cells but have distinct z/directions.
"""
import argparse,itertools,json,time
from pathlib import Path
import numpy as np
import pybullet as p
from reference_witness_robot import RefWorld,RefIO,acquire as acquire070
from diameter_task import MOVE_PAD,contains,translation,goal_box,predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK
from support_release import ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW
from enclosure_witness import LOW,N,STEP,RADIUS,TILE,choices,initial,update,enclosure,select

FAMILIES=('clean','small','source-shift','common-pos','oversize','wide','too-wide','common-bad0','common-drop0','clutter','thin-wing','two-falseclear','all-missing')
MODES=('positive-070','negative-single','negative-full','negative-prefix','negative-selective')
SEEDS=(71051,71052,71053,71054)
PHASES=('carry','arrival','pre-unload','withdraw','final')
def levels(b,air):
    # Public vertical detection slabs, not target-specific geometry (test
    # deliberate thin features). Conservative on every intercepted object.
    return np.arange(.175+b*.004,.285,.012) if air else np.arange(.006+b*.004,.036,.012)
def grid(b,a,k):
    # each bank independently surveyed within the same 10mm indexed cell
    return LOW[a]+STEP*(np.arange(k*TILE,min((k+1)*TILE,N[a]))+.5)+(b-1)*.002
def missing(f,b):return f=='all-missing' or f=='common-drop0' and b==0
def corrupt(f,b,a,i,clear):
    if f=='common-bad0' and b==0:return True
    if f=='two-falseclear' and b in (0,1) and a==0:
        # Two correlated false-clear banks hide x outside a *fixed public*
        # narrow central band; no true pose is used for attack or decisions.
        x=LOW[a]+STEP*(i+.5)
        if x<.465 or x>.515:return True
    return clear

class EnclosureWorld(RefWorld):
    def __init__(self,seed,family):
        base='common-pos' if family in ('common-bad0','common-drop0','two-falseclear','all-missing') else family if family in ('clean','small','source-shift','common-pos','oversize','clutter') else 'clean'
        super().__init__(seed,base);self.family071=family;self.enclosure_queries=self.enclosure_rays=self.enclosure_blocked=0
        if family in ('wide','too-wide','thin-wing','two-falseclear'):
            half=.0925 if family=='wide' else .121 if family=='too-wide' else .071 if family=='two-falseclear' else .025
            if family=='thin-wing':
                # A symmetric thin overhang in the true collision geometry:
                # main block plus continuous 1.6mm-thick horizontal flange.
                pp=[('box',(0.,0.,0.),(.025,.018,.025)),('box',(0.,0.,.018),(.105,.013,.0008))]
            else:pp=[('box',(0.,0.,0.),(half,.018,.025))]
            p.removeBody(self.obj);self.parts=pp
            rgba=[.95,.025,.025,1] if self.cfg['color']=='red' else [.95,.025,.9,1]
            col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],collisionFramePositions=[q[1] for q in pp])
            vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],visualFramePositions=[q[1] for q in pp],rgbaColors=[rgba]*len(pp))
            self.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[*self.cfg['initial'][:2],.026])
            p.changeDynamics(self.obj,-1,lateralFriction=.8,rollingFriction=.002);self._settle(100)
        # Match 070's baseline failure injection for bank-0 unavailable/corrupt.
        if family=='common-drop0':self.family070='common-drop0'
        if family=='common-bad0':self.family070='common-ref0'
        if family=='all-missing':self.family070='common-no-ref'
        if family=='two-falseclear':self.family070='common-ref2bad'
    def survey(self,b,a,k,air,phase):
        self.enclosure_queries+=1
        xx=grid(b,a,k);zz=levels(b,air);pts=list(itertools.product(xx,zz));other=1-a
        unavailable=missing(self.family071,b);rows=[];nr=0;hit_robot=0;hit_other=0
        if not unavailable:
            starts=np.zeros((len(pts),3));ends=starts.copy()
            starts[:,a]=ends[:,a]=[x for x,z in pts];starts[:,2]=ends[:,2]=[z for x,z in pts]
            lr=(LOW[other],LOW[other]+N[other]*STEP)
            direction=1 if b==0 or b==2 and a==0 else -1
            starts[:,other],ends[:,other]=lr if direction==1 else lr[::-1]
            hits=p.rayTestBatch(starts.tolist(),ends.tolist(),numThreads=1);nr=len(hits)
            for h in hits:
                body=h[0]
                # Any obstruction retained, including self. Policy receives
                # only clear status, not identity or depth. Floor exempt.
                rows.append(body>=0 and body!=self.plane)
                hit_robot+=int(body==self.robot);hit_other+=int(body>=0 and body not in (self.robot,self.plane,self.obj))
            self.enclosure_rays+=nr;self.enclosure_blocked+=sum(rows)
            raw=[not any(rows[i*len(zz):(i+1)*len(zz)]) for i in range(len(xx))]
            reported=[corrupt(self.family071,b,a,k*TILE+i,v) for i,v in enumerate(raw)]
        else:raw=reported=None
        packet=dict(bank=b,axis=a,tile=k,clear=reported)
        self.mark('enclosure-survey',phase=phase,air=air,packet=packet,raw_clear=raw,blocked_indices=[i for i,v in enumerate(rows) if v],rays=nr,robot_hits=hit_robot,other_hits=hit_other,unavailable=unavailable)
        return packet

class EnclosureIO(RefIO):
    def __init__(self,w):super().__init__(w);self.survey=w.survey

def acquire(io,phase,mode,purpose,pad=0.):
    io.set_phase(phase);air=purpose in ('translate','arrive');ar=io.contact() if air else io.pressure();old=ar['packet']
    gate=bool(old is not None and (old['zmin']>.12 if air else ar['load']>=.12 and not ar['robot_contact']))
    hint=io.tip()[:2] if air else [.48,.20];single=mode=='negative-single'
    remaining=choices((0,) if single else (0,1,2))
    remaining.sort(key=lambda z:(-abs(z[3]-hint[z[1]]),z[0],z[1],z[2]))
    packets=[];seq=[];history=[];raw=initial()
    def decide():
        b,poss,mask=enclosure(raw,single);q=translation(b,goal_box(),MOVE_PAD)
        ok=bool(gate and (q['certified'] if purpose=='translate' else contains(b,goal_box(),pad)))
        # 105mm prior is not used: record only if new upper bound itself
        # supports it. Wider objects can still be task compatible.
        valid_size=bool(b['box'] is not None and max(y-x for x,y in zip(*b['box']))<=.105)
        return dict(bound=b,translation=q,certified=ok,old_size_upper_certified=valid_size),poss,mask
    h,poss,mask=decide();history.append(h)
    while remaining:
        if mode!='negative-full' and (h['certified'] or h['bound']['status']=='inconsistent' or not gate):break
        item=select(remaining,raw,poss,mask,hint,purpose,pad) if mode=='negative-selective' else remaining[0]
        remaining.remove(item);b,a,k,_=item
        packet=io.survey(b,a,k,air,phase);update(raw,packet);packets.append(packet);seq.append([b,a,k])
        h,poss,mask=decide();history.append(h)
    a=dict(phase=phase,purpose=purpose,pad=pad,air=air,mode=mode,anchor_record=ar,gate=gate,hint=hint,packets=packets,sequence=seq,history=history,**history[-1])
    io.mark('enclosure-acquisition',record=a);return a

def controller(io,mode):
    def get(phase,purpose,pad=0.):
        io.set_phase(phase)
        return acquire070(io,phase,'robust-prefix',purpose,pad) if mode=='positive-070' else acquire(io,phase,mode,purpose,pad)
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
    w=EnclosureWorld(seed,family);start=time.perf_counter()
    try:
        r=controller(EnclosureIO(w),mode)
        return dict(seed=seed,family=family,mode=mode,**r,**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,ref_queries=w.ref_queries,ref_rays=w.ref_rays,ref_hits=w.ref_hits,enclosure_queries=w.enclosure_queries,enclosure_rays=w.enclosure_rays,enclosure_blocked=w.enclosure_blocked,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()
def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',type=int,nargs='+',default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
