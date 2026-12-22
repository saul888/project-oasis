"""Independent set-based replay. Truth used only by evaluator, never controller."""
import argparse, collections, itertools, json, math
from pathlib import Path
import numpy as np
from diameter_task_audit import G,D,MOVE,TOL,bbox,fits
from group_witness_audit import drift
from reference_witness_audit import reference,verify_bound,orders

LOW=(.16,-.42);N=(70,92);STEP=.01;TILE=8
PHASES=('carry','arrival','pre-unload','withdraw','final')
GOOD=('clean','small','source-shift','common-pos','oversize','wide','too-wide','common-bad0','common-drop0','clutter','all-missing')
PAIRS=list(itertools.combinations(range(3),2))
def oracle(clear,single=False):
    # Enumerate which whole groups could be honest. Each remaining coordinate
    # admits an un-cleared neighbor; a group must admit a nonempty 2-D target.
    poss=[[{i for i in range(n) if any(j not in clear[b][a] for j in range(max(0,i-1),min(n,i+2)))} for a,n in enumerate(N)] for b in range(3)]
    groups=[(0,)] if single else PAIRS
    candidates=[];branches=[]
    for g in groups:
        axes=[set.intersection(*(poss[b][a] for b in g)) for a in (0,1)]
        ok=bool(all(axes));branches.append(dict(keep=list(g),feasible=ok))
        if ok:candidates.append(axes)
    union=[set.union(set(),*(v[a] for v in candidates)) for a in (0,1)]
    box=None if not candidates else np.array([[LOW[a]+STEP*min(union[a]) for a in (0,1)],[LOW[a]+STEP*(max(union[a])+1) for a in (0,1)]])
    return poss,union,branches,box
def order(hint,single):
    z=[(b,a,k,LOW[a]+STEP*(k*TILE+min(N[a],(k+1)*TILE))/2) for b in ((0,) if single else range(3)) for a,n in enumerate(N) for k in range(math.ceil(n/TILE))]
    return sorted(z,key=lambda i:(-abs(i[3]-hint[i[1]]),*i[:3]))
def rank(z,poss,union,a):
    b,ax,k,mid=z;hint=a['hint'];pad=a['pad']
    if a['purpose']=='translate':
        lo=hint[ax]-.105;hi=hint[ax]+.105
    else:lo=G[0,ax]+pad;hi=G[1,ax]-pad
    v=union[ax]&poss[b][ax]&set(range(max(0,k*TILE-1),min(N[ax],(k+1)*TILE+1)))
    u={i for i in v if not lo<=LOW[ax]+STEP*(i+.5)<=hi}
    return (-sum(sum(i in poss[j][ax] for j in range(3))==2 for i in u),-len(u),-len(v),-abs(mid-hint[ax]),b,ax,k)
def actual_cells(truth):
    domain=np.array([LOW,[LOW[a]+N[a]*STEP for a in range(2)]])
    inside=fits(truth,domain)
    cells=[{i for i in range(n) if LOW[a]+STEP*(i+1)>truth[0,a]+1e-10 and LOW[a]+STEP*i<truth[1,a]-1e-10} for a,n in enumerate(N)]
    return inside,cells
def decision(h,box,a):
    rg=None if box is None else np.array([G[0]+MOVE-box[0],G[1]-MOVE-box[1]])
    if rg is not None and np.any(rg[0]>=rg[1]-1e-10):rg=None
    ok=bool(a['gate'] and (rg is not None if a['purpose']=='translate' else box is not None and fits(box+np.array([[-a['pad']],[a['pad']]]),G)))
    assert h['certified']==ok and h['translation']['certified']==(rg is not None)
    if rg is not None:
        assert np.allclose(h['translation']['range'],rg,atol=TOL) and np.allclose(h['translation']['command'],rg.mean(0),atol=TOL)
    return ok
