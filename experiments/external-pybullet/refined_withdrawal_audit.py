"""Independent 073 replay of refined packets, disjunctive geometry and monitor decisions."""
import argparse,collections,itertools,json,math
from pathlib import Path
import numpy as np
from diameter_task_audit import G,MOVE,TOL,bbox,fits
from group_witness_audit import drift
from enclosure_witness_audit import LOW,N,STEP,TILE,PHASES,oracle,order,rank,actual_cells,decision
GOOD=('clean','common-bad0','common-drop0','oversize','too-wide','clutter','thin-wing','thin-offset','needle','thin-crossfault','two-falseclear','vertical-two-bad','all-missing')
def scene(f):return 'needle' if f in ('micro-needle','needle-H2bad') else 'clean' if f.startswith('withdraw-') else f
def base(f):return 'two-falseclear' if f=='needle-H2bad' else {'vertical-two-bad':'oversize','thin-crossfault':'thin-wing','needle':'thin-wing','thin-offset':'thin-wing'}.get(scene(f),scene(f))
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
    fault=base(f) if mod=='H' else scene(f)
    if fault=='common-bad0' and b==0:return True
    if (mod=='H' and fault=='two-falseclear' or mod=='V' and fault in ('vertical-two-bad','thin-crossfault')) and b in (0,1) and a==0:
        if not .465<=LOW[a]+STEP*(i+.5)<=.515:return True
    return raw
