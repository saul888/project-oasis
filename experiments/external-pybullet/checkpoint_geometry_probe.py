"""064 paired RGB-D stress probe. No gripper closure or physical robot deployment."""
import argparse,copy,itertools,json,math
from pathlib import Path
import pybullet as p
from view_geometry import ViewWorld,HALF_SUPPORT,envelope,command_bound as old_bound,PARK
from checkpoint_geometry import *

FAMILIES=('nominal','rotated','small','large','rectangular','sphere','shared-bias','single-view-fault','combined','target-only','oversize')
HOLDOUT=tuple(range(64051,64063))
DRIFTS=((0,0),(.008,.008),(.060,.050),(.050,.008))
MODES=('063','broad','calibrated-known','calibrated-broad','local-budget','cumulative-budget','local-known-budget','cumulative-known-budget')

def replace(w,family,xy):
    c=w.cfg['color'];rgba=[.95,.025,.025,1] if c=='red' else [.95,.025,.9,1]
    if family in ('rotated','small','large','rectangular','oversize','combined'):
        dims={'rotated':(.025,.025,.025),'small':(.015,.015,.020),'large':(.039,.039,.025),'rectangular':(.037,.018,.025),'oversize':(.060,.060,.025),'combined':(.037,.018,.025)}[family]
        yaw=math.pi/4 if family in ('rotated','rectangular','combined') else 0
        col=p.createCollisionShape(p.GEOM_BOX,halfExtents=dims)
        vis=p.createVisualShape(p.GEOM_BOX,halfExtents=dims,rgbaColor=rgba);z=dims[2]
    elif family=='sphere':
        r=.030;col=p.createCollisionShape(p.GEOM_SPHERE,radius=r);vis=p.createVisualShape(p.GEOM_SPHERE,radius=r,rgbaColor=rgba);z=r;yaw=0
    else:return
    p.removeBody(w.obj)
    w.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[*xy,z+.001],baseOrientation=p.getQuaternionFromEuler([0,0,yaw]))
    p.changeDynamics(w.obj,-1,lateralFriction=.8,rollingFriction=.002);w._settle(80)

def relocate(w,xy):
    xyz,q=p.getBasePositionAndOrientation(w.obj)
    p.resetBasePositionAndOrientation(w.obj,[*xy,xyz[2]],q)
    p.resetBaseVelocity(w.obj,[0,0,0],[0,0,0]);w._settle(60)

def shift(v,name,delta):
    if name in v:
        for k in ('low','high','xyz'):
            for i,d in enumerate(delta):v[name][k][i]+=d

def old_decision(views,c):
    b=envelope(views,c)
    if b is None:return decision([])
    return decision([(tuple(b['lo']),tuple(b['hi']))])

def trial(seed,family):
    w=ViewWorld(seed,'static','extent-adaptive')
    try:
        c=w.cfg['color'];x,y=w.cfg['initial'][:2];s=1 if seed%2 else -1
        p.resetBasePositionAndOrientation(w.marker,[*REFERENCE,.001],[0,0,0,1])
        # Green disk is now a fixed public registration reference, not a goal to track.
        replace(w,family,(x,y));w.fingers(.04);w.move(PARK)
        tracker=Tracker(1);known=Tracker(1);rows=[];prior=None;prior_known=None
        targets=[(x,y),(x+.005*s,y+.004),(x+.057*s,y-.037),(x+.102*s,y-.037)]
        for t,xy in enumerate(targets):
            if t:relocate(w,xy)
            if t==1:w.move([x,y,.22])
            if t==2:w.move(PARK)
            raw=[w.capture(i) for i in range(4)]
            reports=copy.deepcopy(raw)
            common=(s*(.041 if t%2==0 else -.037),-.028) if family in ('shared-bias','combined') else (0,0)
            for v in reports:
                shift(v,c,common);shift(v,'goal',common)
                if family=='target-only':shift(v,c,(.085*s,-.025))
            if family in ('single-view-fault','combined') and t==2:
                shift(reports[2],c,(.090*s,.042))
            tracker.predict(DRIFTS[t]);pred=decision(tracker.boxes(),prior) if prior else None
            tracker.observe(reports,c,BROAD_SUPPORT)
            known.predict(DRIFTS[t]);pred_known=decision(known.boxes(),prior_known) if prior_known else None
            known.observe(reports,c,HALF_SUPPORT[c])
            d={'063':old_decision(reports,c)}
            for m,h,cal,cap in [('broad',BROAD_SUPPORT,False,0),('calibrated-known',HALF_SUPPORT[c],True,0),
                                ('calibrated-broad',BROAD_SUPPORT,True,0),('local-budget',BROAD_SUPPORT,True,1),('local-known-budget',HALF_SUPPORT[c],True,1)]:
                d[m]=decision([b for _,b in hypotheses(reports,c,h,cap,cal)])
            d['cumulative-budget']=decision(tracker.boxes())
            d['cumulative-known-budget']=decision(known.boxes())
            truth=list(p.getBasePositionAndOrientation(w.obj)[0]);q=p.getBasePositionAndOrientation(w.obj)[1]
            rows.append(dict(seed=seed,family=family,phase=t,truth=truth,orientation=q,color=c,raw=raw,reports=reports,
                             shared_shift=common,drift=DRIFTS[t],decisions=d,states=tracker.states,predicted_prior=pred,
                             stale_prior=prior,known_states=known.states,predicted_known_prior=pred_known,stale_known_prior=prior_known,reference=REFERENCE))
            prior=d['cumulative-budget']['command'] if d['cumulative-budget']['certified'] else None
            prior_known=d['cumulative-known-budget']['command'] if d['cumulative-known-budget']['certified'] else None
        return rows
    finally:w.close()

def run(seeds):
    rows=[]
    for seed,fam in itertools.product(seeds,FAMILIES):
        rows+=trial(seed,fam)
        print('PROBE',seed,fam,flush=True)
    return dict(seeds=list(seeds),families=FAMILIES,rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=HOLDOUT);a.add_argument('--output',required=True);args=a.parse_args()
    Path(args.output).write_text(json.dumps(run(args.seeds),separators=(',',':'))+'\n')
