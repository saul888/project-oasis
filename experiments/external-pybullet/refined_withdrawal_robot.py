"""073: fine horizontal coverage + time-sliced withdrawal revocation."""
import argparse,itertools,json,time
from pathlib import Path
import numpy as np
import pybullet as p
from cross_view_witness_robot import CrossWorld,CrossIO,acquire as acquire072
from enclosure_witness_robot import grid,missing,corrupt
from enclosure_witness import LOW,N,STEP,TILE
from refined_withdrawal import level_plan,refined_plan,guard_decision,height_decision,HEIGHT_ACTIVATE,HEIGHT_GRID,BURST,OPEN_STEPS,MOVE_STEPS
from diameter_task import predicted_footprint
from diameter_task_robot import select_source,move_delta,retreat,LIFT,PARK
from support_release import ground,SQUEEZE,PAD_TOTAL,PAD_WITHDRAW
from pilot import ARM,FINGERS,TIP,DOWN

FAMILIES=('clean','common-bad0','common-drop0','oversize','too-wide','clutter','thin-wing','thin-offset','needle','thin-crossfault','two-falseclear','vertical-two-bad','all-missing','micro-needle','needle-H2bad','withdraw-push','withdraw-teleport','withdraw-loss','withdraw-stale')
MODES=('coarse-open','coarse-guard','fine-open','fine-guard','coarse-full-open','coarse-full-guard')
HELD_MODES=MODES[:4]
SEEDS=(73051,73052,73053,73054)
def basefamily(f):
    return 'needle' if f in ('micro-needle','needle-H2bad') else 'clean' if f.startswith('withdraw-') else f

