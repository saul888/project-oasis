"""063: source localization from multiple RGB-D views with explicit support intervals.
Simulation only; measurements use pixels/depth and declared object class, not ground truth.
"""
import argparse
import copy
import itertools
import json
import math
import time
from pathlib import Path

import numpy as np
import pybullet as p
from pilot import WIDTH,HEIGHT,PROJ
from late_commitment import LateWorld, commitment_controller, legacy_controller, estimate, IO, PARK, FAMILIES, SOURCE_CAP, GOAL_CAP, ATTEMPTS, REPOSITION

# Public model for upright source objects in this engineered scene (not inferred poses).
HALF_SUPPORT={'red':.025,'magenta':.024}
PIXEL_MARGIN=.006
MOVE_THRESHOLD=.020
QUALITY_RADIUS=.015
COMMAND_TOLERANCE=.020
MODES=('legacy','adaptive-062','extent-two','extent-adaptive')
HOLDOUT=tuple(range(63051,63057))


def render(view,inv):
    _,_,rgba,depth,_=p.getCameraImage(WIDTH,HEIGHT,view,PROJ,renderer=p.ER_TINY_RENDERER)
    rgb=np.asarray(rgba).reshape(HEIGHT,WIDTH,4)[:,:,:3].astype(float)
    d=np.asarray(depth).reshape(HEIGHT,WIDTH);r,g,b=rgb.transpose(2,0,1)
    masks={'red':(r>75)&(r>1.65*g)&(r>1.65*b),'magenta':(r>65)&(b>65)&(r>1.65*g)&(b>1.65*g)&(b>.55*r),
           'goal':(g>70)&(g>1.65*r)&(g>1.65*b),'obstacle':(b>75)&(b>1.65*r)&(b>1.65*g)}
    out={}
    for name,mask in masks.items():
        rows,cols=np.where(mask)
        if len(rows)<5:continue
        pts=np.stack((2*(cols+.5)/WIDTH-1,1-2*(rows+.5)/HEIGHT,2*d[rows,cols]-1,np.ones(len(rows))))
        xyz=inv@pts;xyz=xyz[:3]/xyz[3]
        out[name]=dict(xyz=np.median(xyz,axis=1).tolist(),top=float(np.percentile(xyz[2],85)),width=float(np.percentile(xyz[0],90)-np.percentile(xyz[0],10)),pixels=len(rows),
                       low=np.min(xyz[:2],axis=1).tolist(),high=np.max(xyz[:2],axis=1).tolist())
    return out


def winner(views,name):
    options=[x[name] for x in views if name in x]
    if not options:return None
    return max(options,key=lambda x:x['pixels'])


def envelope(views,name):
    """Necessary bounds if all segmented points belong to an upright aligned object,
    with horizontal half-support + backprojection margin as declared. No probability claim.
    """
    if name not in HALF_SUPPORT:raise ValueError('unknown source model')
    samples=[v[name] for v in views if name in v]
    if not samples:return None
    low=[min(s['low'][i] for s in samples) for i in range(2)];high=[max(s['high'][i] for s in samples) for i in range(2)]
    h=HALF_SUPPORT[name]+PIXEL_MARGIN
    lo=[x-h for x in high];hi=[x+h for x in low]
    if any(a>b for a,b in zip(lo,hi)):return None
    xy=[(a+b)/2 for a,b in zip(lo,hi)];radius=math.hypot(*[(b-a)/2 for a,b in zip(lo,hi)])
    base=winner(views,name)
    return dict(xyz=[*xy,base['xyz'][2]],top=max(s['top'] for s in samples),width=high[0]-low[0],pixels=sum(s['pixels'] for s in samples),lo=lo,hi=hi,radius=radius,span=[b-a for a,b in zip(low,high)],views=len(views))


def distance_bounds(a,b):
    if a is None or b is None:return None
    mind=[];maxd=[]
    for i in range(2):
        mind.append(max(0,a['lo'][i]-b['hi'][i],b['lo'][i]-a['hi'][i]));maxd.append(max(abs(a['lo'][i]-b['hi'][i]),abs(b['lo'][i]-a['hi'][i])))
    return math.hypot(*mind),math.hypot(*maxd)


def classify(a,b):
    q=distance_bounds(a,b)
    if q is None:return 'ambiguous'
    if q[0]>MOVE_THRESHOLD:return 'moved'
    if q[1]<=MOVE_THRESHOLD:return 'not-large'
    return 'ambiguous'


def command_bound(box,xy):
    if box is None:return None
    return math.hypot(*[max(abs(x-box['lo'][i]),abs(x-box['hi'][i])) for i,x in enumerate(xy)])


def adaptive_prefix(views,name,previous=None):
    """Online simulated selector: a past envelope is fixed; only current views may be added."""
    for n in (2,3,4):
        e=envelope(views[:n],name)
        if e is not None and e['radius']<=QUALITY_RADIUS and (previous is None or classify(previous,e)!='ambiguous'):return e,n
    return envelope(views[:4],name),4


