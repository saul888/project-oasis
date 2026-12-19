"""Independent aggregate and trace audit of 063. Does not import the simulator/estimator."""
import argparse,collections,itertools,json,math,statistics
from pathlib import Path

H={'red':.031,'magenta':.030};QUALITY=.015;THRESH=.020


def bounds(views,color):
    obs=[v[color] for v in views if color in v]
    if not obs:return None
    lo=[max(v['high'][i] for v in obs)-H[color] for i in range(2)]
    hi=[min(v['low'][i] for v in obs)+H[color] for i in range(2)]
    if any(a>b for a,b in zip(lo,hi)):return None
    return dict(lo=lo,hi=hi,xy=[(a+b)/2 for a,b in zip(lo,hi)],radius=math.hypot(*[(b-a)/2 for a,b in zip(lo,hi)]))


def same(x,y):return all(math.isclose(a,b,abs_tol=1e-12) for a,b in zip(x,y))


def validate_box(actual,expected):
    assert (actual is None)==(expected is None)
    if actual is not None:
        assert same(actual['lo'],expected['lo']) and same(actual['hi'],expected['hi']) and same(actual['xyz'][:2],expected['xy'])
        assert math.isclose(actual['radius'],expected['radius'],abs_tol=1e-12)


def quality(box,truth):return box is not None and all(a-1e-10<=v<=b+1e-10 for a,v,b in zip(box['lo'],truth[:2],box['hi']))


def verdict(a,b):
    if a is None or b is None:return 'ambiguous'
    low=math.sqrt(sum(max(0,a['lo'][i]-b['hi'][i],b['lo'][i]-a['hi'][i])**2 for i in range(2)))
    high=math.sqrt(sum(max(abs(a['lo'][i]-b['hi'][i]),abs(b['lo'][i]-a['hi'][i]))**2 for i in range(2)))
    return 'moved' if low>THRESH else 'not-large' if high<=THRESH else 'ambiguous'


def gate(box,command):
    if box is None:return None
    return max(math.dist(command,[x,y]) for x in (box['lo'][0],box['hi'][0]) for y in (box['lo'][1],box['hi'][1]))


def distribution(xs):
    if not xs:return dict(n=0)
    z=sorted(xs);return dict(n=len(z),median_mm=1000*statistics.median(z),p95_mm=1000*z[math.ceil(.95*len(z))-1],max_mm=1000*z[-1])


