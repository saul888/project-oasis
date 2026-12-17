"""065: paired real RGB-D simulation probe, fixed camera snapshots, no contact grasp."""
import argparse,base64,hashlib,itertools,json,math
from pathlib import Path
import numpy as np
import pybullet as p
from view_geometry import ViewWorld,HALF_SUPPORT,PARK
from checkpoint_geometry_probe import replace
from symmetry_geometry import *

FAMILIES=('nominal','rotated','small','large','rectangular','sphere','occluded-y','occluded-x','combined-occlusion','single-view-fault','target-only','coherent-shift','coherent-no-anchor','asymmetric','oversize')
SEEDS=tuple(range(65051,65061))
POSITIONS=((.5,-.62,1.15),(.5,.62,1.15),(1.12,0,1.15),(-.12,0,1.15),(.50,0,.88),(.95,-.45,.75))
LOOK=(.50,0,0)
MODES=('broad-all','nominal-all','symmetry-all-zero','symmetry-all-one','unguarded-task-prefix','guarded-all-one','guarded-fixed-prefix','guarded-task-prefix','anchor-gated-task-prefix')
NPHASES=2

def cameras():
    proj=p.computeProjectionMatrixFOV(48,1,NEAR,FAR)
    pm=np.array(proj).reshape(4,4,order='F');views=[];matrices=[]
    for i,pos in enumerate(POSITIONS):
        up=[0,1,0] if i in (2,3,4) else [1,0,0]
        v=p.computeViewMatrix(pos,LOOK,up);views.append(v);matrices.append(pm@np.array(v).reshape(4,4,order='F'))
    return proj,views,matrices

def render(proj,v,mat,color,delta,frame_delta):
    _,_,rgba,depth,seg=p.getCameraImage(NPIX,NPIX,v,proj,renderer=p.ER_TINY_RENDERER,
                                      flags=p.ER_SEGMENTATION_MASK_OBJECT_AND_LINKINDEX)
    rgb=np.asarray(rgba).reshape(NPIX,NPIX,4)[:,:,:3].astype(float)
    d=np.asarray(depth).reshape(NPIX,NPIX).astype(float)
    rr,gg,bb=rgb.transpose(2,0,1)
    mask=((rr>75)&(rr>1.65*gg)&(rr>1.65*bb)) if color=='red' else ((rr>65)&(bb>65)&(rr>1.65*gg)&(bb>1.65*gg)&(bb>.55*rr))
    row,col=np.where(mask)
    if len(row)<5:row,col=np.array([],dtype=int),np.array([],dtype=int)
    rays=np.stack((2*(col+.5)/NPIX-1,1-2*(row+.5)/NPIX,2*d[row,col]-1,np.ones(len(row))))
    xyz=np.linalg.inv(mat)@rays;pts=(xyz[:3]/xyz[3]).T
    dep=FAR*NEAR/(FAR-(FAR-NEAR)*d)
    # target-only post-backprojection fault; depth packet itself remains unchanged.
    reported=pts+np.array([*delta,0.])
    # Green disk is a publicly known registration anchor (not an object-pose oracle).
    gr,gc=np.where((gg>70)&(gg>1.65*rr)&(gg>1.65*bb))
    gp=np.stack((2*(gc+.5)/NPIX-1,1-2*(gr+.5)/NPIX,2*d[gr,gc]-1,np.ones(len(gr))))
    gp=np.linalg.inv(mat)@gp;gp=(gp[:3]/gp[3]).T+np.array([*frame_delta,0.])
    anchor_ok=not len(gp) or bool(np.all(np.abs(gp[:,:2]-np.array([.48,.20]))<=.065+POINT+1e-10))
    return dict(points=reported,witnesses=witness_subset(reported),mind=min_depth_window(dep),
                depth_sha=hashlib.sha256(np.asarray(d,dtype='<f4').tobytes()).hexdigest(),raw_points=pts,
                ids=(np.asarray(seg).reshape(NPIX,NPIX)[row,col]&((1<<24)-1)).tolist(),anchor_ok=anchor_ok,anchor_pixels=len(gp))

