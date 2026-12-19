"""Independent audit for 062: saved simulator evidence, not live controller logic."""
import argparse
import base64
import collections
import gzip
import hashlib
import itertools
import json
import math
import statistics
from pathlib import Path

AGREE=.012
MODES=('legacy','single-refresh','full-three','adaptive-two-three')
FAMILIES=('static','source-twice','goal-late','goal-late-noisy','combined-late')


def load_results(path):
    data=json.loads(Path(path).read_text())
    if 'rows' in data:return data
    rows=[]
    for name in data['evidence_files']:
        encoded=(Path(path).parent/name).read_text()
        raw=gzip.decompress(base64.b64decode(encoded))
        if 'evidence_sha256' in data:
            assert hashlib.sha256(raw).hexdigest()==data['evidence_sha256'][name]
        rows.extend(json.loads(raw))
    return {**data,'rows':rows}


def audit(data):
    rows=data['rows'];seeds=data['seeds'];families=data['families'];modes=data['modes']
    assert len(rows)==len(seeds)*len(families)*len(modes)
    keyed={(r['seed'],r['family'],r['mode']):r for r in rows}
    assert set(keyed)==set(itertools.product(seeds,families,modes)) and len(keyed)==len(rows)
    for s,f in itertools.product(seeds,families):
        assert all(keyed[s,f,m]['config']==keyed[s,f,modes[0]]['config'] for m in modes)
    groups=collections.defaultdict(list)
    for r in rows:
        tr=r['trace'];cfg=r['config'];final=r['final_xyz']
        assert r['success']==(math.dist(final[:2],r['goal'])<.065 and .005<final[2]<.065)
        assert r['rendered_images']==2*r['frames']
        sense=[t for t in tr if t['type']=='sense'];moves=[t for t in tr if t['type']=='move']
        assert len(sense)==r['frames'] and len(moves)==r['moves']
        assert [t['frame'] for t in sense]==list(range(1,r['frames']+1))
        assert all(a['step']<=b['step'] for a,b in zip(tr,tr[1:]))
        assert len([x for x in tr if x['type']=='fingers'])==r['finger_commands']
        assert len([x for x in tr if x['type']=='tactile'])==r['tactile_reads']
        source=[e for e in r['perturbations'] if e['name']=='source-shift'];goal=[e for e in r['perturbations'] if e['name']=='goal-shift']
        assert len(source)<=(2 if r['family'] in ('source-twice','combined-late') else 0)
        assert len(goal)<=(1 if r['family'] in ('goal-late','goal-late-noisy','combined-late') else 0)
        assert r['events']==[e['name'] for e in r['perturbations']]
        assert all(any(t['step']==e['step'] for t in moves) for e in r['perturbations'])
        assert all(e['new']==cfg['source_positions'][i] for i,e in enumerate(source))
        assert not goal or goal[0]['new']==cfg['new_goal']
        assert r['goal']==(cfg['new_goal'] if goal else cfg['goal'])
        post=[t for t in sense if t['slot'] is not None];assert [t['slot'] for t in post]==list(range(len(post)))
        outliers=[t for t in sense if t['injected']]
        assert len(outliers)==int(bool(post and 'goal' in post[0]['raw'] and r['family'] in ('goal-late-noisy','combined-late')))
        for t in sense:
            expected=json.loads(json.dumps(t['raw']))
            if t['injected']:
                assert t['slot']==0
                for i,d in enumerate(cfg['noise_shift']):expected['goal']['xyz'][i]+=d
            assert expected==t['reported']
        gh=groups[r['mode']];entry=dict(seed=r['seed'],family=r['family'],success=r['success'],first_attempt=r['first_attempt'],frames=r['frames'],images=r['rendered_images'],moves=r['moves'],retries=r['retries'],drops=r['drops'],releases=len(r['releases']),off_goal_releases=sum(math.dist(x['xyz'][:2],x['goal'])>=.065 for x in r['releases']),elapsed_ms=r['elapsed_ms'],faults=len(outliers),sources=len(source),goals=len(goal),checks=0,three_checks=0,rejected_checks=0,accepted_geometry_checks=0,accepted_error_above_20mm=0,accepted_errors=[],raw_errors=[],bound_checks=0,source_complete=len(source)==(2 if r['family'] in ('source-twice','combined-late') else 0),goal_complete=len(goal)==(1 if r['family'] in ('goal-late','goal-late-noisy','combined-late') else 0))
        for t in sense:
            for name,truth in t['truth'].items():
                if name in t['raw']:entry['raw_errors'].append(math.dist(t['raw'][name]['xyz'][:2],truth[:2]))
        if r['mode']!='legacy':
            checks=r['checks_trace'];entry['checks']=len(checks);entry['three_checks']=sum(c['reads']==3 for c in checks);entry['rejected_checks']=sum(not c['accepted'] for c in checks)
            assert r['checks']==len(checks) and r['failed_checks']==entry['rejected_checks']
            assert 0<=r['frames']-sum(c['reads'] for c in checks)<=3  # single-frame terminal scene checks
            if r['mode']=='single-refresh':assert all(c['reads']==1 for c in checks)
            if r['mode']=='full-three':assert all(c['reads']==3 for c in checks)
            if r['mode']=='adaptive-two-three':assert all(c['reads'] in (2,3) for c in checks)
            # Each redundant group is a contiguous run of sense commands, separated by motion;
            # isolated one-frame postcondition scenes are excluded. Reconstruct pair/median rule.
            if r['mode']!='single-refresh':
                batches=[list(g) for k,g in itertools.groupby(tr,key=lambda t:t['type']=='sense') if k]
                batches=[b for b in batches if len(b)>1]
                assert len(batches)==len(checks),(r['seed'],r['family'],r['mode'])
                for c,b in zip(checks,batches):
                    assert len(b)==c['reads'] and len({t['step'] for t in b})==1
                    name=c['name'];xs=[t['reported'].get(name) for t in b];truth=b[0]['truth'][name][:2]
                    assert all(t['truth'][name][:2]==truth for t in b)
                    pairs=[(i,j) for i,j in itertools.combinations(range(len(xs)),2) if xs[i] is not None and xs[j] is not None and math.dist(xs[i]['xyz'][:2],xs[j]['xyz'][:2])<=AGREE]
                    if r['mode']=='adaptive-two-three':assert (c['reads']==2)==bool(pairs and pairs[0]==(0,1))
                    assert c['accepted']==bool(pairs)
                    if not pairs:assert c['xy'] is None;continue
                    i,j=pairs[0];assert c['agreement']==[i,j]
                    median=len(xs)==3 and all(x is not None for x in xs)
                    expected=[statistics.median([x['xyz'][a] for x in xs]) if median else (xs[i]['xyz'][a]+xs[j]['xyz'][a])/2 for a in range(2)]
                    assert all(math.isclose(a,b,abs_tol=1e-12) for a,b in zip(expected,c['xy']))
                    err=math.dist(expected,truth);entry['accepted_geometry_checks']+=1;entry['accepted_errors'].append(err);entry['accepted_error_above_20mm']+=err>.020
                    faults=[t['injected'] and name=='goal' for t in b];assert sum(faults)<=1
                    honest=[math.dist(x['xyz'][:2],truth) for x,bad in zip(xs,faults) if x is not None and not bad]
                    if honest:
                        eps=max(honest);bound=math.sqrt(2)*eps if median else eps+AGREE/2
                        assert err<=bound+1e-12;entry['bound_checks']+=1
        gh.append(entry)
    summary={}
    for mode,rs in groups.items():
        sums=('success','first_attempt','frames','images','moves','retries','drops','releases','off_goal_releases','faults','sources','goals','checks','three_checks','rejected_checks','accepted_geometry_checks','accepted_error_above_20mm','bound_checks','elapsed_ms','source_complete','goal_complete')
        summary[mode]=dict(trials=len(rs),**{k:sum(r[k] for r in rs) for k in sums})
        for key in ('success','first_attempt','frames','moves','retries','drops','elapsed_ms'):
            assert math.isclose(summary[mode][key],data['summary'][mode][key],abs_tol=1e-8,rel_tol=1e-10)
        for src in ('raw_errors','accepted_errors'):
            v=sorted(x for r in rs for x in r[src]);summary[mode][src]=dict(n=len(v),median_mm=1000*statistics.median(v) if v else None,p95_mm=1000*v[math.ceil(.95*len(v))-1] if v else None,max_mm=1000*v[-1] if v else None)
        summary[mode]['families']={f: {k:sum(r[k] for r in rs if r['family']==f) for k in ('success','first_attempt','frames','moves','off_goal_releases','faults','source_complete','goal_complete')} for f in families}
    paired={};cand='adaptive-two-three'
    if cand in groups:
        ref={(r['seed'],r['family']):r for r in groups[cand]}
        for m,rs in groups.items():
            if m==cand:continue
            paired[m]={}
            for metric,reduce in [('success',False),('first_attempt',False),('frames',True),('moves',True),('off_goal_releases',True)]:
                diffs=[(r[metric]-ref[r['seed'],r['family']][metric])*(1 if reduce else -1) for r in rs]
                paired[m][metric]=dict(better=sum(x>0 for x in diffs),equal=sum(x==0 for x in diffs),worse=sum(x<0 for x in diffs),aggregate_delta=sum(diffs))
    return dict(rows=len(rows),summary=summary,paired=paired)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result');p.add_argument('--output');a=p.parse_args();result=audit(load_results(a.result));s=json.dumps(result,indent=2)+'\n'
    if a.output:Path(a.output).write_text(s)
    else:print(s)
