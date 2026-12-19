"""066: physical PyBullet transfer to a region without a known object origin.
Simulator only. Exploratory grasp not certified; task certificate concerns
horizontal footprint translation/release under stated diameter/error contracts.
"""
import argparse,itertools,json,math,time
from pathlib import Path
import numpy as np
import pybullet as p
from view_geometry import ViewWorld,PARK
from pilot import WIDTH,HEIGHT,PROJ,TIP,FINGERS
from diameter_task import *

FAMILIES=('nominal','rectangular','small','asym-l','asym-offset','source-shift','single-fault','common-shift','oversize')
MODES=('point','diameter-zero','diameter-fixed','diameter-adaptive')
SEEDS=tuple(range(66051,66055))
SOURCE_VIEWS=(0,1,2,3)
VIEWS=(4,5,0,1,2,3)
FINAL_VIEWS=(0,1,2,3,4,5)
ATTEMPTS=3
HOVER=.23
LIFT=.25
MAX_CORRECTIONS=2

def shape_parts(family,color):
    f={'source-shift':'asym-l','single-fault':'asym-offset','common-shift':'asym-offset'}.get(family,family)
    if f=='nominal':
        return [('box',(0.,0.,0.),(.025,.025,.025))] if color=='red' else [('cylinder',(0.,0.,0.),(.024,.025))]
    if f=='rectangular':return [('box',(0.,0.,0.),(.033,.016,.025))]
    if f=='small':return [('box',(0.,0.,0.),(.015,.015,.020))]
    if f=='asym-l':return [('box',(0.,0.,0.),(.019,.014,.025)),('box',(.028,.014,0.),(.012,.020,.025))]
    if f=='asym-offset':return [('box',(.017,-.003,0.),(.016,.022,.025)),('box',(.035,.010,0.),(.012,.012,.025))]
    if f=='oversize':return [('box',(0.,0.,0.),(.071,.018,.025))]
    raise ValueError(f)

def create_shape(w,family):
    c=w.cfg['color'];parts=shape_parts(family,c);rgba=[.95,.025,.025,1] if c=='red' else [.95,.025,.9,1]
    x,y=w.cfg['initial'][:2];yaw=math.pi/4 if family=='rectangular' else 0.
    if family=='nominal':
        w.parts=parts;return
    p.removeBody(w.obj)
    if len(parts)==1:
        kind,off,h=parts[0];assert kind=='box'
        col=p.createCollisionShape(p.GEOM_BOX,halfExtents=h,collisionFramePosition=off)
        vis=p.createVisualShape(p.GEOM_BOX,halfExtents=h,visualFramePosition=off,rgbaColor=rgba)
    else:
        col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*len(parts),halfExtents=[q[2] for q in parts],collisionFramePositions=[q[1] for q in parts])
        vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(parts),halfExtents=[q[2] for q in parts],visualFramePositions=[q[1] for q in parts],rgbaColors=[rgba]*len(parts))
    z=max(q[2][2] for q in parts)+.001
    w.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[x,y,z],baseOrientation=p.getQuaternionFromEuler([0,0,yaw]))
    p.changeDynamics(w.obj,-1,lateralFriction=.8,rollingFriction=.002);w.parts=parts;w._settle(100)

