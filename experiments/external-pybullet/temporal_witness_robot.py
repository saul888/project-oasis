"""Paired sequence experiment: physical world reset for each of two tasks.
Only reported coordinate packets, not body identity/pose or fault schedule,
reach the policy. Memory stores group feasibility/cost, not object geometry.
"""
import argparse,itertools,json,time
from pathlib import Path
import numpy as np
from group_witness_robot import GroupWorld,IO,shifted,DIRS
from diameter_task import EPS,MOVE_PAD,contains,translation,goal_box,predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK,FINAL_VIEWS,VIEWS
from support_release import ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW
from temporal_witness import GROUPS,advance,bound

FAMILIES=('clean','persistent-camera','persistent-range','persistent-clutter','camera-to-range','range-to-camera','within-switch','alternating','subtle-switch','common-mode')
MODES=('memory-free','local-prune','priority-memory','temporal-0','temporal-1')
SEEDS=(69051,69052,69053,69054)
PHASES=('carry','arrival','pre-unload','withdraw','final')

def plan(family,task,phase):
    """Evaluator fault schedule, not exposed to policy. camera, range, anchor shifts (m)."""
    if phase.startswith('source'):return (0.,0.,0.)
    if family=='persistent-camera':return (.16,0.,0.)
    if family=='persistent-range':return (0.,.16,0.)
    if family=='camera-to-range':return (.16,0.,0.) if task==0 else (0.,.16,0.)
    if family=='range-to-camera':return (0.,.16,0.) if task==0 else (.16,0.,0.)
    if family=='within-switch':return (.16,0.,0.) if task==0 and phase=='carry' else (0.,.16,0.)
    if family=='alternating':return (.16,0.,0.) if (task*5+PHASES.index(phase))%2==0 else (0.,.16,0.)
    if family=='subtle-switch':return (.16,0.,0.) if task==0 else (0.,.075,0.)
    if family=='common-mode':return (.16,0.,0.) if task==0 else (.16,.16,.16)
    return (0.,0.,0.)

class TemporalWorld(GroupWorld):
    def __init__(self,seed,family,task):
        # Vary shape and starting location by task. Clutter is a real simulator
        # object, fixed between resets. All other families share object geometry.
        super().__init__(seed+task*1000,'range-clutter' if family=='persistent-clutter' else ('asym-offset' if task==0 else 'balanced-offset'))
        self.family069=family;self.task069=task;self.phase069='carry'
    def look(self,i,phase):
        self.phase069=phase if not phase.startswith('source') else self.phase069
        r=super().look(i,phase);e=self.raw_events[-1]
        dx=plan(self.family069,self.task069,phase)[0]
        if dx:
            r=shifted(r,(dx,0.));e['reported']=r;e['injected']=[dx,0.]
        return r
    def range_scan(self,i,phase,air):
        r=super().range_scan(i,phase,air);e=self.raw_events[-1];dx=plan(self.family069,self.task069,phase)[1]
        if dx:
            r=shifted(r,(dx,0.));e['reported']=r;e['injected']=[dx,0.]
        return r
    def _anchor_shift(self,r,kind):
        dx=plan(self.family069,self.task069,self.phase069)[2]
        if not dx:return r
        if kind=='contact':
            r['cells']=[[x+dx,y,z] for x,y,z in r['cells']]
        else:r['cells']=[[[x+dx,y],v] for (x,y),v in r['cells']]
        r['packet']=shifted(r['packet'],(dx,0.));self.raw_events[-1]['reported']=r
        return r
    def contact(self):return self._anchor_shift(super().contact(),'contact')
    def pressure(self):return self._anchor_shift(super().pressure(),'pressure')
    def set_phase(self,ph):self.phase069=ph

class TemporalIO(IO):
    def __init__(self,w):
        super().__init__(w);self.set_phase=w.set_phase

class Memory:
    def __init__(self,mode):
        self.mode=mode;self.costs=None;self.previous=[];self.k={'temporal-0':0,'temporal-1':1}.get(mode)
    def prior(self):return advance(self.costs,self.k) if self.k is not None else [0,0]
    def commit(self,final):
        # Empty means contradiction, not a license to quietly reset budget.
        if self.k is not None:self.costs=list(final)
        current=[g for i,g in enumerate(GROUPS) if final[i] is not None]
        if len(current)==1:self.previous=current
        elif not current:self.previous=[]