def audit_guard(r,q,checks,exceptions,drifts,groups):
    t=r['trace'];s,f,m=r['seed'],r['family'],r['mode'];guard=m.endswith('guard')
    starts=[e for e in t if e['kind']=='withdraw-start'];ends=[e for e in t if e['kind'] in ('withdraw-end','withdraw-revoked')]
    mon=[e for e in t if e['kind']=='withdraw-monitor'];ds=[e for e in t if e['kind']=='guard-decision'];cmd=[e for e in t if e['kind']=='guard-command'];hold=[e for e in t if e['kind']=='guard-hold']
    assert len(starts)==len(ends)==int(r['withdrawal_started'])
    assert len(mon)==r['monitor_reads']==len(ds)
    assert len([x for x in mon if x['height_raw'] is not None])==r['height_reads'] and r['height_rays']==1024*r['height_reads']
    if not starts:
        assert not mon and not cmd and not hold and not r['withdraw_ticks'];return
    st,en=starts[0],ends[0];assert en['truth']['step']-st['truth']['step']==r['withdraw_ticks']
    revoked=en['kind']=='withdraw-revoked';assert revoked==r['withdrawal_revoked'] and r['withdrawal_authorized']==(not revoked)
    if revoked:assert not r['verified'] and t[-1]==en and len(hold)==1 and hold[0]['truth']['step']==en['truth']['step']
    disturbance=[e for e in t if e['kind']=='withdraw-disturbance']
    expect=f in ('withdraw-push','withdraw-stale','withdraw-teleport') and r['withdraw_ticks']>=12
    assert len(disturbance)==int(expect)
    if expect:
        e=disturbance[0];assert e['tick']==12 and e['truth']['step']==st['truth']['step']+11
        assert (e['type']=='jump' and e['delta']==[.045,0,0]) if f=='withdraw-teleport' else (e['type']=='force' and e['force']==[1.6,0,0])
    if not guard:assert not mon and not ds and not cmd and not hold and r['withdraw_ticks']==740;return
    assert mon and mon[0]['tick']==0 and mon[-1]['tick']==r['withdraw_ticks']
    pbase=mon[0]['raw'];hbase=None;last_tick=0;maxdrift=0.;first_bad=None;active=None;zipped=iter(zip(mon,ds));cmds=iter(cmd);stages=['open','lift','park'];stage_no=-1;stage_start=0;total=0;last_ok=True
    for idx,e in enumerate(t):
        k=e['kind']
        if k=='guard-command':
            assert last_ok and stage_no<2 and e==next(cmds)
            if stage_no>=0:assert last_tick-stage_start==total
            stage_no+=1;stage_start=last_tick;total=160 if stage_no==0 else 290
            assert e['stage']==stages[stage_no] and e['ticks']==total and e['truth']['step']==st['truth']['step']+last_tick
            if stage_no==0:assert e['target']==.04
            elif stage_no==1:assert np.allclose(e['target'],[*st['truth']['tip'][:2],.25],atol=TOL)
            else:assert e['target']==[.33,.32,.35]
        if k!='withdraw-monitor':continue
        me,de=next(zipped);assert me==e
        tick=e['tick'];assert tick==e['truth']['step']-st['truth']['step']
        if stage_no<0:assert tick==0 and de['stage']=='initial'
        else:
            assert tick-last_tick==min(4,total-(last_tick-stage_start))
            assert de['stage']==stages[stage_no] and de['elapsed']==tick-stage_start
        assert idx>0 and t[idx-1]['kind']=='pressure' and t[idx-1]['reported']==e['raw']
        assert t[idx+1]==de and de['truth']['step']==e['truth']['step']
        raw=e['raw'];rep=None if f=='withdraw-loss' and tick>=12 else pbase if f=='withdraw-stale' and tick>=12 else raw
        assert rep==e['reported']
        hraw=e['height_raw'];hrep=e['height_reported'];assert (hraw is not None)==(e['truth']['tip'][2]>=.17)
        if hraw is not None:
            ids=[i for i,v in hraw];assert ids==sorted(set(ids)) and all(0<=i<1024 and 0<=v<=115 for i,v in hraw)
            if active is None:active=hraw
            assert hrep==(active if f=='withdraw-stale' and tick>=12 else hraw)
        else:assert hrep is None
        if hbase is None and hrep is not None:hbase=hrep
        if not all(x is not None and x['packet'] is not None and x['load']>=.12 and not x['robot_contact'] for x in (pbase,rep)):
            pd=dict(ok=False,reason='support-missing',excursion=None)
        else:
            a=pbase['packet'];b=rep['packet'];dlo=np.array(b['low'])-a['low'];dhi=np.array(b['high'])-a['high'];v=max(0.,*np.minimum(dlo,dhi),*np.minimum(-dlo,-dhi));ok=v<=.010000001;pd=dict(ok=ok,reason='ok' if ok else 'support-shift',excursion=v)
        if hbase is None:hd=dict(ok=True,reason='not-active',changed=0,peak_mm=0)
        elif not hbase or not hrep:hd=dict(ok=False,reason='height-missing',changed=None,peak_mm=None)
        else:
            a=dict(hbase);b=dict(hrep);changed=sum(abs(a.get(i,0)-b.get(i,0))>=4 for i in a.keys()|b.keys());peak=abs(max(a.values())-max(b.values()));ok=changed<2 and peak<3
            hd=dict(ok=ok,reason='ok' if ok else 'height-change',changed=changed,peak_mm=peak)
        d=dict(ok=pd['ok'] and hd['ok'],reason=pd['reason'] if not pd['ok'] else hd['reason'] if not hd['ok'] else 'ok',pressure=pd,height=hd)
        assert d==de['decision'] and last_ok
        checks['monitor_decisions']+=1;last_ok=d['ok'];last_tick=tick
        dd=drift(st['truth'],e['truth'],[0,0])*1000;maxdrift=max(maxdrift,dd)
        if dd>12+1e-5 and first_bad is None:first_bad=tick
    assert revoked==not_last_ok(last_ok)
    if revoked:
        assert en['reason']==ds[-1]['decision']['reason']
        q['revoke_'+en['reason']]+=1
        q['revoked_after_budget']+=int(first_bad is not None)
    else:assert stage_no==2 and last_tick-stage_start==total and r['withdraw_ticks']==740
    q['monitored_over_budget']+=int(first_bad is not None)
    for g in groups:drifts[g,m,'monitored-peak'].append(maxdrift)
    if revoked or first_bad is not None:exceptions.append(dict(seed=s,family=f,mode=m,stage='guard',revoked=revoked,reason=en.get('reason'),tick=r['withdraw_ticks'],peak_sampled_drift_mm=maxdrift,first_over_budget_tick=first_bad))
def not_last_ok(x):return not x

