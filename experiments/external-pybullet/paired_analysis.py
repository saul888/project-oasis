"""Paired development evidence analysis; resample entire seed clusters, not individual tasks."""
import argparse,json,random,statistics
from pathlib import Path

def analyze(rows,baseline,method,metrics,replicates=5000):
    def key(r):return (r["seed"],r.get("case",0),r.get("epoch",0),r["family"])
    def index(mode):
        out={}
        for r in rows:
            if r["mode"]!=mode:continue
            k=key(r)
            if k in out:raise ValueError("duplicate paired key: "+str(k))
            out[k]=r
        return out
    a,b=index(baseline),index(method)
    if not a or a.keys()!=b.keys():raise ValueError("missing paired rows")
    clusters={}
    for k in sorted(a):clusters.setdefault(k[0],[]).append(k)
    seeds=sorted(clusters)
    rng=random.Random(20261214)
    # Same bootstrap draws for all metrics.
    draws=[[rng.choice(seeds) for _ in seeds] for _ in range(replicates)]
    result={}
    for metric in metrics:
        if not all(metric in a[k] and metric in b[k] for k in a):continue
        delta={k:float(b[k][metric])-float(a[k][metric]) for k in a}
        mean=statistics.mean(delta.values())
        totals={s:sum(delta[k] for k in clusters[s]) for s in seeds}
        v=sorted(sum(totals[s] for s in d)/sum(len(clusters[s]) for s in d) for d in draws)
        result[metric]={"difference_per_task":mean,"descriptive_bootstrap_95":[v[int(.025*(len(v)-1))],v[int(.975*(len(v)-1))]],
            "baseline_total":sum(a[k][metric] for k in a),"method_total":sum(b[k][metric] for k in a)}
    return {"baseline":baseline,"method":method,"pairs":len(a),"seed_clusters":len(seeds),"metrics":result,
        "warning":"Small public development sample; descriptive paired resampling only. Not a confirmatory CI or evidence of noninferiority."}

def run(root):
    root=Path(root);result={}
    configs=[("030","unified",["fresh","fixed-high","periodic","residual","unified-no-memory"]),
             ("031","unified",["fresh","fixed-high","residual"]),
             ("032","shadow",["clearance"]),
             ("033-single","unified",["fresh","fixed-high","periodic","residual","staged-fresh"]),
             ("033-composed","unified",["fresh","residual","staged-fresh"]),
             ("034","joint-shadow",["clearance","shadow"])]
    for exp,method,baselines in configs:
        path=root/("experiment-"+exp+".json")
        if not path.exists():continue
        rows=json.loads(path.read_text())["rows"]
        metrics=["success","first_attempt","moves","frames","steps","finger_commands","tactile_reads","force_sum","retries","replans","obstacle_contact_steps","object_obstacle_steps","elapsed_ms"]
        if exp.startswith("033") or exp=="034":metrics+=["drops","staged_checks","other_object_displaced"]
        result[exp]=[analyze(rows,b,method,metrics) for b in baselines]
    return result

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--results",default="docs/oasis/results");a.add_argument("--output",default="paired-embodied-analysis.json")
    args=a.parse_args();r=run(args.results);Path(args.output).write_text(json.dumps(r,indent=2))
    print(json.dumps({k:[{"baseline":x["baseline"],"pairs":x["pairs"],"clusters":x["seed_clusters"],"success":x["metrics"].get("success")} for x in v] for k,v in r.items()},indent=2))
