"""Numerical trace replay independent of production reference geometry."""
import argparse,collections,itertools,json
from pathlib import Path
import numpy as np
from diameter_task_audit import G,D,E,MOVE,TOL,bbox,fits
from group_witness_audit import audit as audit068,drift

GOOD=('clean','small','source-shift','common-pos','common-neg','common-switch','common-ref0','common-subtle','common-drop0')
COMMON=GOOD[3:]
PHASES=('carry','arrival','pre-unload','withdraw','final')
def idx_coords(bank,axis,tile):
    q=np.arange((.23,-.32)[axis]+(0.,.003,.006)[bank],(.781,.431)[axis],.01)
    return q[8*tile:8*tile+8]
def orders(single,hint):
    z=[(b,a,k,float(np.mean(x))) for b in ((0,) if single else (0,1,2)) for a in (0,1) for k in range(10) if len(x:=idx_coords(b,a,k))]
    return sorted(z,key=lambda v:(abs(v[3]-hint[v[1]]),v[0],v[1],v[2]))
def reference(rows,single):
    branches=[]
    for group in ([(0,)] if single else itertools.combinations(range(3),2)):
        bs=[];bad=False
        for axis in range(2):
            vals=[r['interval'] for r in rows if r['bank'] in group and r['axis']==axis and r['interval'] is not None]
            if not vals:bs.append(None);continue
            # Feasibility of bbox endpoints: L<=all measured lows+epsilon,
            # H>=all highs-epsilon, H-L<=D.
            mxL=min(v[0]+E for v in vals);mnH=max(v[1]-E for v in vals)
            if mnH-mxL>D+1e-11:bad=True
            bs.append([mnH-D,mxL+D])
        branches.append(dict(keep=list(group),axes=bs,status='inconsistent' if bad else 'unknown' if None in bs else 'bounded'))
    feasible=[b for b in branches if b['status']!='inconsistent']
    axes=[]
    for a in range(2):
        q=[b['axes'][a] for b in feasible]
        axes.append([min(v[0] for v in q),max(v[1] for v in q)] if q and None not in q else None)
    state='inconsistent' if not feasible else 'unknown' if None in axes else 'bounded'
    return state,axes,branches,np.array(axes).T if state=='bounded' else None
def verify_bound(b,state,axes,branches,box):
    assert b['status']==state and len(b['hypotheses'])==len(branches)
    for x,y in zip(b['hypotheses'],branches):
        assert x['status']==y['status'] and x['keep']==y['keep']
        for u,v in zip(x['axes'],y['axes']):
            assert (u is None)==(v is None)
            if v is not None:assert np.allclose(u,v,atol=TOL)
    for u,v in zip(b['axes'],axes):
        assert (u is None)==(v is None)
        if v is not None:assert np.allclose(u,v,atol=TOL)
    if box is None:assert b['box'] is None
    else:assert np.allclose(b['box'],box,atol=TOL)
def conflict(rows,branches,anchor):
    if anchor is None:return False
    feasible=[b for b in branches if b['status']!='inconsistent']
    if not feasible:return False
    for b in feasible:
        feasible_anchor=True
        for a in (0,1):
            obs=[r['interval'] for r in rows if r['bank'] in b['keep'] and r['axis']==a and r['interval'] is not None]+[[anchor['low'][a],anchor['high'][a]]]
            if max(v[1] for v in obs)-min(v[0] for v in obs)>D+2*E+1e-11:feasible_anchor=False
        if feasible_anchor:return False
    return True
def select(remaining,rows,axes,branches,purpose,pad,hint):
    guess=[]
    for a in range(2):
        middles=[]
        for b in range(3):
            v=[r['interval'] for r in rows if r['bank']==b and r['axis']==a and r['interval'] is not None]
            if v:middles.append((min(x[0] for x in v)+max(x[1] for x in v))/2)
        guess.append(float(np.median(middles)) if middles else hint[a])
    feasible=[b for b in branches if b['status']!='inconsistent']
    def unresolved(x,a):
        if x is None:return True
        if purpose=='translate':return (x[1]-x[0])>(G[1,a]-G[0,a]-2*MOVE-1e-9)
        return x[0]-pad<G[0,a]+1e-9 or x[1]+pad>G[1,a]-1e-9
    # Reproduce the specified heuristic from independently replayed state.
    def key(z):
        b,a,k,mid=z
        return (-int(unresolved(axes[a],a)),-sum(b in h['keep'] and unresolved(h['axes'][a],a) for h in feasible),-sum(b in h['keep'] for h in feasible),abs(mid-guess[a]),b,a,k)
    return sorted(remaining,key=key)[0]