class ViewWorld(LateWorld):
    def __init__(self,seed,family,mode):
        super().__init__(seed,family);self.mode=mode;self.images=0
        for pos in ([1.12,0,1.15],[-.12,0,1.15]):
            view=p.computeViewMatrix(pos,[.50,0,0],[0,1,0]);self.views.append(view)
            self.invs.append(np.linalg.inv(np.array(PROJ).reshape((4,4),order='F')@np.array(view).reshape((4,4),order='F')))

    def capture(self,i):
        self.images+=1;return render(self.views[i],self.invs[i])

    def source_query(self, previous=None, command=None):
        return self.sense(True,previous,command).get(self.cfg['color'])

    def sense(self, source_query=False, previous=None, command=None):
        self.frames+=1;views=[self.capture(0),self.capture(1)]
        out={k:copy.deepcopy(v) for k in ('red','magenta','goal','obstacle') if (v:=winner(views,k)) is not None}
        color=self.cfg['color'];geometry=None;extra=0
        # Only explicit source queries use this model. Other observations keep the
        # 062 two-view winner estimator, including goal corruption and final verification.
        if source_query:
            geometry=envelope(views,color)
            if self.mode=='extent-adaptive':
                while len(views)<4:
                    q=command_bound(geometry,command) if command is not None else None
                    needed=geometry is None or geometry['radius']>QUALITY_RADIUS or (command is not None and q>COMMAND_TOLERANCE and classify(previous,geometry)=='ambiguous')
                    if not needed:break
                    views.append(self.capture(len(views)));extra+=1;geometry=envelope(views,color)
            if geometry is not None and geometry['radius']<=QUALITY_RADIUS:out[color]=copy.deepcopy(geometry)
            else:out.pop(color,None)
        raw=copy.deepcopy(out);slot=None;injected=False
        if 'goal-shift' in self.events:
            slot=self.post_goal_reads;self.post_goal_reads+=1
            if slot==0 and self.cfg['family'] in ('goal-late-noisy','combined-late') and 'goal' in out:
                for i,delta in enumerate(self.cfg['noise_shift']):out['goal']['xyz'][i]+=delta
                injected=True
        self.trace.append(dict(type='sense',frame=self.frames,step=self.steps,phase=self.phase,slot=slot,injected=injected,raw=raw,reported=copy.deepcopy(out),truth={color:list(p.getBasePositionAndOrientation(self.obj)[0]),'goal':self.goal[:]},views=views,geometry=geometry,rendered_images=len(views),extra_views=extra,closed=self.closed,source_query=source_query,previous_box=previous,command=command))
        return out


def set_source(world,xy):
    # Evaluator-only script; pose is not passed to localization algorithms.
    p.resetBasePositionAndOrientation(world.obj,[*xy,.026],[0,0,0,1]);p.resetBaseVelocity(world.obj,[0,0,0],[0,0,0]);world._settle(70)


def probe(seeds):
    """Fixed scripted arm movements: everyone gets exactly the same underlying pose sequence.
    All four images are actually rendered; adaptive-prefix cost is counterfactual selection count.
    """
    rows=[]
    for seed in seeds:
        w=ViewWorld(seed,'static','extent-adaptive')
        try:
            c=w.cfg['color'];x,y=w.cfg['initial'][:2];s=1 if seed%2 else -1
            actions=[('park',PARK,None),('approach',[x,y,.22],None),('relocate',None,[x+.065*s,y-.045]),('reapproach',[x+.065*s,y-.045,.22],None),('small-shift',None,[x+.072*s,y-.045]),('park-again',PARK,None),('relocate-back',None,[x,y]),('approach-again',[x,y,.22],None),('stress-covered',PARK,None),('stress-covered-shift',None,[x+.055*s,y]),('stress-uncovered',None,None)]
            w.fingers(.04);previous=None;panels=[]
            for label,move,shift in actions:
                if move is not None:w.move(move)
                if label=='stress-covered':
                    # Evaluator-only visual occluders (no collision geometry): two panels
                    # obstruct the initial y views but leave perpendicular x views available.
                    visual=p.createVisualShape(p.GEOM_BOX,halfExtents=[.14,.018,.10],rgbaColor=[.28,.28,.28,1])
                    panels=[p.createMultiBody(baseMass=0,baseVisualShapeIndex=visual,basePosition=[x,y+dy,.18]) for dy in (-.095,.095)]
                if label=='stress-uncovered':
                    for panel in panels:p.removeBody(panel)
                if shift is not None:set_source(w,shift)
                views=[w.capture(i) for i in range(4)];truth=list(p.getBasePositionAndOrientation(w.obj)[0]);one=winner(views[:2],c);two=envelope(views[:2],c);four=envelope(views,c);active,n=adaptive_prefix(views,c,previous)
                rows.append(dict(seed=seed,phase=label,color=c,truth=truth,views=views,legacy=None if one is None else one['xyz'][:2],two=two,four=four,adaptive=active,adaptive_images=n,adaptive_change=classify(previous,active) if previous is not None else None))
                previous=active
        finally:w.close()
    return dict(seeds=list(seeds),rows=rows)


class ViewIO(IO):
    def __init__(self,w):
        super().__init__(w);self.source_query=w.source_query