def audit_probe(data):
    rows=data['rows'];ordered=['park','approach','relocate','reapproach','small-shift','park-again','relocate-back','approach-again','stress-covered','stress-covered-shift','stress-uncovered']
    assert len(rows)==len(data['seeds'])*len(ordered)
    errors=collections.defaultdict(list);coverage=collections.Counter();count=collections.Counter();images=collections.Counter();decision=collections.defaultdict(collections.Counter);by_scope=collections.defaultdict(collections.Counter);selected_counts=collections.Counter();prev=None
    for seed,group in itertools.groupby(rows,key=lambda r:r['seed']):
        group=list(group);assert [r['phase'] for r in group]==ordered;prev=None
        for r in group:
            color=r['color'];v=r['views'];truth=r['truth'];assert len(v)==4
            options=[a[color] for a in v[:2] if color in a];p=max(options,key=lambda q:q['pixels'])['xyz'][:2] if options else None
            assert (p is None)==(r['legacy'] is None) and (p is None or same(p,r['legacy']))
            two=bounds(v[:2],color);four=bounds(v,color);n=4
            for j in (2,3,4):
                b=bounds(v[:j],color)
                if b is not None and b['radius']<=QUALITY and (prev is None or prev['adaptive'] is None or verdict(prev['adaptive'],b)!='ambiguous'):n=j;break
            act=bounds(v[:n],color)
            for m,box in [('two',two),('four',four),('adaptive',act)]:validate_box(r[m],box)
            assert r['adaptive_images']==n;selected_counts[n]+=1
            candidates={'legacy-point':p,'two-point':None if two is None else two['xy'],'four-point':None if four is None else four['xy'],'adaptive-point':None if act is None else act['xy'],'two-interval':two,'four-interval':four,'adaptive-interval':act}
            for m,obj in candidates.items():
                images[m]+=n if m.startswith('adaptive') else 4 if m.startswith('four') else 2
                if obj is None:continue
                count[m]+=1
                xy=obj['xy'] if m.endswith('interval') else obj
                errors[m].append(math.dist(xy,truth[:2]))
                if m.endswith('interval'):coverage[m]+=quality(obj,truth)
            current=dict(candidates=candidates,truth=truth,adaptive=act)
            if prev is not None:
                actual=math.dist(truth[:2],prev['truth'][:2])>THRESH
                scope='occlusion-stress' if r['phase'].startswith('stress') else 'ordinary'
                for m,b in candidates.items():
                    a=prev['candidates'][m]
                    answer=verdict(a,b) if m.endswith('interval') else 'ambiguous' if a is None or b is None else 'moved' if math.dist(a,b)>THRESH else 'not-large'
                    if m=='adaptive-interval':assert (r['adaptive_change'] or 'ambiguous')==answer
                    metric='ambiguous' if answer=='ambiguous' else 'correct' if (answer=='moved')==actual else 'false-move' if answer=='moved' else 'missed-move'
                    decision[m][metric]+=1;by_scope[(m,scope)][metric]+=1
                    decision[m]['actual_large']+=actual
            prev=current
    return dict(poses=len(rows),transitions=len(rows)-len(data['seeds']),selected_images=dict(selected_counts),summary={m:dict(visible=count[m],images=images[m],center_error=distribution(errors[m]),**({'truth_in_support':coverage[m]} if m.endswith('interval') else {}),decisions=dict(decision[m]),ordinary=dict(by_scope[m,'ordinary']),occlusion_stress=dict(by_scope[m,'occlusion-stress'])) for m in images})


