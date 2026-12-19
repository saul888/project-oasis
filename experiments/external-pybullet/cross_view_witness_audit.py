"""Independent trace replay of dual-modality union model; ground truth is evaluation only."""
import argparse,collections,itertools,json,math
from pathlib import Path
import numpy as np
from diameter_task_audit import G,MOVE,TOL,bbox,fits
from group_witness_audit import drift
from enclosure_witness_audit import LOW,N,STEP,TILE,PHASES,oracle,order,rank,actual_cells,decision
GOOD=('clean','small','source-shift','common-pos','oversize','wide','too-wide','common-bad0','common-drop0','clutter','thin-wing','two-falseclear','all-missing','vertical-two-bad','thin-offset')
def base(f):return {'vertical-two-bad':'oversize','thin-crossfault':'thin-wing','needle':'thin-wing','thin-offset':'thin-wing'}.get(f,f)
def check_local(b,r):
    poss,union,branches,box=r
    assert b['status']==('bounded' if box is not None else 'inconsistent')
    assert b['branches']==branches and b['counts']==list(map(len,union))
    assert (b['box'] is None)==(box is None)
    if box is not None:assert np.allclose(b['box'],box,atol=TOL)
def local_ok(box,a):
    if box is None:return True
    if a['purpose']=='translate':return bool(np.all(G[0]+MOVE-box[0]<G[1]-MOVE-box[1]-1e-10))
    return fits(box+np.array([[-a['pad']],[a['pad']]]),G)
def union_box(results):
    bs=[r[3] for r in results.values() if r[3] is not None]
    return None if not bs else np.array([np.min([x[0] for x in bs],axis=0),np.max([x[1] for x in bs],axis=0)])
def inj(f,mod,b,a,i,raw):
    fault=base(f) if mod=='H' else f
    if fault=='common-bad0' and b==0:return True
    if (mod=='H' and fault=='two-falseclear' or mod=='V' and fault in ('vertical-two-bad','thin-crossfault')) and b in (0,1) and a==0:
        if not .465<=LOW[a]+STEP*(i+.5)<=.515:return True
    return raw