class RefinedWorld(CrossWorld):
    def __init__(self,s,f,m):
        self.withdraw_running=False;self.withdraw_ticks=0;self.family073=f;self.mode073=m
        self.fine_queries=self.fine_coarse_rays=self.fine_extra_rays=0
        self.monitor_reads=self.height_reads=self.height_rays=0;self.monitor_baseline=None;self.height_baseline=None
        super().__init__(s,basefamily(f))
        if f=='needle-H2bad':self.family071='two-falseclear'
        if f=='micro-needle':
            pp=[('box',(0.,0.,0.),(.025,.018,.025)),('box',(0.,.006,.0184),(.105,.0002,.0002))]
            p.removeBody(self.obj);self.parts=pp;rgba=[.95,.025,.025,1] if self.cfg['color']=='red' else [.95,.025,.9,1]
            col=p.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],collisionFramePositions=[q[1] for q in pp])
            vis=p.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*len(pp),halfExtents=[q[2] for q in pp],visualFramePositions=[q[1] for q in pp],rgbaColors=[rgba]*len(pp))
            self.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[*self.cfg['initial'][:2],.026])
            p.changeDynamics(self.obj,-1,lateralFriction=.8,rollingFriction=.002);self._settle(100)
    def mark(self,kind,**fields):
        if kind=='withdraw-start':self.withdraw_running=True;self.withdraw_ticks=0
        super().mark(kind,**fields)
        if kind in ('withdraw-end','withdraw-revoked'):self.withdraw_running=False
    def _settle(self,n):
        if not self.withdraw_running:return super()._settle(n)
        for _ in range(n):
            self.withdraw_ticks+=1;t=self.withdraw_ticks
            if self.family073 in ('withdraw-push','withdraw-stale') and 12<=t<36:
                pos=p.getBasePositionAndOrientation(self.obj)[0]
                p.applyExternalForce(self.obj,-1,[1.6,0,0],pos,p.WORLD_FRAME)
                if t==12:self.mark('withdraw-disturbance',type='force',tick=t,force=[1.6,0,0])
            if self.family073=='withdraw-teleport' and t==12:
                pos,ori=p.getBasePositionAndOrientation(self.obj)
                p.resetBasePositionAndOrientation(self.obj,[pos[0]+.045,pos[1],pos[2]],ori);p.resetBaseVelocity(self.obj,[0,0,0],[0,0,0])
                self.mark('withdraw-disturbance',type='jump',tick=t,delta=[.045,0,0])
            super()._settle(1)
    def survey(self,b,a,k,air,phase):
        if not self.mode073.startswith('fine'):return super().survey(b,a,k,air,phase)
        self.enclosure_queries+=1;self.fine_queries+=1
        xx=grid(b,a,k);zz,coarse=level_plan(b,air);n=len(xx);L=len(zz);other=1-a
        unavailable=missing(self.family071,b)
        raw=reported=None;blocked=[];refined=[];nc=ne=robot=otherhit=0
        def emit(ix):
            nonlocal robot,otherhit
            if not ix:return []
            loc=np.array(ix);starts=np.zeros((len(ix),3));ends=starts.copy()
            starts[:,a]=ends[:,a]=xx[loc//L];starts[:,2]=ends[:,2]=zz[loc%L]
            lr=(LOW[other],LOW[other]+N[other]*STEP);direction=1 if b==0 or b==2 and a==0 else -1
            starts[:,other],ends[:,other]=lr if direction==1 else lr[::-1]
            hits=p.rayTestBatch(starts.tolist(),ends.tolist(),numThreads=1);ids=np.array([h[0] for h in hits]);v=(ids>=0)&(ids!=self.plane)
            robot+=int(np.sum(ids==self.robot));otherhit+=int(np.sum(v&(ids!=self.robot)&(ids!=self.obj)))
            return loc[v].tolist()
        if not unavailable:
            ci=[i*L+j for i in range(n) for j in coarse];nc=len(ci);ch=emit(ci)
            refined,ei=refined_plan(b,air,n,ch);ne=len(ei);eh=emit(ei);blocked=sorted(ch+eh);bc={i//L for i in blocked}
            raw=[i not in bc for i in range(n)];reported=[corrupt(self.family071,b,a,k*TILE+i,r) for i,r in enumerate(raw)]
            self.enclosure_rays+=nc+ne;self.enclosure_blocked+=len(blocked);self.fine_coarse_rays+=nc;self.fine_extra_rays+=ne
        packet=dict(bank=b,axis=a,tile=k,clear=reported)
        self.mark('enclosure-survey',phase=phase,air=air,packet=packet,raw_clear=raw,blocked_indices=blocked,rays=nc+ne,robot_hits=robot,other_hits=otherhit,unavailable=unavailable,fine=True,level_count=L,coarse_levels=coarse,refined_columns=refined,coarse_rays=nc,extra_rays=ne)
        return packet
    def height_profile(self):
        x,y,step,n=HEIGHT_GRID;pts=np.array(list(itertools.product(x+step*(np.arange(n)+.5),y+step*(np.arange(n)+.5))))
        starts=np.column_stack((pts,np.full(len(pts),.115)));ends=np.column_stack((pts,np.full(len(pts),.001)))
        hits=p.rayTestBatch(starts.tolist(),ends.tolist(),numThreads=1)
        self.height_reads+=1;self.height_rays+=len(hits)
        return [[i,int(round(h[3][2]*1000))] for i,h in enumerate(hits) if h[0]>=0 and h[0]!=self.plane]
    def monitor(self):
        raw=self.pressure();self.monitor_reads+=1
        if self.monitor_baseline is None:self.monitor_baseline=raw
        reported=raw
        if self.withdraw_ticks>=12 and self.family073=='withdraw-loss':reported=None
        if self.withdraw_ticks>=12 and self.family073=='withdraw-stale':reported=self.monitor_baseline
        hraw=None;hrep=None
        if self.tip()[2]>=HEIGHT_ACTIVATE:
            hraw=self.height_profile()
            if self.height_baseline is None:self.height_baseline=hraw
            hrep=self.height_baseline if self.family073=='withdraw-stale' and self.withdraw_ticks>=12 else hraw
        self.mark('withdraw-monitor',tick=self.withdraw_ticks,raw=raw,reported=reported,height_raw=hraw,height_reported=hrep)
        return dict(pressure=reported,height=hrep)
    def open_command(self):
        self.closed=False;self.holding=False;self.finger_cmds+=1
        for j in FINGERS:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=.04,force=2.,maxVelocity=.1)
        self.mark('guard-command',stage='open',target=.04,ticks=OPEN_STEPS)
    def move_command(self,xyz,stage):
        q=p.calculateInverseKinematics(self.robot,TIP,list(xyz),DOWN,maxNumIterations=160,residualThreshold=1e-5)
        for j in ARM:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=q[j],force=100,maxVelocity=1.15)
        self.moves+=1;self.mark('guard-command',stage=stage,target=list(xyz),ticks=MOVE_STEPS)
    def freeze(self):
        for j in ARM:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=p.getJointState(self.robot,j)[0],force=100,maxVelocity=1.15)
        for j in FINGERS:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=p.getJointState(self.robot,j)[0],force=2.,maxVelocity=.1)
        self.mark('guard-hold',tick=self.withdraw_ticks)
