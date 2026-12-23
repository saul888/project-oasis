"""Development seeds only. Do not change based on test results."""
import json,statistics,math,time
from planner import *
from dataclasses import asdict
rows=[]
for i in range(64):
    vals=[]
    for hazard in (0.,.12):
        m=generate(151000+i,hazard=hazard)
        d={p:solve(m,p) for p in METHODS}
        rows.append(dict(seed=151000+i,map=asdict(m),results=d))
        vals.append(d["static_recovery"]["success"]-d["exact"]["success"])
    if (i+1)%16==0:print("Development maps",i+1,flush=True)
diff=[sum(rows[j+k]['results']['static_recovery']['success']-rows[j+k]['results']['exact']['success'] for k in (0,1))/2 for j in range(0,len(rows),2)]
sd=statistics.stdev(diff)
# Sample for 95% CI half-width <=0.5 pp, bounded for CPU feasibility.
n=min(512,max(128,math.ceil((1.96*sd/.005)**2)))
summary=dict(development_clusters=64,mean_difference_pp=100*statistics.mean(diff),sd_pp=100*sd,
             planned_n=n,target_half_width_pp=.5,uncapped_n=math.ceil((1.96*sd/.005)**2),
             max_n=512,seed_range=[151000,151063],
             mean_seconds={p:statistics.mean(x['results'][p]['seconds'] for x in rows) for p in METHODS})
with open('development.json','w') as f:json.dump(dict(summary=summary,rows=rows),f,indent=2)
print(json.dumps(summary,indent=2))