def replay(data):
    checks=collections.Counter();score=collections.defaultdict(collections.Counter);exceptions=[];sources={};drifts=collections.defaultdict(list)
    for r in data['rows']:
        s,f,m=r['seed'],r['family'],r['mode'];t=r['trace'];q=collections.Counter(n=1);groups=['all',f,'intended' if f in GOOD else 'controls'];checks['trials']+=1
        for k in ('actual_success','verified','release_authorized','withdrawal_authorized','lifted','images','enclosure_queries','enclosure_rays','enclosure_blocked','vertical_queries','vertical_rays','vertical_blocked','drops'):q[k]=int(r[k])
        q['false_verified']=int(r['verified'] and not r['actual_success'])
        assert r['actual_goal_xy']==fits(bbox(r['final']),G)
        assert r['resting']==(abs(r['final']['extent'][0][2])<=.009 and np.linalg.norm(r['final']['velocity'])<.035)
        assert r['actual_success']==bool(r['actual_goal_xy'] and r['resting'])
        for typ,field in [('enclosure-survey','enclosure'),('vertical-survey','vertical')]:
            ev=[e for e in t if e['kind']==typ]
            assert len(ev)==r[field+'_queries'] and sum(z['rays'] for z in ev)==r[field+'_rays'] and sum(len(z['blocked_indices']) for z in ev)==r[field+'_blocked']
        assert len([e for e in t if e['kind']=='look'])==r['images']
        sources[s,f,m]=[(e['phase'],e['view'],e['raw']) for e in t if e['kind']=='look' and e['phase'].startswith('source')]
        ev=[];anchors={};starts={};last=None;phasecount=0
        for e in t:
            typ=e['kind'];truth=bbox(e['truth'])
            if typ in ('contact-witness','pressure'):anchors[typ]=e
            if typ in ('enclosure-survey','vertical-survey'):ev.append(e);continue
            if typ in ('enclosure-acquisition','cross-acquisition'):
                a=e['record'];assert a['phase']==PHASES[phasecount];phasecount+=1
                ar=anchors['contact-witness' if a['air'] else 'pressure'];assert ar['reported']==a['anchor_record'] and ar['truth']['step']==e['truth']['step']
                pk=ar['reported']['packet'];gate=bool(pk is not None and (pk['zmin']>.12 if a['air'] else ar['reported']['load']>=.12 and not ar['reported']['robot_contact']));assert gate==a['gate']
                assert a['packets']==[z['packet'] for z in ev] and len(a['history'])==len(ev)+1
                assert all(z['phase']==a['phase'] and z['truth']['step']==e['truth']['step'] for z in ev)
                assert np.allclose(a['hint'],ar['truth']['tip'][:2] if a['air'] else [.48,.20],atol=TOL)
                mods=('H',) if m=='horizontal-071' else ('V',) if m=='vertical-only' else ('H','V')
                remaining={k:order(a['hint'],False) for k in mods};clear={k:[[set(),set()] for _ in range(3)] for k in mods}
                inside,cells=actual_cells(truth)
                for i,h in enumerate(a['history']):
                    if i:
                        z=ev[i-1];mod='H' if z['kind']=='enclosure-survey' else 'V';p=z['packet'];b,ax,k=p['bank'],p['axis'],p['tile']
                        n=min(8,N[ax]-8*k);cross=(len(np.arange(.175+b*.004,.285,.012) if a['air'] else np.arange(.006+b*.004,.036,.012)) if mod=='H' else N[1-ax])
                        fault=base(f) if mod=='H' else f;drop=fault=='all-missing' or fault=='common-drop0' and b==0
                        assert z['unavailable']==drop and z['rays']==(0 if drop else n*cross)
                        ix=z['blocked_indices'];assert sorted(set(ix))==ix and all(0<=j<z['rays'] for j in ix)
                        assert 0<=z['robot_hits']+z['other_hits']<=len(ix);blocked={j//cross for j in ix}
                        raw=None if drop else [j not in blocked for j in range(n)]
                        rep=None if drop else [inj(f,mod,b,ax,8*k+j,v) for j,v in enumerate(raw)]
                        assert raw==z['raw_clear'] and rep==p['clear']
                        if rep is not None:clear[mod][b][ax].update(8*k+j for j,v in enumerate(rep) if v)
                        q[mod+'_robot_hits']+=z['robot_hits'];q[mod+'_other_hits']+=z['other_hits'];checks[mod+'_packets']+=1
                    res={k:oracle(c) for k,c in clear.items()}
                    if m=='horizontal-071':check_local(h['bound'],res['H'])
                    else:
                        assert list(h['bound']['modalities'])==list(mods)
                        for mod in mods:check_local(h['bound']['modalities'][mod],res[mod])
                    bb=union_box(res);v=h['bound'];assert v['status']==('bounded' if bb is not None else 'inconsistent') and (v['box'] is None)==(bb is None)
                    if bb is not None:assert np.allclose(v['box'],bb,atol=TOL)
                    legal={k:inside and sum(all(cells[ax]<=x[0][b][ax] for ax in (0,1)) for b in range(3))>=2 for k,x in res.items()}
                    for k,x in res.items():
                        if legal[k]:assert all(cells[ax]<=x[1][ax] for ax in (0,1))
                    covered=bb is not None and fits(truth,bb);any_legal=any(legal.values())
                    assert not any_legal or covered
                    ok=decision(h,bb,a)
                    checks['prefixes']+=1;checks['legal_prefixes']+=int(any_legal);checks['legal_exclusions']+=int(any_legal and not covered)
                    exhausted=any(not remaining[k] and not local_ok(res[k][3],a) for k in mods)
                    eligible=[k for k in mods if remaining[k] and res[k][3] is not None]
                    if i<len(ev):
                        if m=='hybrid-full':mod=next(k for k in mods if remaining[k]);z=remaining[mod][0]
                        else:
                            assert not ok and gate and bb is not None and not exhausted and eligible
                            mod=next((k for k in eligible if not local_ok(res[k][3],a)),eligible[0])
                            poss,union,_,_=res[mod];z=min(remaining[mod],key=lambda z:rank(z,poss,union,a))
                        seq=list(z[:3]) if m=='horizontal-071' else [mod,*z[:3]]
                        assert seq==a['sequence'][i],(s,f,m,a['phase'],i,seq,a['sequence'][i])
                        assert seq==(list(ev[i]['packet'][k] for k in ('bank','axis','tile')) if m=='horizontal-071' else [('H' if ev[i]['kind']=='enclosure-survey' else 'V'),*[ev[i]['packet'][k] for k in ('bank','axis','tile')]])
                        remaining[mod].remove(z)
                    elif m=='hybrid-full':assert not any(remaining.values())
                    elif any(remaining.values()):
                        assert ok or not gate or bb is None or exhausted or not eligible
                assert all(a[k]==a['history'][-1][k] for k in ('bound','translation','certified'))
                q['acquisitions']+=1;q['legal_acquisitions']+=int(any_legal);q['invalid_acquisitions']+=int(not any_legal);q['certified']+=int(ok);q['certified_exclusion']+=int(ok and not covered)
                for mod,b in legal.items():
                    q[mod+'_legal']+=int(b);q[mod+'_local_exclusion']+=int(res[mod][3] is None or not fits(truth,res[mod][3]))
                    q[mod+'_local_certificate_exclusion']+=int(res[mod][3] is not None and local_ok(res[mod][3],a) and not fits(truth,res[mod][3]) and gate)
                if ok and not covered:exceptions.append(dict(seed=s,family=f,mode=m,stage=a['phase'],certified_exclusion=True,legal=legal))
                last=a;ev=[]
            if typ in ('transport-start','unload-start','withdraw-start'):
                assert last['certified'] and last['bound']==e['bound'];starts[typ.split('-')[0]]=e
                if typ=='transport-start':assert np.allclose(e['q'],last['translation']['command'],atol=TOL)
            if typ in ('transport-end','unload-end','withdraw-end'):
                k=typ.split('-')[0];st=starts.pop(k);pad=MOVE if k=='transport' else st['pad'];shift=st.get('q',[0,0]);d=drift(st['truth'],e['truth'],shift)
                pred=np.array(st['predicted']);assert fits(pred,G)
                vals=dict(goal_bad=not fits(truth,G),drift_bad=d>pad+TOL,prediction_bad=not fits(truth,pred),initial_exclusion=not fits(bbox(st['truth']),np.array(st['bound']['box'])))
                q[k+'_endpoints']+=1
                for key,val in vals.items():q[k+'_'+key]+=int(val)
                for g in groups:drifts[g,m,k].append(d*1000)
                if any(vals.values()):exceptions.append(dict(seed=s,family=f,mode=m,stage=k,drift_mm=d*1000,**vals))
        assert not ev and not starts
        for g in groups:score[g,m].update(q)
    for s,f in itertools.product(data['seeds'],data['families']):
        v=[sources[s,f,m] for m in data['modes']]
        assert all(x==v[0] for x in v)
        checks['paired_sources']+=1
    return dict(checks=dict(checks),scores={g+'|'+m:dict(v) for (g,m),v in score.items()},drifts={'|'.join(k):dict(n=len(v),max_mm=max(v),mean_mm=sum(v)/len(v)) for k,v in drifts.items()},exceptions=exceptions)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    z=replay(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(z,indent=2)+'\n');print(z['checks'])