def groups(f):
    return ['all',f,'intended' if f in GOOD else 'controls']+(['common-intended'] if f in COMMON else [])+(['common-cleanref'] if f in COMMON[:3] else [])
def replay(d):
    score=collections.defaultdict(collections.Counter);checks=collections.Counter();errors=[];drifts=collections.defaultdict(list);source={}
    # Independently replay old baseline unchanged with its original audit.
    old=[dict(r,mode='group-adaptive') for r in d['rows'] if r['mode']=='legacy-068']
    old_results=audit068(dict(d,rows=old,modes=['group-adaptive'])) if old else None
    for r in d['rows']:
        s,f,m=r['seed'],r['family'],r['mode'];gg=groups(f);t=r['trace'];q=collections.Counter(n=1);checks['trials']+=1
        for k in ('actual_success','verified','release_authorized','withdrawal_authorized','lifted','images','range_reads','rays','contact_reads','pressure_reads','ref_queries','ref_rays','ref_hits','moves','source_shifted','drops'):q[k]=int(r[k])
        q['true_verified']=int(r['actual_success'] and r['verified'] and r['release_authorized'] and r['withdrawal_authorized'])
        q['false_verified']=int(r['verified'] and not r['actual_success'])
        assert r['actual_goal_xy']==fits(bbox(r['final']),G)
        assert r['resting']==(abs(r['final']['extent'][0][2])<=.009 and np.linalg.norm(r['final']['velocity'])<.035)
        assert not r['actual_success'] or r['actual_goal_xy'] and r['resting']
        for event,field in [('look','images'),('range-look','range_reads'),('pressure','pressure_reads'),('contact-witness','contact_reads'),('reference-beam','ref_queries')]:assert sum(e['kind']==event for e in t)==r[field]
        assert sum(e['rays'] for e in t if e['kind']=='reference-beam')==r['ref_rays']
        assert sum(len(e['positive_indices']) for e in t if e['kind']=='reference-beam')==r['ref_hits']
        src=[(e['phase'],e['view'],e['raw']) for e in t if e['kind']=='look' and e['phase'].startswith('source')];source[s,f,m]=src;q['source_images']=len(src)
        pressure=contact=last=transport=unload=withdraw=None;events=[];phase_count=0
        def endpoint(kind,start,end,pad,shift=(0.,0.)):
            d=drift(start['truth'],end['truth'],shift);x=bbox(start['truth']);y=bbox(end['truth'])
            for g in gg:drifts[g,m,kind].append(d*1000)
            q[kind+'_endpoints']+=1;assert start['certified'] and fits(np.array(start['predicted']),G)
            vals=dict(goal_bad=not fits(y,G),drift_bad=d>pad+TOL,prediction_bad=not fits(y,np.array(start['predicted'])),initial_exclusion=not fits(x,np.array(start['bound']['box'])))
            for k,v in vals.items():q[kind+'_'+k]+=int(v)
            if any(vals.values()):errors.append(dict(seed=s,family=f,mode=m,stage=kind,drift_mm=d*1000,**vals))
        for e in t:
            typ=e['kind'];truth=bbox(e['truth'])
            if typ=='contact-witness':
                contact=e;ar=e['reported'];p=ar['packet']
                if p is not None:
                    z=np.array(ar['cells']);assert min(ar['loads'])>.05 and np.allclose(p['low'],z[:,:2].min(0)) and np.allclose(p['high'],z[:,:2].max(0)) and np.isclose(p['zmin'],z[:,2].min())
            elif typ=='pressure':
                pressure=e;ar=e['reported'];p=ar['packet'];assert np.isclose(sum(x[1] for x in ar['cells']),ar['load'])
                if p is not None:
                    z=np.array([x[0] for x in ar['cells']]);assert ar['load']>=.12 and not ar['robot_contact'] and np.allclose(p['low'],z.min(0)) and np.allclose(p['high'],z.max(0))
            elif typ=='reference-beam':
                b,a,k=[e['packet'][v] for v in ('bank','axis','tile')]
                z=np.arange(.145+b*.004,.325,.018) if e['air'] else np.arange(.009+b*.004,.109,.015)
                pairs=list(itertools.product(idx_coords(b,a,k),z));ids=e['positive_indices']
                drop=f=='common-no-ref' or f=='common-drop0' and b==0
                dx=0.
                if a==0:
                    if f=='common-subtle' and b==0:dx=.075
                    elif f=='common-allref' or f=='common-ref0' and b==0 or f=='common-ref2bad' and b in (0,1):dx=.16
                assert e['unavailable']==drop and e['injected']==dx
                assert e['rays']==(0 if drop else len(pairs)) and 0<=e['wrong_hits']<=len(ids)<=e['rays']-e['masked']
                assert sorted(set(ids))==ids and all(0<=i<len(pairs) for i in ids)
                pts=[float(x+.002*np.sin(s*.17+b*1.73+a*2.11+int(round(x*1000))*.023)) for x,_ in [pairs[i] for i in ids]]
                raw=[min(pts),max(pts)] if pts else None
                assert (e['raw'] is None)==(raw is None)
                if raw is not None:assert np.allclose(raw,e['raw'],atol=TOL) and np.allclose(np.array(raw)+dx,e['packet']['interval'],atol=TOL)
                else:assert e['packet']['interval'] is None
                q['positive_packets']+=int(raw is not None)
                q['raw_bad_packets']+=int(bool(raw is not None and (e['wrong_hits'] or raw[0]<truth[0,a]-E-TOL or raw[1]>truth[1,a]+E+TOL)))
                events.append(e);checks['beam_packets']+=1
            elif typ=='reference-acquisition':
                a=e['record'];assert a['phase']==PHASES[phase_count];phase_count+=1
                ar=contact if a['air'] else pressure;assert ar is not None and ar['reported']==a['anchor_record'] and ar['truth']['step']==e['truth']['step']
                anchor=ar['reported']['packet'];gate=bool(anchor is not None and (anchor['zmin']>.12 if a['air'] else ar['reported']['load']>=.12 and not ar['reported']['robot_contact']));assert gate==a['gate']
                hint=ar['truth']['tip'][:2] if a['air'] else [.48,.20];assert np.allclose(hint,a['hint'],atol=TOL)
                assert all(x['phase']==a['phase'] and x['truth']['step']==e['truth']['step'] for x in events)
                assert a['packets']==[z['packet'] for z in events] and a['sequence']==[[z['packet'][k] for k in ('bank','axis','tile')] for z in events]
                assert len(a['history'])==len(events)+1
                single=m=='single-ref';remaining=orders(single,hint);rows=[];bad=set();size_ok=np.all(truth[1]-truth[0]<=D+TOL)
                for i,h in enumerate(a['history']):
                    if i:
                        v=events[i-1];p=v['packet'];rows.append(p);w=p['interval'];axis=p['axis']
                        if w is not None and (v['wrong_hits'] or w[0]<truth[0,axis]-E-TOL or w[1]>truth[1,axis]+E+TOL):bad.add(p['bank'])
                    state,axes,branches,box=reference(rows,single);verify_bound(h['bound'],state,axes,branches,box)
                    rg=None
                    if box is not None:
                        lo=G[0]+MOVE-box[0];hi=G[1]-MOVE-box[1]
                        if np.all(lo<hi):rg=np.array([lo,hi])
                    ok=bool(gate and (rg is not None if a['purpose']=='translate' else box is not None and fits(box+np.array([[-a['pad']],[a['pad']]]),G)))
                    assert h['certified']==ok and h['translation']['certified']==(rg is not None)
                    if rg is not None:assert np.allclose(h['translation']['range'],rg,atol=TOL) and np.allclose(h['translation']['command'],rg.mean(0),atol=TOL)
                    c=conflict(rows,branches,anchor);assert c==h['anchor_conflict']
                    legal=bool(size_ok and (0 not in bad if single else len(bad)<=1));excluded=state=='inconsistent' or (box is not None and not fits(truth,box))
                    assert not(legal and excluded),('legal prefix excluded truth',s,f,m,a['phase'],i)
                    checks['reference_prefixes']+=1;checks['legal_reference_prefixes']+=int(legal);checks['legal_exclusions']+=int(legal and excluded)
                    if i<len(events):
                        if m!='robust-full':assert not ok and state!='inconsistent' and gate
                        z=select(remaining,rows,axes,branches,a['purpose'],a['pad'],hint) if m=='robust-active' else remaining[0]
                        # Ties can differ by sub-picometer round padding or median
                        # floating-point rounding; exact order otherwise.
                        assert list(z[:3])==a['sequence'][i],(s,f,m,a['phase'],i,z,a['sequence'][i])
                        remaining.remove(z)
                    elif m=='robust-full':assert not remaining
                    elif remaining:assert ok or state=='inconsistent' or not gate
                assert all(a[k]==a['history'][-1][k] for k in ('bound','translation','certified','anchor_conflict'))
                q['acquisitions']+=1;q['legal_acquisitions']+=int(legal);q['legal_bounded_cover']+=int(legal and box is not None and fits(truth,box));q['certified_exclusion']+=int(ok and excluded);q['anchor_conflicts']+=int(c);q['certified_anchor_conflicts']+=int(ok and c);q['inconsistent_gates']+=int(state=='inconsistent');q['unknown_gates']+=int(state=='unknown')
                if ok and excluded:errors.append(dict(seed=s,family=f,mode=m,stage=a['phase'],certified_exclusion=True,legal=legal))
                events=[];last=a
            elif typ=='group-acquisition':
                last=e['record']
                q['acquisitions']+=1
            elif typ=='transport-start':
                assert last['certified'] and e['bound']==last['bound'] and np.allclose(e['q'],last['translation']['command']);transport=e
            elif typ=='transport-end':
                endpoint('transport',transport,e,MOVE,transport['q']);transport=None
            elif typ=='unload-start':
                assert last['certified'] and e['bound']==last['bound'];unload=e
            elif typ=='unload-step':q['unload_steps']+=1;q['unload_step_bad']+=int(not fits(truth,G))
            elif typ=='withdraw-start':
                assert last['certified'] and e['bound']==last['bound'];withdraw=e
            elif typ=='withdraw-end':
                endpoint('withdraw',withdraw,e,.012);endpoint('total_release',unload,e,.012);withdraw=unload=None
        assert not events and transport is None and withdraw is None
        assert not r['verified'] or last['phase']=='final' and last['certified']
        q['full_measured_contract']=int(m!='legacy-068' and q['true_verified'] and q['legal_acquisitions']==q['acquisitions'] and not q['certified_exclusion'] and not any(q[k+'_'+v] for k in ('transport','withdraw','total_release') for v in ('goal_bad','drift_bad','prediction_bad','initial_exclusion')))
        for g in gg:score[g,m].update(q)
    for s,f in itertools.product(d['seeds'],d['families']):
        z=[source[s,f,m] for m in d['modes'] if (s,f,m) in source]
        if z:assert all(r==z[0] for r in z);checks['paired_sources']+=1
    o={}
    for (g,m),v in score.items():o.setdefault(g,{})[m]=dict(v)
    for (g,m,k),v in drifts.items():o[g][m][k+'_drift_mm']=dict(n=len(v),max=float(max(v)),median=float(np.median(v)))
    return dict(scores=o,checks=dict(checks),exceptions=errors,legacy_independent=old_results)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src');p.add_argument('dst');a=p.parse_args();o=replay(json.loads(Path(a.src).read_text()));Path(a.dst).write_text(json.dumps(o,indent=2)+'\n');print(o['checks'])
