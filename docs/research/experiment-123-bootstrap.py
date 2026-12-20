"""Paired scene bootstrap for complete matched blocks; no physical data included."""
import csv
import random
import sys
from collections import defaultdict
from statistics import mean

def contrasts(path, a, b, c, d, draws=10000, seed=123):
    cells=defaultdict(list)
    seen=set()
    with open(path,newline="") as f:
        for r in csv.DictReader(f):
            if not r["trial_id"] or r["trial_id"] in seen:
                raise ValueError("Missing or duplicate trial ID")
            seen.add(r["trial_id"])
            if r["first_success"] not in ("0","1") or r["final_success"] not in ("0","1"):
                raise ValueError("Invalid or missing outcome")
            if int(r["first_success"])>int(r["final_success"]):
                raise ValueError("Inconsistent outcome")
            if not r["scene_id"]:
                raise ValueError("Missing scene")
            cells[r["scene_id"],r["assigned_policy"],r["camera_condition"]].append(int(r["final_success"]))
    if a==b or c==d or draws<100:
        raise ValueError("Distinct policies and cameras and at least 100 draws required")
    scenes=sorted({s for s,p,k in cells if p in (a,b) and k in (c,d)})
    if len(scenes)<2:
        raise ValueError("At least two matched scenes required")
    vectors=[]
    for s in scenes:
        if not all((s,p,k) in cells for p in (a,b) for k in (c,d)):
            raise ValueError("Incomplete matched block: "+s)
        x=mean(cells[s,a,c])-mean(cells[s,b,c])
        y=mean(cells[s,a,d])-mean(cells[s,b,d])
        vectors.append((x,y,x-y))
    rng=random.Random(seed)
    samples=[[],[],[]]
    for _ in range(draws):
        block=rng.choices(vectors,k=len(vectors))
        for j in range(3):
            samples[j].append(mean(v[j] for v in block))
    result={}
    for j,name in enumerate(("camera_1","camera_2","interaction")):
        ordered=sorted(samples[j])
        result[name]=(mean(v[j] for v in vectors),ordered[int(.025*(draws-1))],ordered[int(.975*(draws-1))])
    return result

if __name__=="__main__":
    print(contrasts(*sys.argv[1:6]))
