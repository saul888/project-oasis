"""067: independent pressure witnesses and observed load-transfer/withdrawal.
Simulation; endpoint-only conditional certificate for total release, separately
rechecked after load transfer. Neither guarantees intermediate path containment.
"""
import argparse,itertools,json,math,time
from pathlib import Path
import numpy as np
import pybullet as p
from diameter_task import D,EPS,subset_bound,contains,translation,goal_box,predicted_footprint,MOVE_PAD,REFERENCE,footprint
from diameter_task_robot import TaskWorld,IO66,select_source,scan,move_delta,retreat,shape_parts,FINAL_VIEWS,LIFT,PARK
from pilot import FINGERS

FAMILIES=('nominal','rectangular','small','asym-l','asym-offset','balanced-offset','source-shift','single-fault','common-shift','dual-shift','oversize')
MODES=('point-abrupt','point-supported','robust-abrupt','robust-supported-vision','robust-supported')
SEEDS=tuple(range(67051,67055))
PAD_ABRUPT=.055
PAD_WITHDRAW=.012
PAD_TOTAL=.012
PRESS_CELL=.005
LOAD_MIN=.12
SQUEEZE=(2.,.5,.12)
GROUND_STEPS=5
GROUND_STEP=.004

def mandatory_footprint(reports,pressure,cap=1):
    """Trusted pressure witness included in EVERY hypothesis; camera-only fault cap."""
    if pressure is None:
        return dict(status='unknown',box=None,bounded_hypotheses=0,unknown_hypotheses=1,inconsistent_hypotheses=0)
    boxes=[];nu=ni=0
    for k in range(min(cap,len(reports))+1):
        for drop in itertools.combinations(range(len(reports)),k):
            s,b=subset_bound([pressure]+[r for i,r in enumerate(reports) if i not in drop])
            if s=='bounded':boxes.append(b)
            elif s=='unknown':nu+=1
            else:ni+=1
    status='unknown' if nu else 'bounded' if boxes else 'inconsistent'
    return dict(status=status,box=([min(b[0][i] for b in boxes) for i in (0,1)],[max(b[1][i] for b in boxes) for i in (0,1)]) if status=='bounded' else None,
                bounded_hypotheses=len(boxes),unknown_hypotheses=nu,inconsistent_hypotheses=ni)

class SupportWorld(TaskWorld):
    def __init__(self,seed,family):
        super().__init__(seed,{'balanced-offset':'asym-offset','dual-shift':'common-shift'}.get(family,family))
        self.family067=family;self.pressure_reads=0
        if family=='balanced-offset':
            # Shift all geometry into the inertial frame by a volume-weighted
            # centroid, not by changing its relative shape. No policy sees this.
            parts=shape_parts('asym-offset',self.cfg['color'])
            # overlapping boxes: use exact union volume centroid in XY (equal z).
            a,b=parts;lo=np.maximum(np.array(a[1])-np.array(a[2]),np.array(b[1])-np.array(b[2]))
            hi=np.minimum(np.array(a[1])+np.array(a[2]),np.array(b[1])+np.array(b[2]))
            va=np.prod(np.array(a[2])*2);vb=np.prod(np.array(b[2])*2);vi=np.prod(np.maximum(0,hi-lo))
            center=(va*np.array(a[1])+vb*np.array(b[1])-vi*(lo+hi)/2)/(va+vb-vi)
            self.parts=[(k,tuple(np.array(off)-center),h) for k,off,h in parts]
            p.removeBody(self.obj)
            col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*len(self.parts),halfExtents=[q[2] for q in self.parts],collisionFramePositions=[q[1] for q in self.parts])
            rgba=[.95,.025,.025,1] if self.cfg['color']=='red' else [.95,.025,.9,1]
            vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(self.parts),halfExtents=[q[2] for q in self.parts],visualFramePositions=[q[1] for q in self.parts],rgbaColors=[rgba]*len(self.parts))
            pos=np.array(self.cfg['initial']);pos[:2]+=center[:2];pos[2]=.026
            self.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=pos.tolist())
            p.changeDynamics(self.obj,-1,lateralFriction=.8,rollingFriction=.002);self._settle(100)
    def pressure(self):
        # Simulated 5 mm pressure-mat cells in the public workspace: aggregate
        # every loaded floor contact, never give policy contacting body IDs.
        self.pressure_reads+=1;cells={};wrong=0
        for c in p.getContactPoints(bodyA=self.plane):
            x,y,z=c[5];f=max(0.,float(c[9]))
            if not (.20<=x<=.82 and -.35<=y<=.45 and f>.005):continue
            q=(round(x/PRESS_CELL)*PRESS_CELL,round(y/PRESS_CELL)*PRESS_CELL)
            cells[q]=cells.get(q,0.)+f
            wrong+=int(c[2]!=self.obj)
        # Separate simulated robot-floor contact sensor. No target identity.
        robot_contact=any(c[3]>=0 and c[9]>.05 for c in p.getContactPoints(bodyA=self.robot,bodyB=self.plane))
        if self.family067=='dual-shift':cells={(x+.160,y):v for (x,y),v in cells.items()}
        load=sum(cells.values());points=list(cells)
        packet=dict(low=np.min(points,axis=0).tolist(),high=np.max(points,axis=0).tolist()) if points and load>=LOAD_MIN and not robot_contact else None
        out=dict(load=load,robot_contact=robot_contact,packet=packet,cells=[[list(k),v] for k,v in sorted(cells.items())])
        self.mark('pressure',reported=out,wrong_contacts=wrong)
        return out
    def snapshot(self):
        s=super().snapshot();s['angular_velocity']=list(p.getBaseVelocity(self.obj)[1]);return s