def asym_shape(w,xy):
    # Deliberately non-central-symmetric object: two attached rectangular lobes.
    # Evaluator target reference is base center, not its bounding-box midpoint.
    p.removeBody(w.obj);c=w.cfg['color'];rgba=[.95,.025,.025,1] if c=='red' else [.95,.025,.9,1]
    cp=[[.012,-.008,0],[.032,.016,0]]
    col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*2,halfExtents=[[.013,.014,.025],[.012,.010,.025]],collisionFramePositions=cp)
    vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*2,halfExtents=[[.013,.014,.025],[.012,.010,.025]],visualFramePositions=cp,rgbaColors=[rgba,rgba])
    w.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[*xy,.026]);w._settle(80)

def add_panels(x,y,family):
    panels=[]
    if family in ('occluded-y','combined-occlusion'):
        v=p.createVisualShape(p.GEOM_BOX,halfExtents=[.13,.018,.105],rgbaColor=[.3,.3,.3,1])
        panels += [p.createMultiBody(baseMass=0,baseVisualShapeIndex=v,basePosition=[x,y+dy,.16]) for dy in (-.085,.085)]
    if family in ('occluded-x','combined-occlusion'):
        v=p.createVisualShape(p.GEOM_BOX,halfExtents=[.018,.13,.105],rgbaColor=[.3,.3,.3,1])
        panels += [p.createMultiBody(baseMass=0,baseVisualShapeIndex=v,basePosition=[x+dx,y,.16]) for dx in (-.085,.085)]
    return panels

def bitmask(a):
    return base64.b64encode(np.packbits(a,bitorder='little').tobytes()).decode()
def truth_covered(a,xy):
    return bool(np.any(np.all(np.abs(CENTERS[a]-xy)<=HALF+1e-9,axis=1)))
def score(e,selected,cap,symmetry,truth,guarded=False):
    a=e.feasible(selected,cap,symmetry,guarded);d=envelope(a);d.update(selected=list(selected),truth_cell=truth_covered(a,truth),mask=bitmask(a))
    return d,a

def mode_run(mode,provider,mats,truth,color,cache=None):
    e=Evidence(provider,mats,POSITIONS,cache);chosen=[]
    if mode=='nominal-all':
        chosen=list(range(len(POSITIONS)))
        # Same grid and one bad-pair allowance, but nominal shape support.
        u=[]
        for i in chosen:
            pts=provider(i)['points'];h=HALF_SUPPORT[color]+POINT+HALF
            u.append(ALL.copy() if not len(pts) else np.all((CENTERS>=pts[:,:2].max(0)-h)&(CENTERS<=pts[:,:2].min(0)+h),axis=1))
        a=np.zeros(len(CENTERS),bool)
        for drop in chosen:
            z=ALL.copy()
            for i in chosen:
                if i!=drop:z&=u[i]
            a|=z
        d=envelope(a);d.update(selected=chosen,truth_cell=truth_covered(a,truth),mask=bitmask(a));return d,None
    if mode in ('broad-all','symmetry-all-zero','symmetry-all-one','guarded-all-one'):
        for i in range(len(POSITIONS)):e.acquire(i);chosen.append(i)
        d,a=score(e,chosen,0 if mode=='symmetry-all-zero' else 1,mode!='broad-all',truth,mode=='guarded-all-one')
        return d,e
    # Both policies start at camera 0. For cap one, a single view cannot suffice.
    a=ALL.copy();history=[]
    while len(chosen)<len(POSITIONS):
        i=0 if not chosen else (min(i for i in range(len(POSITIONS)) if i not in chosen) if mode=='guarded-fixed-prefix' else choose_view(e,chosen,a))
        e.acquire(i);chosen.append(i);d,a=score(e,chosen,1,True,truth,mode!='unguarded-task-prefix')
        if mode=='anchor-gated-task-prefix':
            d['geometry_certified']=d['certified'];d['anchor_count']=sum(e.data[j]['anchor_pixels']>=5 and e.data[j]['anchor_ok'] for j in chosen)
            d['certified']=d['certified'] and d['anchor_count']>=2
        history.append(dict(view=i,n=d['n'],bound=d['bound'],certified=d['certified'],**({k:d[k] for k in ('geometry_certified','anchor_count')} if mode=='anchor-gated-task-prefix' else {})))
        if len(chosen)>=MIN_VIEWS and (d['certified'] or d['n']==0):break
    d['prefix']=history;return d,e

