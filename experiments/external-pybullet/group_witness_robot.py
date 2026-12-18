"""068: independent calibrated simulated range curtains + contact anchor.
No target pose/identity reaches the policy. Simulated own-robot ray masking is idealized.
"""
import argparse,itertools,json,math,time
from pathlib import Path
import numpy as np
import pybullet as p
from diameter_task import D,EPS,MOVE_PAD,REFERENCE,contains,translation,goal_box,predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK,FINAL_VIEWS,VIEWS
from support_release import SupportWorld,IO as IO67,controller as legacy,ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW
from pilot import FINGERS
from group_witness import group_bound

FAMILIES=('nominal','rectangular','small','asym-offset','balanced-offset','source-shift','single-fault','camera-shift','range-shift','load-friction','range-clutter','both-remote-shift','dual-shift','all-shift','oversize')
MODES=('legacy-067','camera-contact','range-contact','group-full','group-adaptive')
SEEDS=tuple(range(68051,68055))
CELL=.005
DIRS=(0,1,2,3)
# Range curtains: X +/- and Y +/-; Z is independently selected by task phase,
# not the target truth. Fixed global ray grid; no target-specific ray queries.
def shifted(r,delta):
    if r is None:return None
    r=json.loads(json.dumps(r))
    for k in ('low','high','xyz'):
        if k in r:
            for i in (0,1):r[k][i]+=delta[i]
    return r

class GroupWorld(SupportWorld):
    def __init__(self,seed,family):
        base={'camera-shift':'common-shift','range-shift':'asym-offset','load-friction':'asym-l','both-remote-shift':'common-shift','range-clutter':'asym-offset','all-shift':'dual-shift'}.get(family,family)
        super().__init__(seed,base);self.family068=family;self.seed068=seed
        self.range_reads=self.rays=self.contact_reads=0
        if family=='load-friction':
            p.changeDynamics(self.obj,-1,mass=.14,lateralFriction=.45,rollingFriction=.003);self._settle(80)
        if family=='range-clutter':
            c=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.025,.025,.045]);v=p.createVisualShape(p.GEOM_BOX,halfExtents=[.025,.025,.045],rgbaColor=[.3,.3,.3,1])
            self.clutter=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=c,baseVisualShapeIndex=v,basePosition=[.76,-.27,.20])
    def contact(self):
        # Independent gripper taxel proxy: measured robot-side contact point
        # rounded to cells, transformed into public encoder/world coordinates.
        # Own-pad contacts only, no body ID provided to policy.
        self.contact_reads+=1;pts=[];loads=[];wrong=0
        for j in FINGERS:
            a=[]
            for c in p.getContactPoints(bodyA=self.robot,linkIndexA=j):
                if c[9]>.05:
                    pos=np.array(c[5]);pts.append(np.round(pos/CELL)*CELL);a.append(float(c[9]));wrong+=int(c[2]!=self.obj)
            loads.append(sum(a))
        if self.family068=='all-shift':pts=[x+np.array([.160,0.,0.]) for x in pts]
        packet=None
        if pts and min(loads)>.05:
            a=np.array(pts);packet=dict(low=a[:,:2].min(0).tolist(),high=a[:,:2].max(0).tolist(),zmin=float(a[:,2].min()),zmax=float(a[:,2].max()))
        out=dict(packet=packet,loads=loads,cells=[x.tolist() for x in pts])
        self.mark('contact-witness',reported=out,wrong_contacts=wrong)
        return out
    def range_scan(self,i,phase,air):
        self.range_reads+=1
        # 10 mm lateral sample spacing, 12 mm vertical; bounded quantization/noise.
        zz=np.arange(.144,.325,.012) if air else np.arange(.008,.109,.012)
        if i in (0,1):
            q=np.array(list(itertools.product(np.arange(-.32,.431,.010),zz)))
            a=np.column_stack((np.full(len(q),.16 if i==0 else .86),q))
            b=a.copy();b[:,0]=.86 if i==0 else .16
        else:
            q=np.array(list(itertools.product(np.arange(.23,.781,.010),zz)))
            a=np.column_stack((q[:,0],np.full(len(q),-.42 if i==2 else .50),q[:,1]))
            b=a.copy();b[:,1]=.50 if i==2 else -.42
        rr=p.rayTestBatch(a.tolist(),b.tolist(),numThreads=1);self.rays+=len(rr)
        pts=[];wrong=masked=0
        for k,r in enumerate(rr):
            oid=r[0]
            if oid<0 or oid==self.plane:continue
            if oid==self.robot:masked+=1;continue # idealized encoder/self-mask
            # Noise only via deterministic bounded offset + quantization (<=4.5mm).
            xyz=np.array(r[3]);noise=.002*np.sin(self.seed068*.17+i*2.13+k*.67+np.arange(3)*1.19)
            pts.append(np.round((xyz+noise)/CELL)*CELL);wrong+=int(oid!=self.obj)
        raw=None
        if pts:
            a=np.array(pts);raw=dict(low=a[:,:2].min(0).tolist(),high=a[:,:2].max(0).tolist(),zmin=float(a[:,2].min()),zmax=float(a[:,2].max()),hits=len(pts))
        delta=(.160,0.) if self.family068 in ('range-shift','both-remote-shift','all-shift') else (0.,0.)
        reported=shifted(raw,delta)
        self.mark('range-look',direction=i,phase=phase,air=air,raw=raw,reported=reported,rays=len(rr),masked=masked,wrong_hits=wrong,injected=list(delta))
        return reported