class IO(IO66):
    def __init__(self,w):super().__init__(w);self.pressure=w.pressure

def supported_scan(io,phase,pad,adaptive=True,use_position=True):
    pressure=io.pressure();rs=[];history=[];goal=goal_box()
    for i in FINAL_VIEWS:
        rs.append(io.look(i,phase));b=mandatory_footprint(rs,pressure['packet']) if use_position else footprint(rs,1)
        # at least two visible LOW reports; pressure must itself be inside goal
        # (necessary for whole target containment), including cell error margin.
        settled=sum(r is not None and r['zmax']<.10 for r in rs)>=2
        packet=pressure['packet']
        support_inside=packet is not None and (not use_position or all(a-EPS>=g and c+EPS<=h for a,c,g,h in zip(packet['low'],packet['high'],goal[0],goal[1])))
        ok=bool(settled and support_inside and contains(b,goal,pad))
        history.append(dict(bound=b,certified=ok,settled=settled,support_inside=support_inside))
        if adaptive and len(rs)>=2 and (ok or b['status']=='inconsistent'):break
    a=dict(phase=phase,pad=pad,use_position=use_position,pressure=pressure,reports=rs,views=list(FINAL_VIEWS[:len(rs)]),history=history,**history[-1])
    io.mark('supported-acquisition',record=a);return a

def ground(io,g,controlled):
    xy=io.tip()[:2];io.move([*xy,g['z']])
    if not controlled:return True
    for k in range(GROUND_STEPS+1):
        pr=io.pressure()
        if pr['robot_contact']:return False
        if pr['packet'] is not None:return True
        z=io.tip()[2]-GROUND_STEP
        if k==GROUND_STEPS or z<.017:return False
        io.move([*xy,z])
    return False

def controller(io,mode):
    robust=mode.startswith('robust');controlled='supported' in mode;use_position=mode!='robust-supported-vision'
    m='diameter-adaptive' if robust else 'diameter-fixed'
    def finish(reason,lifted=False,withdrawal=False,verified=False,attempted=False,release_authorized=False):
        return dict(reason=reason,lifted=lifted,withdrawal_authorized=withdrawal,verified=verified,release_attempted=attempted,release_authorized=release_authorized)
    g=select_source(io)
    if g is None:return finish('no lift')
    a=scan(io,'carry',m,'translate')
    if not a['elevated'] or (robust and not a['certified']):
        retreat(io,g);return finish('carry unresolved',True)
    if robust:q=a['translation']['command']
    else:q=(np.asarray(REFERENCE)-np.median([r['xyz'][:2] for r in a['reports'] if r],axis=0)).tolist()
    if not move_delta(io,a,q,robust):
        retreat(io,g);return finish('lost transport grasp',True)
    a=scan(io,'arrival',m,'arrive')
    if robust and not a['certified']:
        retreat(io,g);return finish('arrival unresolved',True)
    if not ground(io,g,controlled):
        retreat(io,g);return finish('no supported descent',True)
    if controlled:
        # Before reducing squeeze, independent pressure+RGB-D must bound the
        # current occupied footprint with declared total endpoint drift margin.
        # This does NOT certify intermediate motion during unload.
        a=supported_scan(io,'pre-unload',PAD_TOTAL,adaptive=robust,use_position=use_position)
        if robust and not a['certified']:
            retreat(io,g);return finish('pre-unload gate refused',True)
        release_authorized=bool(robust and a['certified'])
        io.mark('unload-start',bound=a['bound'],pre_gate=a['certified'],certified=release_authorized,pad=PAD_TOTAL,predicted=predicted_footprint(a['bound'],[0.,0.],PAD_TOTAL) if release_authorized else None)
        for force in SQUEEZE:
            io.fingers(0,force)
            t=io.tactile();pr=io.pressure()
            io.mark('unload-step',force=force,tactile=t,pressure=pr)
        io.mark('unload-end')
        a=supported_scan(io,'withdraw',PAD_WITHDRAW,adaptive=robust,use_position=use_position)
        authorized=robust and a['certified']
        if robust and not authorized:
            # Unload may already have made retention impossible. Record this
            # as an attempted release / refusal, not successful certified control.
            retreat(io,g);return finish('withdrawal gate refused',True,attempted=True,release_authorized=release_authorized)
        bound=a['bound'];pad=PAD_WITHDRAW
    else:
        a=scan(io,'grounded',m,'release')
        authorized=robust and a['certified']
        if robust and not authorized:
            retreat(io,g);return finish('abrupt release refused',True)
        bound=a['bound'];pad=PAD_ABRUPT;release_authorized=authorized
    xy=io.tip()[:2]
    pred=predicted_footprint(bound,[0.,0.],pad) if authorized else None
    io.mark('withdraw-start',certified=authorized,bound=bound,pad=pad,predicted=pred)
    io.fingers(.04,2. if controlled else 25.)
    io.move([*xy,LIFT]);io.move(PARK)
    io.mark('withdraw-end',certified=authorized,predicted=pred)
    if controlled:v=supported_scan(io,'final',0.,adaptive=robust,use_position=use_position)
    else:v=scan(io,'final',m,'verify')
    return finish('verified' if v['certified'] else 'not verified',True,authorized,v['certified'],True,release_authorized)

def trial(seed,family,mode):
    w=SupportWorld(seed,family);start=time.perf_counter()
    try:
        ans=controller(IO(w),mode)
        return dict(seed=seed,family=family,mode=mode,**ans,**w.final(),pressure_reads=w.pressure_reads,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()

def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