class RefinedIO(CrossIO):
    def __init__(self,w):
        super().__init__(w);self.monitor=w.monitor;self.open_command=w.open_command;self.move_command=w.move_command;self.advance=w._settle;self.freeze=w.freeze

def guarded_withdraw(io,xy):
    baseline=io.monitor();hbase=None
    def decide(read):
        nonlocal hbase
        if hbase is None and read['height'] is not None:hbase=read['height']
        d=guard_decision(baseline['pressure'],read['pressure']);h=height_decision(hbase,read['height'])
        return dict(ok=bool(d['ok'] and h['ok']),reason=d['reason'] if not d['ok'] else h['reason'] if not h['ok'] else 'ok',pressure=d,height=h)
    d=decide(baseline);io.mark('guard-decision',stage='initial',decision=d)
    if not d['ok']:io.freeze();return False,d['reason']
    for stage,ticks,target in [('open',OPEN_STEPS,None),('lift',MOVE_STEPS,[*xy,LIFT]),('park',MOVE_STEPS,PARK)]:
        if stage=='open':io.open_command()
        else:io.move_command(target,stage)
        elapsed=0
        while elapsed<ticks:
            n=min(BURST,ticks-elapsed);io.advance(n);elapsed+=n
            r=io.monitor();d=decide(r)
            io.mark('guard-decision',stage=stage,elapsed=elapsed,decision=d)
            if not d['ok']:io.freeze();return False,d['reason']
    return True,'ok'

def controller(io,mode):
    guarded=mode.endswith('guard')
    def get(phase,purpose,pad=0.):
        io.set_phase(phase);return acquire072(io,phase,'hybrid-full' if 'full' in mode else 'hybrid-active',purpose,pad)
    def finish(reason,lifted=False,release=False,withdraw=False,verified=False,attempted=False,started=False,revoked=False):
        return dict(reason=reason,lifted=lifted,release_authorized=release,withdrawal_authorized=withdraw,verified=verified,release_attempted=attempted,withdrawal_started=started,withdrawal_revoked=revoked)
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
    if guarded:
        ok,why=guarded_withdraw(io,xy)
        if not ok:
            io.mark('withdraw-revoked',reason=why,certified=False,predicted=pred)
            return finish('withdraw revoked: '+why,True,True,attempted=True,started=True,revoked=True)
    else:io.fingers(.04,2.);io.move([*xy,LIFT]);io.move(PARK)
    io.mark('withdraw-end',certified=True,predicted=pred)
    v=get('final','verify')
    return finish('verified' if v['certified'] else 'not verified',True,True,True,v['certified'],True,True)

def trial(seed,family,mode):
    w=RefinedWorld(seed,family,mode);start=time.perf_counter()
    try:
        r=controller(RefinedIO(w),mode)
        return dict(seed=seed,family=family,mode=mode,**r,**w.final(),pressure_reads=w.pressure_reads,contact_reads=w.contact_reads,range_reads=w.range_reads,rays=w.rays,ref_queries=w.ref_queries,ref_rays=w.ref_rays,ref_hits=w.ref_hits,enclosure_queries=w.enclosure_queries,enclosure_rays=w.enclosure_rays,enclosure_blocked=w.enclosure_blocked,vertical_queries=w.vertical_queries,vertical_rays=w.vertical_rays,vertical_blocked=w.vertical_blocked,fine_queries=w.fine_queries,fine_coarse_rays=w.fine_coarse_rays,fine_extra_rays=w.fine_extra_rays,monitor_reads=w.monitor_reads,height_reads=w.height_reads,height_rays=w.height_rays,withdraw_ticks=w.withdraw_ticks,parts=w.parts,elapsed_ms=(time.perf_counter()-start)*1000,trace=w.raw_events)
    finally:w.close()
def run(seeds,families,modes):
    rows=[]
    for s,f,m in itertools.product(seeds,families,modes):
        r=trial(s,f,m);rows.append(r);print('TRIAL '+json.dumps({k:v for k,v in r.items() if k not in ('trace','final')}),flush=True)
    return dict(seeds=list(seeds),families=list(families),modes=list(modes),rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',type=int,nargs='+',default=SEEDS);a.add_argument('--families',nargs='+',choices=FAMILIES,default=FAMILIES);a.add_argument('--modes',nargs='+',choices=MODES,default=HELD_MODES);a.add_argument('--output',required=True);x=a.parse_args()
    Path(x.output).write_text(json.dumps(run(x.seeds,x.families,x.modes),separators=(',',':'))+'\n')