class IO(IO67):
    def __init__(self,w):super().__init__(w);self.contact=w.contact;self.range_scan=w.range_scan

def acquire(io,phase,mode,purpose,pad=0.):
    air=purpose in ('translate','arrive')
    anchor_record=io.contact() if air else io.pressure()
    anchor=anchor_record['packet']
    cams=[];ranges=[];sequence=[];history=[]
    corder=VIEWS if air else FINAL_VIEWS
    selected='camera' if mode=='camera-contact' else 'range' if mode=='range-contact' else 'group'
    adaptive=mode!='group-full'
    if selected=='camera':order=[('camera',i) for i in corder]
    elif selected=='range':order=[('range',i) for i in DIRS]
    else:
        order=[]
        for i in range(6):
            if i<4:order.extend([('range',DIRS[i]),('camera',corder[i])])
            else:order.append(('camera',corder[i]))
    goal=goal_box()
    def decide():
        b=group_bound(anchor,cams,ranges,selected)
        anchor_ok=anchor is not None and (anchor['zmin']>.12 if air else all(a-EPS>=g and c+EPS<=h for a,c,g,h in zip(anchor['low'],anchor['high'],goal[0],goal[1])))
        q=translation(b,goal,MOVE_PAD)
        ok=bool(anchor_ok and (q['certified'] if purpose=='translate' else contains(b,goal,pad)))
        return dict(bound=b,translation=q,anchor_ok=bool(anchor_ok),certified=ok)
    history.append(decide())
    for group,i in order:
        if adaptive and (history[-1]['certified'] or history[-1]['bound']['status']=='inconsistent' or anchor is None):break
        if group=='camera':cams.append(io.look(i,phase))
        else:ranges.append(io.range_scan(i,phase,air))
        sequence.append([group,i]);history.append(decide())
    a=dict(phase=phase,purpose=purpose,pad=pad,air=air,selected=selected,mode=mode,anchor_record=anchor_record,cam=cams,range=ranges,sequence=sequence,history=history,**history[-1])
    io.mark('group-acquisition',record=a)
    return a

def group_controller(io,mode):
    def finish(reason,lifted=False,release=False,withdraw=False,verified=False,attempted=False):
        return dict(reason=reason,lifted=lifted,release_authorized=release,withdrawal_authorized=withdraw,verified=verified,release_attempted=attempted)
    g=select_source(io)
    if g is None:return finish('no lift')
    a=acquire(io,'carry',mode,'translate')
    if not a['certified']:retreat(io,g);return finish('carry unresolved',True)
    if not move_delta(io,a,a['translation']['command'],True):retreat(io,g);return finish('lost transport grasp',True)
    a=acquire(io,'arrival',mode,'arrive')
    if not a['certified']:retreat(io,g);return finish('arrival unresolved',True)
    if not ground(io,g,True):retreat(io,g);return finish('no supported descent',True)
    a=acquire(io,'pre-unload',mode,'release',PAD_TOTAL)
    if not a['certified']:retreat(io,g);return finish('pre-unload gate refused',True)
    io.mark('unload-start',bound=a['bound'],pre_gate=True,certified=True,pad=PAD_TOTAL,predicted=predicted_footprint(a['bound'],[0.,0.],PAD_TOTAL))
    for force in SQUEEZE:
        io.fingers(0,force);t=io.tactile();pr=io.pressure();io.mark('unload-step',force=force,tactile=t,pressure=pr)
    io.mark('unload-end')
    a=acquire(io,'withdraw',mode,'release',PAD_WITHDRAW)
    if not a['certified']:retreat(io,g);return finish('withdrawal gate refused',True,True,attempted=True)
    xy=io.tip()[:2];pred=predicted_footprint(a['bound'],[0.,0.],PAD_WITHDRAW)
    io.mark('withdraw-start',certified=True,bound=a['bound'],pad=PAD_WITHDRAW,predicted=pred)
    io.fingers(.04,2.);io.move([*xy,LIFT]);io.move(PARK);io.mark('withdraw-end',certified=True,predicted=pred)
    v=acquire(io,'final',mode,'verify')
    return finish('verified' if v['certified'] else 'not verified',True,True,True,v['certified'],True)

def trial(seed,family,mode):
    w=GroupWorld(seed,family);start=time.perf_counter()
    try:
        io=IO(w);ans=legacy(io,'robust-supported') if mode=='legacy-067' else group_controller(io,mode)
        return dict(seed=seed,family=family,mode=mode,**ans,**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()
def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',nargs='+',type=int,default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
