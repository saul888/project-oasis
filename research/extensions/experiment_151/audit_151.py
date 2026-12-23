"""Recompute primary results from raw records and validate freeze and map IDs."""
import json,hashlib,statistics,math
from pathlib import Path
from planner import METHODS
from run_151 import summarise,boot,check_freeze
check_freeze()
r=json.loads(Path('RESULTS.json').read_text())
dev=json.loads(Path('development.json').read_text())
raw=json.loads(Path('primary_raw.json').read_text())
assert len(raw)==r['primary_independent_seed_clusters']==dev['summary']['planned_n']
assert [c[0]['seed'] for c in raw]==list(range(1511000,1511000+len(raw)))
for c in raw:
    assert len(c)==2 and c[0]['seed']==c[1]['seed']
    assert [row['map']['hazard'] for row in c]==[0.,.12]
    assert {k:v for k,v in c[0]['map'].items() if k!='hazard'}=={k:v for k,v in c[1]['map'].items() if k!='hazard'}
    for row in c:
        for p in METHODS:
            z=row['results'][p]
            assert 0<=z['success']<=row['results']['exact']['success']+1e-9
            assert len(z['timings'])==5 and z['seconds']==statistics.median(z['timings'])
assert summarise(raw,151777)==r['primary']
s=r['primary']['static_recovery']
assert r['primary_gates']==dict(success_noninferiority=s['difference_ci95_pp'][0]>-1,
                                 planning_cost_ratio=s['median_time_ratio_ci95'][1]<.5)
stress=json.loads(Path('stress_raw.json').read_text())
mismatch=json.loads(Path('mismatch_raw.json').read_text())
sets=[{c[0]['seed'] for c in raw}, {x['seed'] for x in dev['rows']}, {x['seed'] for x in mismatch}]
for v in stress.values(): sets.append({c[0]['seed'] for c in v})
assert sum(map(len,sets))==len(set.union(*sets))
diff=[100*statistics.mean(row['results']['static_recovery']['success']-row['results']['first']['success'] for row in c) for c in raw]
post=dict(status='posthoc_descriptive_comparator_audit',static_minus_first_pp=statistics.mean(diff),
          static_minus_first_ci95_pp=boot(diff,'mean',151778),
          median_static_first_time_ratio=statistics.median(sum(row['results']['static_recovery']['seconds'] for row in c)/sum(row['results']['first']['seconds'] for row in c) for c in raw),
          exact_certain_success_scenarios=sum(row['results']['exact']['success']>1-1e-10 for c in raw for row in c),
          exact_static_equal_map_clusters=sum(abs(statistics.mean(row['results']['exact']['success']-row['results']['static_recovery']['success'] for row in c))<1e-10 for c in raw),
          independent_seed_sets_disjoint=True,primary_recomputed=True)
Path('posthoc_audit.json').write_text(json.dumps(post,indent=2))
print(json.dumps(post,indent=2))
