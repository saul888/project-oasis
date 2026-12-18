"""Independent trace audit of Experiment 067. No production geometry functions."""
import argparse,collections,itertools,json
from pathlib import Path
import numpy as np
from diameter_task_audit import G,D,E,MOVE,TOL,reference,ref_decision,bbox,fits
OUT=('common-shift','dual-shift','oversize')
PAD_TOTAL=PAD_WITHDRAW=.012
PAD_ABRUPT=.055
CAP=1

def mandatory_reference(rs,pressure):
    if pressure is None:return 'unknown',None,0,1,0
    boxes=[];bad=0
    # Solve direct constraints on true bbox endpoints for each allowed
    # whole-camera exclusion; pressure is never excluded.
    for exclusion in (None,*range(len(rs))):
        obs=[pressure]+[r for i,r in enumerate(rs) if r is not None and i!=exclusion]
        max_min=np.min([np.array(r['low'])+E for r in obs],axis=0)
        min_max=np.max([np.array(r['high'])-E for r in obs],axis=0)
        if np.any(min_max-max_min>D+1e-10):bad+=1;continue
        boxes.append([min_max-D,max_min+D])
    if not boxes:return 'inconsistent',None,0,0,bad
    a=np.array(boxes);return 'bounded',np.array([a[:,0].min(0),a[:,1].max(0)]),len(boxes),0,bad

def compare_bound(v,ref):
    state,b,nh,nu,ni=ref[:5]
    assert (v['status'],v['bounded_hypotheses'],v['unknown_hypotheses'],v['inconsistent_hypotheses'])==(state,nh,nu,ni)
    if b is not None:assert np.allclose(v['box'],b,atol=TOL)
    else:assert v['box'] is None
    return state,b

def legal_packet(r,actual,wrong=0):
    return r is None or (not wrong and np.all(np.array(r['low'])>=actual[0]-E-TOL) and np.all(np.array(r['high'])<=actual[1]+E+TOL))

def drift(a,b,q=(0.,0.)):
    a=bbox(a)+np.array(q);b=bbox(b)
    return float(max(0,np.max(np.maximum(a[0]-b[0],b[1]-a[1]))))