def replay(data):
    checks=collections.Counter();score=collections.defaultdict(collections.Counter);exceptions=[];sources={};drifts=collections.defaultdict(list)
    for r in data['rows']:
        s,f,m=r['seed'],r['family'],r['mode'];t=r['trace'];q=collections.Counter(n=1);groups=['all',f,'intended' if f in GOOD else 'motion-stress' if f.startswith('withdraw-') else 'coverage-controls'];checks['trials']+=1
        for k in ('actual_success','verified','release_authorized','withdrawal_authorized','lifted','images','enclosure_queries','enclosure_rays','enclosure_blocked','vertical_queries','vertical_rays','vertical_blocked','fine_queries','fine_coarse_rays','fine_extra_rays','monitor_reads','height_reads','height_rays','withdraw_ticks','withdrawal_started','withdrawal_revoked','drops'):q[k]=int(r[k])
        q['false_verified']=int(r['verified'] and not r['actual_success']);q['task_complete']=int(r['verified'] and r['actual_success'] and r['withdrawal_authorized'])
        audit_guard(r,q,checks,exceptions,drifts,groups)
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
                mods=('H','V')
                remaining={k:order(a['hint'],False) for k in mods};clear={k:[[set(),set()] for _ in range(3)] for k in mods}
                inside,cells=actual_cells(truth)
                for i,h in enumerate(a['history']):
                    if i:
                        z=ev[i-1];mod='H' if z['kind']=='enclosure-survey' else 'V';p=z['packet'];b,ax,k=p['bank'],p['axis'],p['tile']
                        n=min(8,N[ax]-8*k);cross=(len(np.arange(.175+b*.004,.285,.012) if a['air'] else np.arange(.006+b*.004,.036,.012)) if mod=='H' else N[1-ax])
                        fault=base(f) if mod=='H' else scene(f);drop=fault=='all-missing' or fault=='common-drop0' and b==0
                        assert z['unavailable']==drop
                        ix=z['blocked_indices'];assert sorted(set(ix))==ix
                        if mod=='H' and m.startswith('fine'):
                            assert z['fine']
                            coarse=list(range((175 if a['air'] else 6)+4*b,285 if a['air'] else 36,12))
                            dense=sorted(set(range(coarse[0],285 if a['air'] else 57))|set(coarse));cross=len(dense)
                            ci={dense.index(j) for j in coarse}
                            coarseids={i*cross+j for i in range(n) for j in ci}
                            ch=set(ix)&coarseids
                            cols=[] if drop else [i for i in range(n) if not any(j//cross==i for j in ch)]
                            extraids={i*cross+j for i in cols for j in range(cross) if j not in ci}
                            assert z['level_count']==cross and set(z['coarse_levels'])==ci and z['refined_columns']==cols
                            assert z['coarse_rays']==(0 if drop else len(coarseids)) and z['extra_rays']==len(extraids)
                            assert z['rays']==z['coarse_rays']+z['extra_rays'] and set(ix)<=(set() if drop else coarseids|extraids)
                            q['fine_full_rays']+=0 if drop else n*cross;checks['fine_packets']+=1
                        else:
                            assert not z.get('fine') and z['rays']==(0 if drop else n*cross)
                            assert all(0<=j<z['rays'] for j in ix)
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
                        if 'full' in m:mod=next(k for k in mods if remaining[k]);z=remaining[mod][0]
                        else:
                            assert not ok and gate and bb is not None and not exhausted and eligible
                            mod=next((k for k in eligible if not local_ok(res[k][3],a)),eligible[0])
                            poss,union,_,_=res[mod];z=min(remaining[mod],key=lambda z:rank(z,poss,union,a))
                        seq=list(z[:3]) if m=='horizontal-071' else [mod,*z[:3]]
                        assert seq==a['sequence'][i],(s,f,m,a['phase'],i,seq,a['sequence'][i])
                        assert seq==(list(ev[i]['packet'][k] for k in ('bank','axis','tile')) if m=='horizontal-071' else [('H' if ev[i]['kind']=='enclosure-survey' else 'V'),*[ev[i]['packet'][k] for k in ('bank','axis','tile')]])
                        remaining[mod].remove(z)
                    elif 'full' in m:assert not any(remaining.values())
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
            if typ in ('transport-end','unload-end','withdraw-end','withdraw-revoked'):
                k=typ.split('-')[0];st=starts.pop(k);pad=MOVE if k=='transport' else st['pad'];shift=st.get('q',[0,0]);d=drift(st['truth'],e['truth'],shift)
                pred=np.array(st['predicted']);assert fits(pred,G)
                if typ=='withdraw-revoked':k='withdraw-stop'
                vals=dict(goal_bad=not fits(truth,G),drift_bad=d>pad+TOL,prediction_bad=not fits(truth,pred),initial_exclusion=not fits(bbox(st['truth']),np.array(st['bound']['box'])))
                q[k+'_endpoints']+=1
                for key,val in vals.items():q[k+'_'+key]+=int(val)
                for g in groups:drifts[g,m,k].append(d*1000)
                if any(vals.values()):exceptions.append(dict(seed=s,family=f,mode=m,stage=k,drift_mm=d*1000,**vals))
        assert not ev and not starts
        assert q['fine_queries']==sum(e['kind']=='enclosure-survey' and e.get('fine',False) for e in t)
        assert q['fine_coarse_rays']==sum(e.get('coarse_rays',0) for e in t) and q['fine_extra_rays']==sum(e.get('extra_rays',0) for e in t)
        for g in groups:score[g,m].update(q)
    for s,f in itertools.product(data['seeds'],data['families']):
        v=[sources[s,f,m] for m in data['modes']]
        assert all(x==v[0] for x in v)
        checks['paired_sources']+=1
    return dict(checks=dict(checks),scores={g+'|'+m:dict(v) for (g,m),v in score.items()},drifts={'|'.join(k):dict(n=len(v),max_mm=max(v),mean_mm=sum(v)/len(v)) for k,v in drifts.items()},exceptions=exceptions)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    z=replay(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(z,indent=2)+'\n');print(z['checks'])
