"""062 development: late perturbations + bounded commitment observations, simulator ONLY.
All policies use the same RGB-D and actuator interface; evaluator owns event schedule/truth.
"""
import argparse
import copy
import itertools
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import pybullet as p
from pilot import WIDTH, HEIGHT, PROJ, TIP
from revision import WorldV2, controller as legacy_controller, PARK
from unified import IO, dist

MODES = ('legacy', 'single-refresh', 'full-three', 'adaptive-two-three')
FAMILIES = ('static', 'source-twice', 'goal-late', 'goal-late-noisy', 'combined-late')
SEEDS = tuple(range(62051, 62059))
# Fixed thresholds / caps (development cases use separate seeds).
AGREE = .012
REPOSITION = .020
SOURCE_CAP = 4
GOAL_CAP = 4
ATTEMPTS = 3


def scenario(seed, family):
    rng = random.Random(seed)
    initial = [.46 + rng.uniform(-.025,.025), -.15 + rng.uniform(-.02,.02), .026]
    goal = [.48 + rng.uniform(-.025,.025), .20 + rng.uniform(-.02,.02)]
    sign = 1 if seed % 2 else -1
    return dict(family=family, color='red' if seed % 2 else 'magenta', shape='cube' if seed % 2 else 'cylinder',
                task='place', initial=initial, goal=goal,
                source_positions=[[initial[0]+sign*.075,initial[1]-.055], [initial[0]-sign*.065,initial[1]+.058]],
                new_goal=[goal[0]+sign*.100,goal[1]-.055], noise_shift=[-sign*.13,-.075])


class LateWorld(WorldV2):
    def __init__(self, seed, family):
        cfg = scenario(seed,family)
        super().__init__({**cfg, 'family':'static'})
        self.cfg = cfg
        self.source_arrivals = self.transport_arrivals = 0
        self.phase = 'initial'
        self.post_goal_reads = 0
        self.trace = []
        self.perturbations = []
        self.commanded_releases = []
        # Two oblique external RGB-D views shared by all policies; no simulator pose in observations.
        self.views = [p.computeViewMatrix(pos,[.50,0,0],[1,0,0]) for pos in ([.50,-.62,1.15],[.50,.62,1.15])]
        self.invs = [np.linalg.inv(np.array(PROJ).reshape((4,4),order='F') @ np.array(view).reshape((4,4),order='F')) for view in self.views]

    def _approach_event(self):
        pass  # old experiment event schedule explicitly disabled only in this subclass

    def _carry_event(self):
        self.carry_event=True

    def move(self, xyz):
        super().move(xyz)
        # Changes are triggered by physical action boundaries, not requested observations.
        # PARK is outside source/carry region. No event label goes to the policy.
        x,y,z=xyz
        if not self.closed and z>=.19 and y<.025 and .30<x<.70:
            self.source_arrivals += 1
            self.phase='source-approach'
            if self.cfg['family'] in ('source-twice','combined-late') and self.source_arrivals<=2:
                xy=self.cfg['source_positions'][self.source_arrivals-1]
                old=p.getBasePositionAndOrientation(self.obj)[0]
                p.resetBasePositionAndOrientation(self.obj,[*xy,.026],[0,0,0,1])
                p.resetBaseVelocity(self.obj,[0,0,0],[0,0,0]);self._settle(50)
                self.perturbations.append(dict(name='source-shift',move=self.moves,step=self.steps,old=list(old),new=list(xy)))
                self.events.append('source-shift')
        elif self.closed and z>=.19 and y>.06 and .25<x<.75:
            self.transport_arrivals += 1
            self.phase='transport-arrival'
            if self.transport_arrivals==1 and self.cfg['family'] in ('goal-late','goal-late-noisy','combined-late'):
                old=self.goal[:];self.goal=self.cfg['new_goal'][:]
                p.resetBasePositionAndOrientation(self.marker,[*self.goal,.001],[0,0,0,1]);self._settle(50)
                self.perturbations.append(dict(name='goal-shift',move=self.moves,step=self.steps,old=old,new=self.goal[:]))
                self.events.append('goal-shift')
        self.trace.append(dict(type='move',xyz=list(xyz),step=self.steps,phase=self.phase,closed=self.closed))

    def fingers(self, opening, force=25.):
        was_closed=self.closed
        if was_closed and opening>=.01:
            self.commanded_releases.append(dict(step=self.steps,goal=self.goal[:],xyz=list(p.getBasePositionAndOrientation(self.obj)[0])))
        before=list(p.getBasePositionAndOrientation(self.obj)[0])
        tip=list(p.getLinkState(self.robot,TIP,computeForwardKinematics=True)[4])
        super().fingers(opening,force)
        self.trace.append(dict(type='fingers',opening=opening,force=force,step=self.steps,pre_object_xyz=before,pre_tip_xyz=tip))

    def tactile(self):
        z=super().tactile();self.trace.append(dict(type='tactile',held=z['held'],gap=z['gap'],step=self.steps));return z

    def sense(self):
        self.frames += 1
        out={}
        for view,inv in zip(self.views,self.invs):
            _,_,rgba,depth,_=p.getCameraImage(WIDTH,HEIGHT,view,PROJ,renderer=p.ER_TINY_RENDERER)
            rgb=np.asarray(rgba).reshape(HEIGHT,WIDTH,4)[:,:,:3].astype(float)
            d=np.asarray(depth).reshape(HEIGHT,WIDTH);r,g,b=rgb.transpose(2,0,1)
            masks={'red':(r>75)&(r>1.65*g)&(r>1.65*b), 'magenta':(r>65)&(b>65)&(r>1.65*g)&(b>1.65*g)&(b>.55*r),
                   'goal':(g>70)&(g>1.65*r)&(g>1.65*b),'obstacle':(b>75)&(b>1.65*r)&(b>1.65*g)}
            for name,mask in masks.items():
                rows,cols=np.where(mask)
                if len(rows)<5 or len(rows)<=out.get(name,{}).get('pixels',0):continue
                pts=np.stack((2*(cols+.5)/WIDTH-1,1-2*(rows+.5)/HEIGHT,2*d[rows,cols]-1,np.ones(len(rows))))
                xyz=inv@pts;xyz=xyz[:3]/xyz[3]
                out[name]=dict(xyz=np.median(xyz,axis=1).tolist(),top=float(np.percentile(xyz[2],85)),width=float(np.percentile(xyz[0],90)-np.percentile(xyz[0],10)),pixels=len(rows))
        raw=copy.deepcopy(out)
        slot=None;injected=False
        if 'goal-shift' in self.events:
            slot=self.post_goal_reads;self.post_goal_reads+=1
            # Same physical phase and ordinal report for every policy. Fault is a
            # synthetic localization outlier on a real rendered goal report, not a pixel attack.
            if slot==0 and self.cfg['family'] in ('goal-late-noisy','combined-late') and 'goal' in out:
                for i,delta in enumerate(self.cfg['noise_shift']):out['goal']['xyz'][i]+=delta
                injected=True
        self.trace.append(dict(type='sense',frame=self.frames,step=self.steps,phase=self.phase,slot=slot,injected=injected,raw=raw,reported=copy.deepcopy(out),truth={self.cfg['color']:list(p.getBasePositionAndOrientation(self.obj)[0]),'goal':self.goal[:]}))
        return out