def audit(d):
    scores=collections.defaultdict(collections.Counter);checks=collections.Counter();exceptions=[];paired={};drifts=collections.defaultdict(list)
    for r in d['rows']:
        m=r['mode'];f=r['family'];t=r['trace'];robust=m.startswith('robust')
        groups=['all',f,'negative-controls' if f in OUT else 'intended-model']
        base=collections.Counter(n=1)
        for k in ('actual_success','actual_goal_xy','resting','lifted','release_attempted','release_authorized','withdrawal_authorized','verified','images','pressure_reads','moves','finger_commands','tactile_reads','drops','steps','source_shifted'):base[k]=int(r[k])
        base['false_verified']=int(r['verified'] and not r['actual_success'])
        base['false_release_authorization']=int(r['release_authorized'] and not r['actual_success'])
        base['false_withdrawal_authorization']=int(r['withdrawal_authorized'] and not r['actual_success'])
        base['true_certified_final']=int(r['verified'] and r['actual_success'] and r['release_authorized'] and r['withdrawal_authorized'])
        assert r['actual_goal_xy']==fits(bbox(r['final']),G)
        assert r['actual_success']==(r['actual_goal_xy'] and r['resting'])
        assert r['resting']==(abs(r['final']['extent'][0][2])<=.009 and np.linalg.norm(r['final']['velocity'])<.035)
        assert sum(e['kind']=='look' for e in t)==r['images']
        assert sum(e['kind']=='pressure' for e in t)==r['pressure_reads']
        checks['trials']+=1;looks=[];last_pressure=None;src=[];unload=None;withdraw=None;transport=None;last_acq=None
        def endpoint(kind,start,end,pad,q=(0.,0.),cert=False):
            a=start['truth'];b=end['truth'];delta=drift(a,b,q)
            for group in groups:drifts[group,m,kind].append(delta*1000)
            base[kind+'_endpoints']+=1;base[kind+'_actual_goal_violations']+=int(not fits(bbox(b),G))
            if cert:
                base[kind+'_certified_endpoints']+=1
                assert fits(np.array(start['predicted']),G)
                mv=delta>pad+TOL;pv=not fits(bbox(b),np.array(start['predicted']))
                base[kind+'_motion_violations']+=int(mv);base[kind+'_predicted_violations']+=int(pv)
                base[kind+'_certificate_truth_exclusions']+=int(not fits(bbox(a),np.array(start['bound']['box'])))
                if mv or pv:exceptions.append(dict(seed=r['seed'],family=f,mode=m,stage=kind,drift_mm=delta*1000,predicted_violation=pv,motion_violation=mv))
        for e in t:
            kind=e['kind'];actual=bbox(e['truth'])
            if kind=='look':
                if e['raw'] is not None:
                    base['raw_visible']+=1;base['raw_bad']+=int(not legal_packet(e['raw'],actual,e['wrong_body_pixels']))
                if e['phase'].startswith('source'):src.append((e['phase'],e['view'],e['raw']))
                else:looks.append(e)
            elif kind=='pressure':
                pr=e['reported'];p=pr['packet'];cells=pr['cells'];load=sum(x[1] for x in cells)
                assert abs(load-pr['load'])<1e-8
                if p is not None:
                    pts=np.array([x[0] for x in cells]);assert load>=.12 and not pr['robot_contact'];assert np.allclose(p['low'],pts.min(0)) and np.allclose(p['high'],pts.max(0))
                    base['pressure_valid_packets']+=1;base['pressure_bad_packets']+=int(not legal_packet(p,actual,e['wrong_contacts']))
                else:assert not cells or load<.12 or pr['robot_contact']
                last_pressure=e
            elif kind=='lift-contact':
                base['actual_lift']+=int(e['truth']['extent'][0][2]>.10)
            elif kind in ('acquisition','supported-acquisition'):
                a=e['record'];assert len(looks)==len(a['reports'])==len(a['history'])
                assert [x['reported'] for x in looks]==a['reports'] and [x['view'] for x in looks]==a['views']
                assert all(x['truth']['step']==e['truth']['step'] and x['phase']==a['phase'] for x in looks)
                supported=kind=='supported-acquisition';bad=sum(not legal_packet(x['reported'],actual,x['wrong_body_pixels']) for x in looks)
                legal=bad<=1 and np.all(actual[1]-actual[0]<=D+TOL)
                if supported:
                    assert last_pressure is not None and last_pressure['reported']==a['pressure'] and last_pressure['truth']['step']==e['truth']['step']
                    pp=a['pressure']['packet']
                    legal=legal and (not a['use_position'] or (pp is not None and legal_packet(pp,actual,last_pressure['wrong_contacts'])))
                    assert a['views']==list(range(6))[:len(looks)]
                    assert a['pad']=={'pre-unload':PAD_TOTAL,'withdraw':PAD_WITHDRAW,'final':0.}[a['phase']]
                else:
                    assert a['cap']==1
                    assert a['views']==([0,1,2,3,4,5] if a['purpose'] in ('release','verify') else [4,5,0,1,2,3])[:len(looks)]
                for i,h in enumerate(a['history']):
                    rs=a['reports'][:i+1]
                    if supported:
                        rr=mandatory_reference(rs,pp) if a['use_position'] else reference(rs,1)
                        state,b=compare_bound(h['bound'],rr)
                        settled=sum(z is not None and z['zmax']<.10 for z in rs)>=2
                        inside=pp is not None and (not a['use_position'] or fits(np.array([pp['low'],pp['high']])+np.array([[-E],[E]]),G))
                        ok=bool(settled and inside and b is not None and fits(b+np.array([[-a['pad']],[a['pad']]]),G))
                        assert h['settled']==settled and h['support_inside']==inside
                    else:
                        rr=ref_decision(rs,1,a['purpose']);state,b=compare_bound(h['bound'],rr)
                        ok=rr[-1];assert h['elevated']==rr[-3] and h['settled']==rr[-2]
                        assert h['translation']['certified']==(rr[5] is not None)
                        if rr[5] is not None:assert np.allclose(h['translation']['range'],rr[5],atol=TOL) and np.allclose(h['translation']['command'],rr[6],atol=TOL)
                    assert h['certified']==ok
                    if robust and i>=1 and i<len(looks)-1:assert not ok and state!='inconsistent'
                    checks['prefixes']+=1
                if robust and len(looks)<6:assert len(looks)>=2 and (ok or state=='inconsistent')
                else:assert len(looks)==6
                assert a['bound']==a['history'][-1]['bound'] and a['certified']==ok
                base['acquisitions']+=1;base['legal_acquisitions']+=int(legal)
                base['legal_bounded_cover']+=int(legal and b is not None and fits(actual,b));exclude=legal and (state=='inconsistent' or (b is not None and not fits(actual,b)))
                base['legal_exclusions']+=int(exclude)
                if exclude:exceptions.append(dict(seed=r['seed'],family=f,mode=m,stage=a['phase'],legal_exclusion=True))
                looks=[];last_acq=a
            elif kind=='transport-start':
                assert transport is None;transport=e
                if e['certified']:assert last_acq['certified'] and e['bound']==last_acq['bound']
            elif kind=='transport-end':
                assert transport is not None
                endpoint('transport',transport,e,MOVE,transport['q'],transport['certified']);transport=None
            elif kind=='unload-start':
                assert unload is None;unload=e
                assert last_acq['phase']=='pre-unload' and last_acq['bound']==e['bound'];assert e['certified']==(robust and last_acq['certified'])
            elif kind=='unload-step':
                assert unload is not None
                base['unload_steps']+=1;base['unload_step_goal_violations']+=int(not fits(actual,G))
            elif kind=='unload-end':
                assert unload is not None;endpoint('unload',unload,e,PAD_TOTAL,cert=False)
            elif kind=='withdraw-start':
                assert withdraw is None;withdraw=e
                assert e['certified']==(robust and last_acq['certified'])
                if e['certified']:assert e['bound']==last_acq['bound']
            elif kind=='withdraw-end':
                assert withdraw is not None
                endpoint('withdraw',withdraw,e,withdraw['pad'],cert=withdraw['certified'])
                if unload is not None:endpoint('total_release',unload,e,PAD_TOTAL,cert=unload['certified'])
                else:endpoint('total_release',withdraw,e,PAD_ABRUPT,cert=withdraw['certified'])
                withdraw=None;unload=None
        assert not looks and transport is None and withdraw is None
        if r['verified']:assert last_acq is not None and last_acq['phase']=='final' and last_acq['certified']
        if r['release_authorized']:assert any(e.get('certified') for e in t if e['kind'] in ('unload-start','withdraw-start'))
        if r['withdrawal_authorized']:assert any(e.get('certified') for e in t if e['kind']=='withdraw-start')
        paired[r['seed'],f,m]=(src,r['actual_success'],r['verified'],r['release_authorized'],r['images'])
        for group in groups:scores[group,m].update(base)
    for s,f in itertools.product(d['seeds'],d['families']):
        v=[paired[s,f,m] for m in d['modes'] if (s,f,m) in paired]
        if len(v)>1:assert all(x[0]==v[0][0] for x in v);checks['paired_sources']+=1
    out={}
    for (g,m),v in scores.items():out.setdefault(g,{})[m]=dict(v)
    for (g,m,k),v in drifts.items():out[g][m][k+'_drift_mm']=dict(n=len(v),max=float(max(v)),median=float(np.median(v)),min=float(min(v)))
    return dict(n=len(d['rows']),scores=out,checks=dict(checks),exceptions=exceptions)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    d=audit(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(d,indent=2)+'\n')
    print(d['checks']);print(json.dumps({k:v for k,v in d['scores'].items() if k in ('intended-model','negative-controls')},indent=2))
