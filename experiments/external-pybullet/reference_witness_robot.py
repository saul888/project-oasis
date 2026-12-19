"""070: independently surveyed, binary projection beams in PyBullet.

Three banks use different fixed lateral/vertical grids and directions; each
returns only positive beam survey coordinates, never hit position/body ID.
Evaluator sees identity/extrema. These are simulated devices, not hardware.
"""
import argparse,itertools,json,time
from pathlib import Path
import numpy as np
import pybullet as p
from group_witness_robot import GroupWorld,IO,shifted,acquire as acquire068
from diameter_task import MOVE_PAD,contains,translation,goal_box,predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK
from support_release import ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW
from reference_witness import reference_bound,challenge,choose_active

FAMILIES=('clean','small','source-shift','common-pos','common-neg','common-switch','common-ref0','common-subtle','common-drop0','common-ref2bad','common-allref','common-no-ref','clutter','oversize')
MODES=('legacy-068','single-ref','robust-full','robust-prefix','robust-active')
SEEDS=(70051,70052,70053,70054)
PHASES=('carry','arrival','pre-unload','withdraw','final')
LO=(.23,-.32);HI=(.781,.431)
OFF=(0.,.003,.006);STEP=.010;TILE=8

def original_shift(family,phase):
    if phase.startswith('source'):return (0.,0.)
    if family=='common-neg':return (-.160,0.)
    if family=='common-switch':return {'carry':(.16,0.),'arrival':(0.,-.16),'pre-unload':(-.16,0.),'withdraw':(0.,.16),'final':(.10,-.10)}[phase]
    if family.startswith('common-'):return (.160,0.)
    return (0.,0.)
def reference_shift(family,bank,axis):
    if axis!=0:return 0.
    if family=='common-ref0' and bank==0:return .160
    if family=='common-subtle' and bank==0:return .075
    if family=='common-ref2bad' and bank in (0,1):return .160
    if family=='common-allref':return .160
    return 0.
def dropped_bank(family,bank):return family=='common-no-ref' or family=='common-drop0' and bank==0
def coords(bank,a,tile):
    q=np.arange(LO[a]+OFF[bank],HI[a],STEP)
    return q[tile*TILE:(tile+1)*TILE]