def compatible_pair(a,b):
    return a is not None and b is not None and dist(a['xyz'],b['xyz'])<=AGREE


def estimate(io, name, mode, records, phase):
    """Two concordant reports or a third resolving disagreement; no truth input.
    Fixed-three comparator always acquires 3 and uses the componentwise median when all are present.
    It also requires at least one concordant pair; with a missing report it uses the matched pair.
    """
    xs=[io.sense().get(name)]
    if mode!='single-refresh':
        xs.append(io.sense().get(name))
        if mode=='full-three' or not compatible_pair(*xs):xs.append(io.sense().get(name))
    chosen=None;pair=None
    if mode=='single-refresh':
        chosen=xs[0]
    else:
        for i,j in itertools.combinations(range(len(xs)),2):
            if compatible_pair(xs[i],xs[j]):
                a,b=xs[i],xs[j];chosen=dict(xyz=[(x+y)/2 for x,y in zip(a['xyz'],b['xyz'])],top=(a['top']+b['top'])/2,width=(a['width']+b['width'])/2,pixels=min(a['pixels'],b['pixels']));pair=[i,j];break
        if chosen is not None and len(xs)==3 and all(x is not None for x in xs):
            # Use all three reports after escalation, identical to fixed-three.
            chosen=dict(xyz=[float(np.median([x['xyz'][i] for x in xs])) for i in range(3)],top=float(np.median([x['top'] for x in xs])),width=float(np.median([x['width'] for x in xs])),pixels=min(x['pixels'] for x in xs))
    records.append(dict(phase=phase,name=name,reads=len(xs),agreement=pair,accepted=chosen is not None,xy=None if chosen is None else chosen['xyz'][:2]))
    return chosen