def geometry_controller(io,task):
    """Source action sufficiency uses current support box. No previous truth is assumed.
    Goal/recovery/motion and caps match 062, except source acquisition rule.
    """
    color=task['color'];records=[];stats=dict(replans=0,retries=0,source_replans=0,goal_replans=0,checks=0,failed_checks=0,certified_source_commands=0)
    last_reason='retry budget exhausted';first=False
    def finish(ok,reason):
        stats['checks']=len(records);stats['failed_checks']=sum(not x['accepted'] for x in records)
        return dict(observed_success=ok,reason=reason,first_attempt=first,**stats,checks_trace=records)
    def observe_source(phase,previous=None,command=None):
        z=io.source_query(previous,command);q=command_bound(z,command) if command is not None else None
        records.append(dict(phase=phase,name=color,reads=1,accepted=z is not None,xy=None if z is None else z['xyz'][:2],box=z,change=classify(previous,z) if previous is not None else None,command=command,command_bound=q,action_certified=q is not None and q<=COMMAND_TOLERANCE))
        return z,q
    def observe_goal(phase):return estimate(io,'goal','adaptive-two-three',records,phase)
    for attempt in range(ATTEMPTS):
        if attempt:stats['retries']+=1
        io.fingers(.04);io.move(PARK)
        s,_=observe_source('source-initial')
        if s is None:last_reason='source unobserved';continue
        ready=False
        for _ in range(SOURCE_CAP):
            xy=s['xyz'][:2];io.move([*xy,.22]);v,q=observe_source('source-commit',s,xy)
            if v is None:
                io.move(PARK);v,_=observe_source('source-retreat')
                if v is None:break
                s=v;continue
            if q>COMMAND_TOLERANCE:
                stats['source_replans']+=1;stats['replans']+=1;s=v;continue
            stats['certified_source_commands']+=1;ready=True;break
        if not ready:last_reason='source commitment unresolved';continue
        z=max(.025,min(.05,s['top']-.015));source=xy
        io.move([*source,z]);io.fingers(0,min(45.,30.+10*attempt))
        if not io.tactile()['held']:last_reason='no bilateral contact';continue
        high=.25;io.move([*source,high])
        if not io.tactile()['held']:last_reason='lost contact on lift';continue
        g=observe_goal('goal-initial');verified=False
        if g is not None:
            for _ in range(GOAL_CAP):
                xy=g['xyz'][:2];io.move([*xy,high])
                if not io.tactile()['held']:last_reason='lost contact on transport';break
                v=observe_goal('goal-commit')
                if v is None:last_reason='goal commitment unresolved';break
                if math.dist(xy,v['xyz'][:2])>REPOSITION:
                    stats['goal_replans']+=1;stats['replans']+=1;g=v;continue
                verified=True;break
        else:last_reason='goal unobserved'
        if not verified:
            if io.tactile()['held']:
                io.move([*source,high]);io.move([*source,z])
            io.fingers(.04);io.move(PARK);continue
        io.move([*xy,z]);io.fingers(.04);io.move([*xy,high]);io.move(PARK)
        final=io.sense();o=final.get(color);dest=final.get('goal')
        ok=bool(o and dest and math.dist(o['xyz'][:2],dest['xyz'][:2])<.065 and o['top']<.095)
        if ok:first=attempt==0;return finish(True,'placement observed')
        last_reason='placement not verified'
    return finish(False,last_reason)


def run(seeds,families,modes):
    rows=[]
    for seed,family,mode in itertools.product(seeds,families,modes):
        w=LateWorld(seed,family) if mode in ('legacy','adaptive-062') else ViewWorld(seed,family,mode)
        try:
            task=dict(color=w.cfg['color'],task='place');start=time.perf_counter()
            result=legacy_controller(IO(w),task,'residual',{},0) if mode=='legacy' else commitment_controller(IO(w),task,'adaptive-two-three') if mode=='adaptive-062' else geometry_controller(ViewIO(w),task)
            images=w.images if isinstance(w,ViewWorld) else 2*w.frames
            row=dict(seed=seed,family=family,mode=mode,**result,**w.evaluate(),elapsed_ms=(time.perf_counter()-start)*1000,rendered_images=images,config=w.cfg,perturbations=w.perturbations,releases=w.commanded_releases,trace=w.trace)
            rows.append(row);print('VIEW_TRIAL '+json.dumps({k:v for k,v in row.items() if k not in ('trace','checks_trace','config','releases')}),flush=True)
        finally:w.close()
    assert len(rows)==len(seeds)*len(families)*len(modes)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--probe',action='store_true');ap.add_argument('--seeds',type=int,nargs='+',default=list(HOLDOUT));ap.add_argument('--families',nargs='+',choices=FAMILIES,default=list(FAMILIES));ap.add_argument('--modes',nargs='+',choices=MODES,default=list(MODES));a=ap.parse_args()
    data=probe(a.seeds) if a.probe else run(a.seeds,a.families,a.modes);Path(a.output).write_text(json.dumps(data,separators=(',',':'))+'\n');print('VIEW_RESULT_ROWS',len(data['rows']),flush=True)