def replay(data):
    score=collections.defaultdict(collections.Counter);checks=collections.Counter();errors=[];sources={};drifts=collections.defaultdict(list)
    for r in data['rows']:
        s,f,m=r['seed'],r['family'],r['mode'];t=r['trace'];q=collections.Counter(n=1);groups=['all',f,'intended' if f in GOOD else 'controls']
        checks['trials']+=1
        for k in ('actual_success','verified','release_authorized','withdrawal_authorized','lifted','images','ref_queries','ref_rays','enclosure_queries','enclosure_rays','enclosure_blocked','drops'):q[k]=int(r[k])
        q['false_verified']=int(r['verified'] and not r['actual_success'])
        assert r['actual_goal_xy']==fits(bbox(r['final']),G)
        assert r['resting']==(abs(r['final']['extent'][0][2])<=.009 and np.linalg.norm(r['final']['velocity'])<.035)
        assert r['actual_success']==bool(r['actual_goal_xy'] and r['resting'])
        for event,field in [('look','images'),('reference-beam','ref_queries'),('enclosure-survey','enclosure_queries')]:assert sum(e['kind']==event for e in t)==r[field]
        assert sum(e['rays'] for e in t if e['kind']=='enclosure-survey')==r['enclosure_rays']
        assert sum(len(e['blocked_indices']) for e in t if e['kind']=='enclosure-survey')==r['enclosure_blocked']
        sources[s,f,m]=[(e['phase'],e['view'],e['raw']) for e in t if e['kind']=='look' and e['phase'].startswith('source')]
        events=[];anchor={};last=None;starts={};phasecount=0
        for e in t:
            typ=e['kind'];truth=bbox(e['truth'])
            if typ in ('contact-witness','pressure'):anchor[typ]=e
            if typ in ('reference-beam','enclosure-survey'):
                events.append(e);continue
            if typ in ('reference-acquisition','enclosure-acquisition'):
                a=e['record'];assert a['phase']==PHASES[phasecount];phasecount+=1
                ar=anchor['contact-witness' if a['air'] else 'pressure'];assert ar['reported']==a['anchor_record'] and ar['truth']['step']==e['truth']['step']
                p=ar['reported']['packet'];gate=bool(p is not None and (p['zmin']>.12 if a['air'] else ar['reported']['load']>=.12 and not ar['reported']['robot_contact']));assert gate==a['gate']
                assert a['packets']==[z['packet'] for z in events]
                assert all(z['truth']['step']==e['truth']['step'] and z['phase']==a['phase'] for z in events)
                assert len(a['history'])==len(events)+1
                inside,cells=actual_cells(truth);clear=[[set(),set()] for _ in range(3)];pack=[];bad=set();single=m=='negative-single'
                rem=order(a['hint'],single) if m!='positive-070' else orders(False,a['hint'])
                for i,h in enumerate(a['history']):
                    if i:
                        z=events[i-1];p=z['packet'];b,ax,k=p['bank'],p['axis'],p['tile']
                        if m=='positive-070':
                            w=p['interval'];pack.append(p)
                            if w is not None and (z['wrong_hits'] or w[0]<truth[0,ax]-.006-TOL or w[1]>truth[1,ax]+.006+TOL):bad.add(b)
                        else:
                            count=min(8,N[ax]-8*k)
                            levels=len(np.arange(.175+b*.004,.285,.012) if a['air'] else np.arange(.006+b*.004,.036,.012))
                            drop=f=='all-missing' or f=='common-drop0' and b==0
                            assert z['unavailable']==drop and z['rays']==(0 if drop else count*levels)
                            ix=z['blocked_indices'];assert sorted(set(ix))==ix and all(0<=v<z['rays'] for v in ix)
                            assert 0<=z['robot_hits']+z['other_hits']<=len(ix)
                            raw=None if drop else [not any(j//levels==n for j in ix) for n in range(count)]
                            assert raw==z['raw_clear']
                            rep=None if drop else [True if (f=='common-bad0' and b==0 or f=='two-falseclear' and b in (0,1) and ax==0 and not .465<=LOW[ax]+STEP*(k*8+n+.5)<=.515) else val for n,val in enumerate(raw)]
                            assert rep==p['clear']
                            if rep is not None:clear[b][ax].update(k*8+n for n,val in enumerate(rep) if val)
                            q['robot_hits']+=z['robot_hits'];q['other_hits']+=z['other_hits'];checks['binary_packets']+=1
                    if m=='positive-070':
                        state,axes,branches,box=reference(pack,False);verify_bound(h['bound'],state,axes,branches,box)
                        legal=bool(len(bad)<=1 and np.all(truth[1]-truth[0]<=D+TOL))
                        excluded=state=='inconsistent' or box is not None and not fits(truth,box)
                    else:
                        poss,union,branches,box=oracle(clear,single);state='bounded' if box is not None else 'inconsistent'
                        v=h['bound'];assert v['status']==state and v['branches']==branches and v['counts']==list(map(len,union))
                        assert (v['box'] is None)==(box is None)
                        if box is not None:assert np.allclose(v['box'],box,atol=TOL)
                        good=[b for b in range(3) if inside and all(cells[ax]<=poss[b][ax] for ax in (0,1))]
                        legal=0 in good if single else len(good)>=2
                        excluded=box is None or not fits(truth,box)
                        cell_excluded=not all(cells[ax]<=union[ax] for ax in (0,1)) or not inside
                        assert not (legal and cell_excluded)
                        assert h['old_size_upper_certified']==bool(box is not None and max(box[1]-box[0])<D+1e-10)
                    ok=decision(h,box,a)
                    checks['prefixes']+=1;checks['legal_prefixes']+=int(legal);checks['legal_exclusions']+=int(legal and excluded)
                    assert not (legal and excluded),(s,f,m,a['phase'],i)
                    if i<len(events):
                        if m!='negative-full':assert not ok and state!='inconsistent' and gate
                        z=min(rem,key=lambda z:rank(z,poss,union,a)) if m=='negative-selective' else rem[0]
                        assert list(z[:3])==a['sequence'][i],(s,f,m,a['phase'],i,z,a['sequence'][i]);rem.remove(z)
                    elif m=='negative-full':assert not rem
                    elif rem:assert ok or state=='inconsistent' or not gate
                assert all(a[k]==a['history'][-1][k] for k in ('bound','translation','certified'))
                q['acquisitions']+=1;q['legal_acquisitions']+=int(legal);q['invalid_acquisitions']+=int(not legal);q['certified']+=int(ok);q['certified_exclusion']+=int(ok and excluded);q['uncertified_exclusion']+=int(not ok and excluded);q['prior_violation']+=int(np.any(truth[1]-truth[0]>D+TOL))
                if m!='positive-070':q['size_prior_validated']+=int(a['old_size_upper_certified']);q['cell_exclusion']+=int(cell_excluded)
                if ok and excluded:errors.append(dict(seed=s,family=f,mode=m,stage=a['phase'],certified_exclusion=True,legal=legal))
                events=[];last=a
            if typ in ('transport-start','unload-start','withdraw-start'):
                assert last['certified'] and e['bound']==last['bound'];starts[typ.split('-')[0]]=e
                if typ=='transport-start':assert np.allclose(e['q'],last['translation']['command'],atol=TOL)
            if typ in ('transport-end','unload-end','withdraw-end'):
                k=typ.split('-')[0];start=starts.pop(k);pad=MOVE if k=='transport' else start['pad'];shift=start.get('q',[0,0]);d=drift(start['truth'],e['truth'],shift)
                pred=np.array(start['predicted']);assert fits(pred,G)
                vals=dict(goal_bad=not fits(truth,G),drift_bad=d>pad+TOL,prediction_bad=not fits(truth,pred),initial_exclusion=not fits(bbox(start['truth']),np.array(start['bound']['box'])))
                for g in groups:drifts[g,m,k].append(d*1000)
                q[k+'_endpoints']+=1
                for key,v in vals.items():q[k+'_'+key]+=int(v)
                if any(vals.values()):errors.append(dict(seed=s,family=f,mode=m,stage=k,drift_mm=d*1000,**vals))
        assert not events and not starts
        for g in groups:score[g,m].update(q)
    for s,f in itertools.product(data['seeds'],data['families']):
        v=[sources[s,f,m] for m in data['modes']]
        assert all(x==v[0] for x in v);checks['paired_sources']+=1
    return dict(checks=dict(checks),scores={g+'|'+m:dict(v) for (g,m),v in score.items()},drifts={'|'.join(k):dict(n=len(v),max_mm=max(v),mean_mm=sum(v)/len(v)) for k,v in drifts.items()},exceptions=errors)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    d=replay(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(d,indent=2)+'\n');print(d['checks'])