def trial(seed,family):
    w=ViewWorld(seed,'static','extent-adaptive')
    try:
        color=w.cfg['color'];x,y=w.cfg['initial'][:2];sgn=1 if seed%2 else -1
        shape={'occluded-y':'rectangular','occluded-x':'small','combined-occlusion':'sphere','single-view-fault':'rotated','target-only':'nominal','coherent-shift':'nominal','coherent-no-anchor':'nominal'}.get(family,family)
        if family=='asymmetric':asym_shape(w,(x,y))
        else:replace(w,shape,(x,y))
        p.resetBasePositionAndOrientation(w.marker,[.48,.20,.001],[0,0,0,1]);
        if family=='coherent-no-anchor':p.removeBody(w.marker)
        w.fingers(.04);w.move(PARK);panels=add_panels(x,y,family)
        proj,views,raw_mats=cameras();rows=[]
        frame_delta=(.075*sgn,-.026) if family in ('coherent-shift','coherent-no-anchor') else (0.,0.)
        tf=np.eye(4);tf[:2,3]=-np.array(frame_delta);mats=[m@tf for m in raw_mats]
        for phase in range(NPHASES):
            if phase:w.move([x,y,.22])
            truth,q=p.getBasePositionAndOrientation(w.obj);truth=np.array(truth)
            # Same underlying stationary snapshot for all paired policies.
            raw=[]
            for i,v in enumerate(views):
                delta=(0,0)
                if family in ('target-only','coherent-shift','coherent-no-anchor'):delta=(.075*sgn,-.026)
                if family=='single-view-fault' and i==1:delta=(.095*sgn,.040)
                raw.append(render(proj,v,raw_mats[i],color,delta,frame_delta))
            # Provider exposes only one requested observation per index; pre-rendering
            # is an evaluator convenience. Cache pair constraints only after acquisition.
            provider=lambda i:raw[i]
            decisions={};full=None
            # Reuse full mask computation only for *fixed* full-view comparators.
            e=Evidence(provider,mats,POSITIONS)
            for i in range(len(POSITIONS)):e.acquire(i)
            for m in ('broad-all','symmetry-all-zero','symmetry-all-one','guarded-all-one'):
                decisions[m],_=score(e,list(range(len(POSITIONS))),0 if m=='symmetry-all-zero' else 1,m!='broad-all',truth[:2],m=='guarded-all-one')
            decisions['nominal-all'],_=mode_run('nominal-all',provider,mats,truth[:2],color)
            for m in ('unguarded-task-prefix','guarded-fixed-prefix','guarded-task-prefix','anchor-gated-task-prefix'):
                decisions[m],_=mode_run(m,provider,mats,truth[:2],color,e)
            # Independent evaluation diagnostics. Ground truth is not involved in estimator.
            z=[]
            for v in raw:
                pts=v['raw_points'];z.append(dict(pixels=len(pts),witnesses=v['witnesses'].tolist(),
                    raw_low=pts.min(0).tolist() if len(pts) else None,raw_high=pts.max(0).tolist() if len(pts) else None,
                    bad_color_pixels=sum(i!=w.obj for i in v['ids']),depth_sha=v['depth_sha'],anchor_ok=v['anchor_ok'],anchor_pixels=v['anchor_pixels']))
            rows.append(dict(seed=seed,family=family,phase=phase,color=color,truth=truth.tolist(),orientation=list(q),
                             reports=z,decisions=decisions,
                             unary=[bitmask(e.unary[i]) for i in range(len(POSITIONS))],
                             pairs=[[bitmask(e.pairs[i,j]) for j in range(len(POSITIONS))] for i in range(len(POSITIONS))],
                             guard=[[bool(e.guard[i,j]) for j in range(len(POSITIONS))] for i in range(len(POSITIONS))]))
        return rows
    finally:w.close()

def run(seeds):
    rows=[]
    for seed,family in itertools.product(seeds,FAMILIES):
        rows+=trial(seed,family);print('PROBE',seed,family,flush=True)
    return dict(seeds=list(seeds),families=FAMILIES,modes=MODES,positions=POSITIONS,grid=GRID,rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds),separators=(',',':'))+'\n')