def commitment_controller(io, task, mode):
    """Bounded source and destination revalidation. Same movement/retry logic for all three new modes."""
    color=task['color'];records=[];stats=dict(replans=0,retries=0,source_replans=0,goal_replans=0,checks=0,failed_checks=0)
    last_reason='retry budget exhausted';first=False
    def finish(ok,reason):
        stats['checks']=len(records);stats['failed_checks']=sum(not x['accepted'] for x in records)
        return dict(observed_success=ok,reason=reason,first_attempt=first,**stats,checks_trace=records)
    def observe(name,phase):return estimate(io,name,mode,records,phase)
    for attempt in range(ATTEMPTS):
        if attempt:stats['retries']+=1
        io.fingers(.04);io.move(PARK)
        s=observe(color,'source-initial')
        if s is None:last_reason='source unobserved';continue
        ready=False
        for _ in range(SOURCE_CAP):
            xy=s['xyz'][:2];io.move([*xy,.22]);v=observe(color,'source-commit')
            if v is None:
                # External camera can be occluded: retreat and retry the bounded approach.
                io.move(PARK);v=observe(color,'source-retreat')
                if v is None:break
                s=v;continue
            if dist(xy,v['xyz'])>REPOSITION:
                stats['source_replans']+=1;stats['replans']+=1;s=v;continue
            ready=True;break
        if not ready:last_reason='source commitment unresolved';continue
        z=max(.025,min(.05,s['top']-.015));source=xy
        io.move([*source,z]);io.fingers(0,min(45.,30.+10*attempt))
        if not io.tactile()['held']:last_reason='no bilateral contact';continue
        high=.25;io.move([*source,high])
        if not io.tactile()['held']:last_reason='lost contact on lift';continue
        g=observe('goal','goal-initial');verified=False
        if g is not None:
            for _ in range(GOAL_CAP):
                xy=g['xyz'][:2];io.move([*xy,high])
                if not io.tactile()['held']:last_reason='lost contact on transport';break
                v=observe('goal','goal-commit')
                if v is None:last_reason='goal commitment unresolved';break
                if dist(xy,v['xyz'])>REPOSITION:
                    stats['goal_replans']+=1;stats['replans']+=1;g=v;continue
                verified=True;break
        else:last_reason='goal unobserved'
        if not verified:
            # Bounded simulator recovery: return held object to pickup position before release.
            if io.tactile()['held']:
                io.move([*source,high]);io.move([*source,z])
            io.fingers(.04);io.move(PARK);continue
        io.move([*xy,z]);io.fingers(.04);io.move([*xy,high]);io.move(PARK)
        # Evaluate observed postcondition using same single RGB-D scene for all modes.
        final=io.sense();o=final.get(color);dest=final.get('goal')
        ok=bool(o and dest and dist(o['xyz'],dest['xyz'])<.065 and o['top']<.095)
        if ok:first=attempt==0;return finish(True,'placement observed')
        last_reason='placement not verified'
    return finish(False,last_reason)


def run(seeds, families, modes):
    rows=[]
    for seed in seeds:
        for family in families:
            for mode in modes:
                w=LateWorld(seed,family)
                try:
                    task=dict(color=w.cfg['color'],task='place');start=time.perf_counter()
                    if mode=='legacy':
                        result=legacy_controller(IO(w),task,'residual',{},0)
                    else:result=commitment_controller(IO(w),task,mode)
                    row=dict(seed=seed,family=family,mode=mode,**result,**w.evaluate(),elapsed_ms=(time.perf_counter()-start)*1000,
                             rendered_images=2*w.frames,config=w.cfg,perturbations=w.perturbations,releases=w.commanded_releases,trace=w.trace)
                    assert row['frames']==sum(x['type']=='sense' for x in w.trace)
                    assert row['moves']==sum(x['type']=='move' for x in w.trace)
                    rows.append(row)
                    print('LATE_TRIAL '+json.dumps({k:v for k,v in row.items() if k not in ('trace','checks_trace','config','releases')}),flush=True)
                finally:w.close()
    assert len(rows)==len(seeds)*len(families)*len(modes)
    keys=('success','observed_success','first_attempt','frames','rendered_images','moves','retries','replans','source_replans','goal_replans','checks','failed_checks','drops','elapsed_ms')
    summary={m:dict(trials=len(rs),**{k:sum(r.get(k,0) for r in rs) for k in keys},
                    false_success=sum(r['observed_success'] and not r['success'] for r in rs),
                    source_events=sum(sum(e['name']=='source-shift' for e in r['perturbations']) for r in rs),
                    goal_events=sum(sum(e['name']=='goal-shift' for e in r['perturbations']) for r in rs),
                    injected_reports=sum(sum(t.get('injected',False) for t in r['trace']) for r in rs))
             for m in modes if (rs:=[r for r in rows if r['mode']==m])}
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),summary=summary,rows=rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--seeds',type=int,nargs='+',default=list(SEEDS));ap.add_argument('--families',nargs='+',choices=FAMILIES,default=list(FAMILIES));ap.add_argument('--modes',nargs='+',choices=MODES,default=list(MODES));a=ap.parse_args()
    data=run(a.seeds,a.families,a.modes);Path(a.output).write_text(json.dumps(data,separators=(',',':'))+'\n');print('LATE_RESULTS '+json.dumps(data['summary']),flush=True)