def acquire(io,phase,mem,purpose,pad=0.):
    io.set_phase(phase)
    air=purpose in ('translate','arrive');ar=io.contact() if air else io.pressure();anchor=ar['packet']
    cam=[];ran=[];seq=[];history=[];prior=mem.prior();previous=list(mem.previous)
    goal=goal_box();corder=VIEWS if air else FINAL_VIEWS
    order=[z for i in range(6) for z in ([('range',i),('camera',corder[i])] if i<4 else [('camera',corder[i])])]
    # Soft memory prioritizes refuting the previously implausible group.
    # It NEVER removes a currently feasible group based on past evidence.
    if mem.mode=='priority-memory' and len(previous)==1:
        suspect=next(g for g in GROUPS if g!=previous[0])
        order=sorted(order,key=lambda z:z[0]!=suspect)
    def decide():
        b,cost=bound(anchor,cam,ran,prior)
        anchor_ok=anchor is not None and (anchor['zmin']>.12 if air else all(a-EPS>=g and c+EPS<=h for a,c,g,h in zip(anchor['low'],anchor['high'],goal[0],goal[1])))
        q=translation(b,goal,MOVE_PAD);ok=bool(anchor_ok and (q['certified'] if purpose=='translate' else contains(b,goal,pad)))
        return dict(bound=b,costs=cost,translation=q,anchor_ok=bool(anchor_ok),certified=ok)
    history.append(decide())
    for g,i in order:
        h=history[-1]
        if h['certified'] or h['bound']['status']=='inconsistent' or anchor is None:break
        if mem.mode!='memory-free' and g not in h['bound']['feasible_groups']:continue
        (cam if g=='camera' else ran).append(io.look(i,phase) if g=='camera' else io.range_scan(i,phase,air))
        seq.append([g,i]);history.append(decide())
    a=dict(phase=phase,purpose=purpose,pad=pad,air=air,mode=mem.mode,prior=prior,previous=previous,anchor_record=ar,cam=cam,range=ran,sequence=seq,history=history,**history[-1])
    io.mark('temporal-acquisition',record=a);mem.commit(a['costs'])
    return a

def controller(io,mem):
    def finish(reason,lifted=False,release=False,withdraw=False,verified=False,attempted=False):
        return dict(reason=reason,lifted=lifted,release_authorized=release,withdrawal_authorized=withdraw,verified=verified,release_attempted=attempted)
    g=select_source(io)
    if g is None:return finish('no lift')
    a=acquire(io,'carry',mem,'translate')
    if not a['certified']:retreat(io,g);return finish('carry unresolved',True)
    if not move_delta(io,a,a['translation']['command'],True):retreat(io,g);return finish('lost transport grasp',True)
    a=acquire(io,'arrival',mem,'arrive')
    if not a['certified']:retreat(io,g);return finish('arrival unresolved',True)
    io.set_phase('pre-unload')
    if not ground(io,g,True):retreat(io,g);return finish('no supported descent',True)
    a=acquire(io,'pre-unload',mem,'release',PAD_TOTAL)
    if not a['certified']:retreat(io,g);return finish('pre-unload gate refused',True)
    io.mark('unload-start',bound=a['bound'],pre_gate=True,certified=True,pad=PAD_TOTAL,predicted=predicted_footprint(a['bound'],[0.,0.],PAD_TOTAL))
    for force in SQUEEZE:
        io.fingers(0,force);t=io.tactile();pr=io.pressure();io.mark('unload-step',force=force,tactile=t,pressure=pr)
    io.mark('unload-end')
    a=acquire(io,'withdraw',mem,'release',PAD_WITHDRAW)
    if not a['certified']:retreat(io,g);return finish('withdrawal gate refused',True,True,attempted=True)
    xy=io.tip()[:2];pred=predicted_footprint(a['bound'],[0.,0.],PAD_WITHDRAW)
    io.mark('withdraw-start',certified=True,bound=a['bound'],pad=PAD_WITHDRAW,predicted=pred)
    io.fingers(.04,2.);io.move([*xy,LIFT]);io.move(PARK);io.mark('withdraw-end',certified=True,predicted=pred)
    v=acquire(io,'final',mem,'verify')
    return finish('verified' if v['certified'] else 'not verified',True,True,True,v['certified'],True)

def sequence(seed,family,mode):
    mem=Memory(mode);rows=[]
    for task in range(2):
        w=TemporalWorld(seed,family,task);start=time.perf_counter()
        try:
            r=dict(seed=seed,family=family,mode=mode,task=task,**controller(TemporalIO(w),mem),**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
            rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
        finally:w.close()
    return rows

def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):rows.extend(sequence(s,f,m))
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
