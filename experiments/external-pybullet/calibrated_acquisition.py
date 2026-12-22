"""Experiment 036: separate development threshold selection, then new public test seeds.
No novelty claim. The 035 result was inspected before designing this experiment."""
import argparse,json
from pathlib import Path
import numpy as np
from learned_dependency import learn,run_one,EPOCHS,FAMILIES
VAL=[3601,3602,3603]
TEST=[36101,36102,36103,36104,36105,36106]
GRID=[.006,.009,.012,.016,.022,.030,.045]
MODES=["adaptive-global","task-dense","adaptive-inflate","isotropic"]
MIN_RELIABILITY=.97
def stats(rows):
    s={k:sum(r[k] for r in rows) for k in ["success","first_success","calibration_pulses","diagnostic_pulses","attempts","overconfident_failure"]}
    s.update(tasks=len(rows),total_pulses=s["calibration_pulses"]+s["diagnostic_pulses"]+s["attempts"],
             mean_first_error=float(np.mean([r["first_error"] for r in rows])))
    return s
def evaluate(seeds,families,mode,prior,threshold):
    return [r for seed in seeds for f in families for r in run_one(seed,f,mode,prior,threshold)]
def run():
    mean,P,Q,training=learn();prior=(mean,P,Q)
    validation={};chosen={}
    for mode in MODES:
        candidates=[]
        for threshold in GRID:
            rows=evaluate(VAL,["shared","abrupt"],mode,prior,threshold)
            candidates.append({"threshold":threshold,**stats(rows)})
        eligible=[x for x in candidates if x["first_success"]/x["tasks"]>=MIN_RELIABILITY]
        best=min(eligible,key=lambda x:(x["total_pulses"],-x["first_success"],x["threshold"])) if eligible else min(candidates,key=lambda x:(-x["first_success"],x["total_pulses"],x["threshold"]))
        validation[mode]=candidates;chosen[mode]={"threshold":best["threshold"],"validation_met_target":bool(eligible)}
    rows=[]
    for mode in ["fresh","residual","global","task-budget",*MODES]:
        threshold=chosen.get(mode,{}).get("threshold",.006)
        rows.extend(evaluate(TEST,FAMILIES,mode,prior,threshold))
    summary={}
    for mode in ["fresh","residual","global","task-budget",*MODES]:
        for f in ["all",*FAMILIES]:
            summary[mode+"/"+f]=stats([r for r in rows if r["mode"]==mode and (f=="all" or r["family"]==f)])
    # No claim of statistical noninferiority: threshold eligibility is descriptive.
    assert len(rows)==len(TEST)*3*8*EPOCHS
    return {"training":training,"validation":validation,"chosen":chosen,"validation_total_pulses":sum(x["total_pulses"] for a in validation.values() for x in a),"validation_seeds":VAL,"test_seeds":TEST,"summary":summary,"rows":rows}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="threshold.json");args=a.parse_args()
    r=run();Path(args.output).write_text(json.dumps(r,indent=2))
    print("THRESHOLD_RESULTS "+json.dumps({k:v for k,v in r.items() if k!="rows"}),flush=True)
    for row in r["rows"]:print("THRESHOLD_TRIAL "+json.dumps(row),flush=True)