def audit_tasks(data):
    rows=data['rows'];seeds=data['seeds'];families=data['families'];modes=data['modes'];by_key={(r['seed'],r['family'],r['mode']):r for r in rows}
    assert len(rows)==len(by_key)==len(seeds)*len(families)*len(modes)
    assert set(by_key)==set(itertools.product(seeds,families,modes))
    summary=collections.defaultdict(collections.Counter);errors=collections.defaultdict(list);reasons=collections.defaultdict(collections.Counter);by_family=collections.defaultdict(collections.Counter)
    for r in rows:
        m=r['mode'];a=summary[m];cfg=r['config'];tr=r['trace'];truth=r['final_xyz'];senses=[t for t in tr if t['type']=='sense'];assert len(senses)==r['frames']
        assert r['success']==(math.dist(truth[:2],r['goal'])<.065 and .005<truth[2]<.065)
        assert r['moves']==sum(t['type']=='move' for t in tr)
        assert r['rendered_images']==sum(t.get('rendered_images',2) for t in senses)
        assert cfg==by_key[r['seed'],r['family'],modes[0]]['config']
        a['trials']+=1
        for k in ('success','first_attempt','frames','rendered_images','moves','retries','replans','drops','elapsed_ms'):a[k]+=r[k]
        a['false_success']+=r['observed_success'] and not r['success'];a['goal_shifts']+=sum(e['name']=='goal-shift' for e in r['perturbations']);a['source_shifts']+=sum(e['name']=='source-shift' for e in r['perturbations']);a['injected_reports']+=sum(t['injected'] for t in senses);a['off_goal_releases']+=sum(math.dist(q['xyz'][:2],q['goal'])>=.065 for q in r['releases'])
        by_family[m,r['family']]['success']+=r['success'];by_family[m,r['family']]['first_attempt']+=r['first_attempt']
        if not r['success']:reasons[m][r['reason']]+=1
        # Post-hoc matched comparison: reconstruct 062's redundant source groups.
        # Same apparent-shift threshold as the new mode; truth is evaluator-only.
        if m=='adaptive-062':
            batches=[list(g) for k,g in itertools.groupby(tr,key=lambda t:t['type']=='sense') if k];batches=[b for b in batches if len(b)>1]
            assert len(batches)==len(r['checks_trace']);prev=None;trial_shifts=0
            for c,b in zip(r['checks_trace'],batches):
                if c['name']!=cfg['color'] or not c['accepted']:continue
                actual=b[0]['truth'][c['name']][:2];a['source_estimates']+=1;errors[m].append(math.dist(c['xy'],actual))
                if prev is not None and c['phase']=='source-commit':
                    a['source_comparisons']+=1;shift=math.dist(c['xy'],prev[0])>.020 and math.dist(actual,prev[1])<.002;a['apparent_static_shifts']+=shift;trial_shifts+=shift
                prev=(c['xy'],actual)
            a['trials_with_apparent_shifts']+=trial_shifts>0
        if not m.startswith('extent'):continue
        source_senses=[t for t in senses if t['source_query']];source_checks=[c for c in r['checks_trace'] if c['name']==cfg['color']];assert len(source_senses)==len(source_checks)
        prev=None
        for t,c in zip(source_senses,source_checks):
            views=t['views'];color=cfg['color'];b=bounds(views,color);validate_box(t['geometry'],b);n=len(views);assert n==t['rendered_images'] and n-2==t['extra_views'];a['extra_views']+=n-2
            assert t['source_query'] and not t['closed']
            if m=='extent-two':assert n==2
            else:
                # Check every revealed prefix: no acquisition after a sufficient one.
                for j in range(2,n+1):
                    v=bounds(views[:j],color);cmd=t['command'];q=gate(v,cmd) if cmd is not None else None
                    need=v is None or v['radius']>QUALITY or (cmd is not None and q>THRESH and verdict(t['previous_box'],v)=='ambiguous')
                    if j<n:assert need
                    elif j<4:assert not need
            usable=b is not None and b['radius']<=QUALITY;assert c['accepted']==usable
            if not usable:a['source_abstentions']+=1;continue
            a['source_estimates']+=1;actual=t['truth'][color][:2];inside=quality(b,actual);a['source_truth_in_box']+=inside;errors[m].append(math.dist(b['xy'],actual));validate_box(c['box'],b)
            assert same(c['xy'],b['xy'])
            if prev is not None and c['phase']=='source-commit':
                a['source_comparisons']+=1;a['apparent_static_shifts']+=math.dist(c['xy'],prev[0])>.020 and math.dist(actual,prev[1])<.002
            prev=(c['xy'],actual)
            if c['command'] is not None:
                q=gate(b,c['command']);assert math.isclose(q,c['command_bound'],abs_tol=1e-12);assert c['action_certified']==(q<=THRESH)
                if c['action_certified']:
                    a['certified_commands']+=1;a['certified_commands_outside_20mm']+=math.dist(c['command'],actual)>THRESH+1e-10
        assert a['certified_commands']>=r['certified_source_commands'] # cumulative sanity; per-row check below
        assert sum(c.get('action_certified',False) for c in source_checks)==r['certified_source_commands']
    for m in modes:
        summary[m]['source_error']=distribution(errors[m]);summary[m]['failures']=dict(reasons[m]);summary[m]['families']={f:dict(by_family[m,f]) for f in families}
    return dict(rows=len(rows),summary={m:dict(v) for m,v in summary.items()},paired={m:{'success_better':sum(by_key[s,f,'extent-adaptive']['success']>by_key[s,f,m]['success'] for s,f in itertools.product(seeds,families)),'success_worse':sum(by_key[s,f,'extent-adaptive']['success']<by_key[s,f,m]['success'] for s,f in itertools.product(seeds,families))} for m in modes if m!='extent-adaptive'} if 'extent-adaptive' in modes else {})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result');p.add_argument('--probe',action='store_true');p.add_argument('--output');a=p.parse_args();data=json.loads(Path(a.result).read_text());res=audit_probe(data) if a.probe else audit_tasks(data);s=json.dumps(res,indent=2)+'\n'
    if a.output:Path(a.output).write_text(s)
    else:print(s)
