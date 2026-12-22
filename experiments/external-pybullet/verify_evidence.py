"""Verify archived raw results against CI summary counts; no simulator required."""
import json,math
from pathlib import Path
from paired_analysis import run
ROOT=Path("docs/oasis/results")
EXPECTED={"030":144,"031":64,"032":24,"033-single":144,"033-composed":64,"034":36}
for exp,count in EXPECTED.items():
    d=json.loads((ROOT/("experiment-"+exp+".json")).read_text())
    rows=d["rows"]
    assert len(rows)==count,(exp,len(rows))
    assert d["sourceCommit"] and d["run"] and d["job"]
    keys=[(r["seed"],r.get("case",0),r.get("epoch",0),r["family"],r["mode"]) for r in rows]
    assert len(set(keys))==len(keys),exp
    for group,metrics in d["summary"].items():
        mode,_,family=group.partition("/")
        matched=[r for r in rows if r["mode"]==mode and (not family or family=="all" or r["family"]==family)]
        for k,v in metrics.items():
            if k in ("trials","subgoals"):assert len(matched)==v,(exp,group,k)
            elif k=="false_observed_success":assert sum(r["observed_success"] and not r["success"] for r in matched)==v
            elif k=="false_observed_failure":assert sum(r["success"] and not r["observed_success"] for r in matched)==v
            elif k=="whole_sequences_success":
                groups={(r["seed"],r["case"]) for r in matched}
                assert sum(all(r["success"] for r in matched if (r["seed"],r["case"])==g) for g in groups)==v
            elif k=="sequences":assert len({(r["seed"],r["case"]) for r in matched})==v
            elif matched and all(k in r for r in matched):assert math.isclose(sum(r[k] for r in matched),v,rel_tol=1e-9,abs_tol=1e-7),(exp,group,k)
    print("PASS",exp,count)
result=run(ROOT)
assert set(result)==set(EXPECTED)
Path("paired-embodied-analysis.json").write_text(json.dumps(result,indent=2))
print("PASS",sum(EXPECTED.values()),"raw trial rows and matched cluster analysis")