def tiles(banks=(0,1,2)):
    return [(b,a,k,float(np.mean(z))) for b in banks for a in (0,1) for k in range((len(np.arange(LO[a]+OFF[b],HI[a],STEP))+TILE-1)//TILE) if len(z:=coords(b,a,k))]
def levels(bank,air):
    return np.arange(.145+bank*.004,.325,.018) if air else np.arange(.009+bank*.004,.109,.015)

class RefWorld(GroupWorld):
    def __init__(self,seed,family):
        base={'small':'small','source-shift':'source-shift','clutter':'range-clutter','oversize':'oversize'}.get(family,'asym-offset' if seed%2 else 'balanced-offset')
        super().__init__(seed,base);self.family070=family;self.phase070='carry';self.ref_queries=self.ref_rays=self.ref_hits=0
    def set_phase(self,ph):self.phase070=ph
    def look(self,i,phase):
        if not phase.startswith('source'):self.phase070=phase
        r=super().look(i,phase);dx=original_shift(self.family070,phase);e=self.raw_events[-1]
        if dx!=(0.,0.):r=shifted(r,dx);e['reported']=r;e['injected']=list(dx)
        return r
    def range_scan(self,i,phase,air):
        r=super().range_scan(i,phase,air);dx=original_shift(self.family070,phase);e=self.raw_events[-1]
        if dx!=(0.,0.):r=shifted(r,dx);e['reported']=r;e['injected']=list(dx)
        return r
    def _shift(self,r,kind):
        dx=original_shift(self.family070,self.phase070)
        if dx==(0.,0.):return r
        if kind=='contact':r['cells']=[[x+dx[0],y+dx[1],z] for x,y,z in r['cells']]
        else:r['cells']=[[[x+dx[0],y+dx[1]],v] for (x,y),v in r['cells']]
        r['packet']=shifted(r['packet'],dx);self.raw_events[-1]['reported']=r
        return r
    def contact(self):return self._shift(super().contact(),'contact')
    def pressure(self):return self._shift(super().pressure(),'pressure')
    def reference(self,bank,axis,tile,air,phase):
        self.ref_queries+=1
        q=coords(bank,axis,tile);zz=levels(bank,air);pairs=list(itertools.product(q,zz))
        other=1-axis;starts=np.zeros((len(pairs),3));ends=starts.copy()
        direction=1 if bank==0 or bank==2 and axis==0 else -1
        starts[:,axis]=ends[:,axis]=[x for x,z in pairs];starts[:,2]=ends[:,2]=[z for x,z in pairs]
        edges=(.16,.86) if other==0 else (-.42,.50)
        starts[:,other],ends[:,other]=edges if direction==1 else edges[::-1]
        good=[];wrong=masked=0;rays=0;ids=[]
        unavailable=dropped_bank(self.family070,bank)
        if not unavailable:
            hits=p.rayTestBatch(starts.tolist(),ends.tolist(),numThreads=1);rays=len(hits);self.ref_rays+=rays
            for i,(r,(x,z)) in enumerate(zip(hits,pairs)):
                body=r[0]
                if body<0 or body==self.plane:continue
                if body==self.robot:masked+=1;continue
                # Survey-grid position only; no range/hit XYZ is used.
                val=float(x+.002*np.sin(self.seed068*.17+bank*1.73+axis*2.11+int(round(x*1000))*.023))
                good.append(val);ids.append(i);wrong+=int(body!=self.obj)
        raw=[min(good),max(good)] if good else None;dx=reference_shift(self.family070,bank,axis)
        interval=[v+dx for v in raw] if raw else None
        packet=dict(bank=bank,axis=axis,tile=tile,interval=interval)
        self.ref_hits+=len(good)
        self.mark('reference-beam',phase=phase,air=air,packet=packet,raw=raw,positive_indices=ids,rays=rays,masked=masked,wrong_hits=wrong,unavailable=unavailable,injected=dx)
        return packet

class RefIO(IO):
    def __init__(self,w):
        super().__init__(w);self.set_phase=w.set_phase;self.reference=w.reference

def acquire(io,phase,mode,purpose,pad=0.):
    io.set_phase(phase);air=purpose in ('translate','arrive');ar=io.contact() if air else io.pressure();old=ar['packet']
    # Ignore old XY entirely, including would-be pressure containment. Preserve
    # independent load/height gate; XY challenge is diagnostic only.
    gate=bool(old is not None and (old['zmin']>.12 if air else ar['load']>=.12 and not ar['robot_contact']))
    hint=io.tip()[:2] if air else [.48,.20]
    single=mode=='single-ref';remaining=tiles((0,) if single else (0,1,2))
    remaining.sort(key=lambda z:(abs(z[3]-hint[z[1]]),z[0],z[1],z[2]))
    packets=[];history=[];seq=[]
    def decide():
        b=reference_bound(packets,single);q=translation(b,goal_box(),MOVE_PAD)
        ok=bool(gate and (q['certified'] if purpose=='translate' else contains(b,goal_box(),pad)))
        return dict(bound=b,translation=q,certified=ok,anchor_conflict=challenge(b,old))
    history.append(decide())
    while remaining:
        h=history[-1]
        if mode!='robust-full' and (h['certified'] or h['bound']['status']=='inconsistent' or not gate):break
        item=choose_active(remaining,packets,h['bound'],purpose,pad,hint) if mode=='robust-active' else remaining[0]
        remaining.remove(item);b,a,k,_=item
        packets.append(io.reference(b,a,k,air,phase));seq.append([b,a,k]);history.append(decide())
    a=dict(phase=phase,purpose=purpose,pad=pad,air=air,mode=mode,anchor_record=ar,gate=gate,hint=hint,packets=packets,sequence=seq,history=history,**history[-1])
    io.mark('reference-acquisition',record=a);return a

def controller(io,mode):
    # Same 068 physical sequence; explicitly tag phase before legacy sensing
    # so phase-varying injection affects the contact/pressure and remotes together.
    def get(phase,purpose,pad=0.):
        io.set_phase(phase)
        return acquire068(io,phase,'group-adaptive',purpose,pad) if mode=='legacy-068' else acquire(io,phase,mode,purpose,pad)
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
    io.mark('withdraw-start',certified=True,bound=a['bound'],pad=PAD_WITHDRAW,predicted=pred)
    io.fingers(.04,2.);io.move([*xy,LIFT]);io.move(PARK);io.mark('withdraw-end',certified=True,predicted=pred)
    v=get('final','verify')
    return finish('verified' if v['certified'] else 'not verified',True,True,True,v['certified'],True)

def trial(seed,family,mode):
    w=RefWorld(seed,family);start=time.perf_counter()
    try:
        io=RefIO(w);ans=controller(io,mode)
        return dict(seed=seed,family=family,mode=mode,**ans,**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,ref_queries=w.ref_queries,ref_rays=w.ref_rays,ref_hits=w.ref_hits,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()
def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
