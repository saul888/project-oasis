"""061: opt-in task certificate controller in existing Panda routing benchmark.
Existing 050 modes/world/controller are reused unchanged. Simulator-only.
"""
import argparse,json,subprocess,time,select
from pathlib import Path
from certificate_routing import RoutingWorld,route,controller,IO,FAMILIES,MODES,E,B,N

AGENT=Path(__file__).with_name("task_certificate_agent.mjs")
NEW_MODE="task-hybrid"

class TaskBridge:
    def __init__(self):
        self.proc=subprocess.Popen(["node",str(AGENT)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def call(self,msg):
        self.proc.stdin.write(json.dumps(msg)+"\n")
        self.proc.stdin.flush()
        if not select.select([self.proc.stdout],[],[],30)[0]:
            raise RuntimeError("task agent response timeout")
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError("task agent terminated")
        return json.loads(line)
    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
            if self.proc.returncode:
                raise RuntimeError("task agent nonzero exit")
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)
            raise
        finally:
            self.proc.stdout.close()

def config(w):
    return dict(op="init",initial=w.initial_bits,history=w.history,E=E,B=B,w=w.weights,threshold=w.threshold,cost=w.cost)

def task_route(w,read):
    frames=paid=0
    ms=0.
    bridge=None
    decision=None
    try:
        bridge=TaskBridge()
        z=bridge.call(config(w))
        while True:
            ms+=z.get("ms",0)
            if z.get("status")=="fault":
                decision=dict(status="fault",reason=z.get("error"))
                break
            if z.get("status")=="certified":
                if type(z.get("answer")) is not int or z["answer"] not in (0,1) or z.get("i") is not None:
                    raise RuntimeError("invalid certificate")
                decision=dict(status="certified",answer=z["answer"])
                break
            i=z.get("i")
            if z.get("status")!="observe" or type(i) is not int or not 0<=i<N or frames>=N*(2*E+1):
                raise RuntimeError("invalid query or read cap")
            y=read(i);frames+=1;paid+=w.cost[i]
            z=bridge.call(dict(op="read",i=i,y=y))
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
        decision=dict(status="fault",reason=str(exc))
    finally:
        if bridge is not None:
            try:
                bridge.close()
            except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
                decision=dict(status="fault",reason="bridge shutdown: "+str(exc))
    return dict(**decision,diagnostic_frames=frames,diagnostic_cost=paid,planning_ms=ms)

def protocol():
    cfg=dict(op="init",initial=[0,0],history=[dict(k=1,obs=[])],E=1,B=0,w=[1,1],threshold=1,cost=[1,1])
    bridge=TaskBridge()
    try:
        assert bridge.call(dict(op="read",i=0,y=0))["status"]=="fault"
        z=bridge.call(cfg);assert z["status"]=="observe"
        assert bridge.call(dict(op="read",i=z["i"],y=2))["status"]=="fault"
        assert bridge.call(dict(op="read",i=z["i"],y=0))["status"]=="fault"
        assert bridge.call(cfg)["status"]=="observe"
        assert bridge.call(dict(cfg,cost=[0,1]))["status"]=="fault"
        assert bridge.call(dict(op="read",i=0,y=0))["status"]=="fault"
        return 7
    finally:bridge.close()

def run(seeds):
    checks=protocol()
    rows=[];calibration=[]
    modes=[*MODES,NEW_MODE]
    for seed in seeds:
        for family in FAMILIES:
            for mode in modes:
                w=RoutingWorld(seed,family)
                try:
                    start=time.perf_counter()
                    decision=task_route(w,w.read) if mode==NEW_MODE else dict(status="decision",**route(w.read,w.initial_bits,w.history,w.weights,w.threshold,w.cost,mode))
                    row=dict(seed=seed,family=family,mode=mode,**decision,
                             decision_wall_ms=(time.perf_counter()-start)*1000)
                    actuation_start=time.perf_counter()
                    if decision["status"] in ("certified","decision"):
                        w.select_goal(decision["answer"])
                        result=controller(IO(w),{"color":"red","task":"place"},"residual",{},0)
                        row.update(result);row.update(w.evaluate());row.update(w.assess(decision["answer"]))
                        row["actuated"]=True
                    else:
                        row.update(actuated=False,decision_correct=False,physical_task_success=False,success=False,
                                   actual_errors=w.report_errors,actual_excess=w.excess,
                                   assumptions_met=w.report_errors<=E and w.excess<=B)
                    row.update(history_frames=w.history_frames,elapsed_ms=(time.perf_counter()-start)*1000,
                               actuation_wall_ms=(time.perf_counter()-actuation_start)*1000 if row["actuated"] else 0)
                    assert w.status_frames==decision["diagnostic_frames"]
                    rows.append(row);print("TASK_ROUTING_TRIAL "+json.dumps(row),flush=True)
                finally:w.close()
        # Uninjected raw classifier readings, measured separately from trial cost.
        w=RoutingWorld(seed,"quiet")
        try:
            bad=0
            for i in range(N):
                for _ in range(5):bad+=int(w.camera_bit(i)!=w.truth[i])
            calibration.append(dict(seed=seed,frames=N*5,errors=bad,history_frames=w.history_frames,history_errors=w.report_errors))
        finally:w.close()
    # Deliberately exceed E in the history using a known unchanged initial state.
    # No route command is executed: this checks detectable model inconsistency.
    bridge=TaskBridge()
    try:
        z=bridge.call(dict(op="init",initial=[0]*N,history=[dict(k=0,obs=[[i,1] for i in range(N)])],E=E,B=0,w=[1]*N,threshold=2,cost=[1]*N))
        assert z["status"]=="fault" and "answer" not in z
    finally:bridge.close()
    # A false report can remain consistent with the declared model, so a
    # certificate cannot detect every budget violation. No actuator involved.
    bridge=TaskBridge()
    try:
        z=bridge.call(dict(op="init",initial=[0,0],history=[dict(k=1,obs=[])],E=0,B=0,w=[1,0],threshold=1,cost=[1,1]))
        assert z["status"]=="observe" and z["i"]==0
        z=bridge.call(dict(op="read",i=0,y=1))
        assert z["status"]=="certified" and z["answer"]==1
        undetectable=dict(true_answer=0,reported_answer=1,actual_errors=1,declared_E=0)
    finally:bridge.close()
    summary={}
    for mode in modes:
        group=[r for r in rows if r["mode"]==mode]
        summary[mode]=dict(trials=len(group),faults=sum(r["status"]=="fault" for r in group),
            **{k:sum(r.get(k,0) for r in group) for k in ["actuated","decision_correct","physical_task_success","success","assumptions_met","diagnostic_frames","diagnostic_cost","history_frames","planning_ms","decision_wall_ms","actuation_wall_ms","elapsed_ms"]})
    assert len(rows)==len(seeds)*len(FAMILIES)*len(modes)
    # Conditional certificate guarantee, not an assertion of physical success.
    assert all(r["decision_correct"] for r in rows if r["mode"]==NEW_MODE and r["assumptions_met"] and r["actuated"])
    return dict(seeds=seeds,protocol_checks=checks,detectable_inconsistent_history_rejected=True,calibration=calibration,undetectable_budget_violation=undetectable,summary=summary,rows=rows)

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="task-routing.json");a.add_argument("--seeds",nargs="+",type=int,default=[61051,61052,61053,61054])
    args=a.parse_args();r=run(args.seeds);Path(args.output).write_text(json.dumps(r,indent=2))
    print("TASK_ROUTING_RESULTS "+json.dumps(r["summary"]),flush=True)