class TaskWorld(ViewWorld):
    def __init__(self,seed,family):
        super().__init__(seed,'static','extent-adaptive');self.family066=family;self.seed066=seed;self.shifted=False
        self.raw_events=[];self.parts=[];create_shape(self,family);self.goal=list(REFERENCE)
        for pos in ([.50,-.65,.48],[.50,.65,.48]):
            v=p.computeViewMatrix(pos,[.50,0,.12],[1,0,0]);self.views.append(v);self.invs.append(np.linalg.inv(np.array(PROJ).reshape((4,4),order='F')@np.array(v).reshape((4,4),order='F')))
        p.removeBody(self.marker)
        v=p.createVisualShape(p.GEOM_BOX,halfExtents=[GOAL_HALF,GOAL_HALF,.0005],rgbaColor=[.02,.8,.02,1])
        self.marker=p.createMultiBody(baseMass=0,baseVisualShapeIndex=v,basePosition=[*REFERENCE,.0005])
    def extent(self):
        pos,ori=p.getBasePositionAndOrientation(self.obj);pos=np.array(pos);R=np.array(p.getMatrixFromQuaternion(ori)).reshape(3,3)
        lows=[];highs=[]
        for kind,off,h in self.parts:
            c=pos+R@np.array(off)
            if kind=='box':r=np.abs(R)@np.array(h)
            else:
                a=R[:,2];r=h[0]*np.sqrt(np.maximum(0,1-a*a))+h[1]*np.abs(a)
            lows.append(c-r);highs.append(c+r)
        return [np.min(lows,axis=0).tolist(),np.max(highs,axis=0).tolist()]
    def snapshot(self):
        pos,ori=p.getBasePositionAndOrientation(self.obj);vel,ang=p.getBaseVelocity(self.obj)
        return dict(extent=self.extent(),base=list(pos),orientation=list(ori),velocity=list(vel),tip=self.tip(),step=self.steps)
    def mark(self,kind,**fields):
        self.raw_events.append(dict(kind=kind,**fields,truth=self.snapshot()))
    def tip(self):return list(p.getLinkState(self.robot,TIP,computeForwardKinematics=True)[4])
    def move(self,xyz):
        super().move(xyz)
        if self.family066=='source-shift' and not self.shifted and not self.closed and xyz[2]>=.19 and xyz[1]<.025:
            pos,ori=p.getBasePositionAndOrientation(self.obj);sign=1 if self.seed066%2 else -1
            p.resetBasePositionAndOrientation(self.obj,[pos[0]+.055*sign,pos[1]-.040,pos[2]],ori)
            p.resetBaseVelocity(self.obj,[0,0,0],[0,0,0]);self._settle(60);self.shifted=True;self.mark('scripted-source-shift')
    def fingers(self,opening,force=25.):super().fingers(opening,force)
    def tactile(self):
        result=super().tactile()
        contacts=[sum(max(0.,x[9]) for x in p.getContactPoints(bodyA=self.robot,bodyB=self.obj,linkIndexA=j)) for j in FINGERS]
        self.mark('tactile',reported=result,actual_object_two_fingers=min(contacts)>.05)
        return result
    def look(self,i,phase):
        self.images+=1;self.frames+=1
        _,_,rgba,depth,seg=p.getCameraImage(WIDTH,HEIGHT,self.views[i],PROJ,renderer=p.ER_TINY_RENDERER,flags=p.ER_SEGMENTATION_MASK_OBJECT_AND_LINKINDEX)
        rgb=np.asarray(rgba).reshape(HEIGHT,WIDTH,4)[:,:,:3].astype(float);d=np.asarray(depth).reshape(HEIGHT,WIDTH)
        rr,gg,bb=rgb.transpose(2,0,1)
        mask=((rr>75)&(rr>1.65*gg)&(rr>1.65*bb)) if self.cfg['color']=='red' else ((rr>65)&(bb>65)&(rr>1.65*gg)&(bb>1.65*gg)&(bb>.55*rr))
        rows,cols=np.where(mask);raw=None;reported=None;wrong=0;delta=(0.,0.)
        if len(rows)>=5:
            ray=np.stack((2*(cols+.5)/WIDTH-1,1-2*(rows+.5)/HEIGHT,2*d[rows,cols]-1,np.ones(len(rows))))
            z=self.invs[i]@ray;pts=(z[:3]/z[3]).T
            wrong=int(np.sum((np.asarray(seg).reshape(HEIGHT,WIDTH)[rows,cols]&((1<<24)-1))!=self.obj))
            raw=dict(low=pts[:,:2].min(0).tolist(),high=pts[:,:2].max(0).tolist(),xyz=np.median(pts,axis=0).tolist(),zmin=float(pts[:,2].min()),zmax=float(pts[:,2].max()),top=float(np.percentile(pts[:,2],85)),pixels=len(rows))
            fault_phase=not phase.startswith('source')
            if fault_phase and self.family066=='single-fault' and i==1:delta=(.120,.045)
            if fault_phase and self.family066=='common-shift':delta=(.160,0.)
            reported=json.loads(json.dumps(raw))
            for k in ('low','high','xyz'):
                for a in range(2):reported[k][a]+=delta[a]
            if phase.startswith('source'):
                # A bounded subsample of real positive measurements, never ID/pose data.
                reported['points']=pts[::max(1,len(pts)//120)].tolist()
        self.mark('look',view=i,phase=phase,raw=raw,reported=reported,wrong_body_pixels=wrong,injected=list(delta))
        return reported
    def final(self):
        a=self.snapshot();box=[a['extent'][0][:2],a['extent'][1][:2]]
        resting=abs(a['extent'][0][2])<=.009 and np.linalg.norm(a['velocity'])<.035
        return dict(actual_success=occupied_contained(box,goal_box()) and bool(resting) and not self.closed,actual_goal_xy=occupied_contained(box,goal_box()),
                    resting=bool(resting),final=a,images=self.images,moves=self.moves,tactile_reads=self.tactile_reads,finger_commands=self.finger_cmds,drops=self.drops,steps=self.steps,source_shifted=self.shifted)

class IO66:
    def __init__(self,w):
        self.look=w.look;self.move=w.move;self.fingers=w.fingers;self.tactile=w.tactile;self.tip=w.tip;self.mark=w.mark

def source_scan(io,phase):
    return [io.look(i,'source-'+phase) for i in SOURCE_VIEWS]
def grasp_candidates(z):
    pts=np.array([p for r in z if r is not None for p in r['points']])
    if len(pts)==0:return [],None
    lo=pts[:,:2].min(0);hi=pts[:,:2].max(0);mid=(lo+hi)/2
    top=max(r['top'] for r in z if r is not None)
    cands=[mid]
    # Local x-slices (parallel-jaw closes along y). Candidate centers need not be
    # the object origin; visible local extents are a heuristic, not a certificate.
    for x in (mid[0],np.quantile(pts[:,0],.27),np.quantile(pts[:,0],.73)):
        s=pts[abs(pts[:,0]-x)<.012]
        if len(s)>=5:cands.append(np.array([x,(s[:,1].min()+s[:,1].max())/2]))
    cands.extend([np.median(pts[:,:2],axis=0)])
    unique=[]
    for x in cands:
        if not any(np.linalg.norm(x-y)<.007 for y in unique):unique.append(x)
    return [x.tolist() for x in unique],max(.025,min(.065,top-.015))

def select_source(io):
    for attempt in range(ATTEMPTS):
        io.fingers(.04);io.move(PARK)
        z=source_scan(io,'park');cand,gz=grasp_candidates(z)
        if not cand:continue
        xy=cand[min(attempt,len(cand)-1)]
        io.move([*xy,HOVER]);fresh=source_scan(io,'hover');c2,g2=grasp_candidates(fresh)
        if c2:
            new=c2[min(attempt,len(c2)-1)]
            if math.dist(new,xy)>.023:
                xy=new;gz=g2;io.move([*xy,HOVER]);io.mark('source-replan',candidate=xy,attempt=attempt)
        io.mark('exploratory-grasp',candidate=xy,z=gz,attempt=attempt)
        io.move([*xy,gz]);io.fingers(0,min(45.,30+8*attempt))
        if not io.tactile()['held']:continue
        io.move([*xy,LIFT])
        if io.tactile()['held']:
            io.mark('lift-contact',attempt=attempt);return dict(xy=xy,z=gz,tip=io.tip(),attempt=attempt)
    io.fingers(.04);io.move(PARK);return None

def scan(io,phase,mode,purpose):
    cap=0 if mode=='diameter-zero' else 1
    rs=[];history=[];g=goal_box();adaptive=mode=='diameter-adaptive';order=FINAL_VIEWS if purpose in ('verify','release') else VIEWS
    for i in order:
        rs.append(io.look(i,phase));b=footprint(rs,cap)
        high=sum(r is not None and r['zmax']>.12 for r in rs)
        low=sum(r is not None and r['zmax']<.10 for r in rs)
        elevated=high>=2;settled=low>=2
        q=translation(b,g,MOVE_PAD)
        ok=(q['certified'] and elevated) if purpose=='translate' else (contains(b,g) and elevated) if purpose=='arrive' else (contains(b,g,RELEASE_PAD) and settled) if purpose=='release' else (contains(b,g) and settled)
        history.append(dict(view=i,bound=b,translation=q,certified=bool(ok),elevated=elevated,settled=settled))
        if adaptive and len(rs)>=2 and (ok or b['status']=='inconsistent'):break
    a=dict(phase=phase,purpose=purpose,cap=cap,views=list(order[:len(rs)]),reports=rs,history=history,bound=b,translation=q,certified=bool(ok),elevated=elevated,settled=settled)
    io.mark('acquisition',record=a);return a

def move_delta(io,a,q,certified):
    # No hidden pose. Encoder FK gives current robot tip, then issue delta.
    before=io.tip();pred=predicted_footprint(a['bound'],q,MOVE_PAD) if certified else None
    io.mark('transport-start',phase=a['phase'],q=q,certified=certified,bound=a['bound'],predicted=pred)
    io.move([before[0]+q[0],before[1]+q[1],LIFT])
    io.mark('transport-end',phase=a['phase'],q=q,certified=certified,predicted=pred)
    return io.tactile()['held']

def retreat(io,g):
    if io.tactile()['held']:
        io.move([*g['tip'][:2],LIFT]);io.move([*g['tip'][:2],g['z']]);io.mark('recovery-release');io.fingers(.04);io.move([*g['tip'][:2],LIFT]);io.move(PARK)
    else:io.fingers(.04);io.move(PARK)

def controller(io,mode):
    g=select_source(io)
    if g is None:return dict(reason='no bilateral lift',lifted=False,release_authorized=False,verified=False)
    a=scan(io,'carry','diameter-fixed' if mode=='point' else mode,'translate')
    if not a['elevated']:
        retreat(io,g);return dict(reason='elevated target not witnessed',lifted=True,release_authorized=False,verified=False)
    if mode=='point':
        pts=[r['xyz'][:2] for r in a['reports'] if r is not None]
        q=(np.asarray(REFERENCE)-np.median(np.array(pts),axis=0)).tolist();ok=move_delta(io,a,q,False)
    else:
        if not a['certified']:
            retreat(io,g);return dict(reason='no certified translation',lifted=True,release_authorized=False,verified=False)
        ok=move_delta(io,a,a['translation']['command'],True)
    if not ok:
        retreat(io,g);return dict(reason='lost grasp during transfer',lifted=True,release_authorized=False,verified=False)
    r=None
    for k in range(MAX_CORRECTIONS+1):
        arrival=scan(io,'arrival-'+str(k),'diameter-fixed' if mode=='point' else mode,'arrive')
        if mode!='point' and not arrival['certified']:
            if k==MAX_CORRECTIONS or not arrival['translation']['certified'] or not arrival['elevated']:
                retreat(io,g);return dict(reason='arrival footprint unresolved',lifted=True,release_authorized=False,verified=False)
            if not move_delta(io,arrival,arrival['translation']['command'],True):
                retreat(io,g);return dict(reason='lost grasp during correction',lifted=True,release_authorized=False,verified=False)
            continue
        xy=io.tip()[:2];io.move([*xy,g['z']])
        # Lowering is NOT presumed rigid or horizontally bounded: reacquire
        # after physical descent, before authorizing the opening command.
        r=scan(io,'grounded-'+str(k),'diameter-fixed' if mode=='point' else mode,'release')
        if mode=='point' or r['certified']:break
        if k==MAX_CORRECTIONS or not io.tactile()['held']:
            retreat(io,g);return dict(reason='grounded footprint unresolved',lifted=True,release_authorized=False,verified=False)
        io.move([*xy,LIFT])
        if not io.tactile()['held']:
            retreat(io,g);return dict(reason='lost grasp on relift',lifted=True,release_authorized=False,verified=False)
    else:
        retreat(io,g);return dict(reason='arrival correction cap',lifted=True,release_authorized=False,verified=False)
    assert r is not None
    xy=io.tip()[:2];authorized=mode!='point' and r['certified']
    pred=predicted_footprint(r['bound'],[0.,0.],RELEASE_PAD) if authorized else None
    io.mark('release-start',certified=authorized,bound=r['bound'],predicted=pred)
    io.fingers(.04);io.move([*xy,LIFT]);io.move(PARK)
    io.mark('release-end',certified=authorized,predicted=pred)
    v=scan(io,'final','diameter-fixed' if mode=='point' else mode,'verify')
    return dict(reason='verified footprint' if v['certified'] else 'released but not certified',lifted=True,release_authorized=bool(authorized),verified=v['certified'])

def trial(seed,family,mode):
    w=TaskWorld(seed,family);start=time.perf_counter()
    try:
        ans=controller(IO66(w),mode);result=w.final()
        return dict(seed=seed,family=family,mode=mode,**ans,**result,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()

def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r)
        print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
