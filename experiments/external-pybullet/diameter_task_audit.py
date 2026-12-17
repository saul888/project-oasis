"""066 independent replay and measured-contract audit.
No production footprint/translation helper imported.
"""
import argparse,collections,itertools,json,math
from pathlib import Path
import numpy as np

D=.105;E=.006;MOVE=.035;RELEASE=.055;CENTER=np.array([.48,.20]);HALF=.140
G=np.array([CENTER-HALF,CENTER+HALF]);TOL=1e-8
OUT=('common-shift','oversize')

def bbox(t):return np.asarray(t['extent'])[:,:2]
def fits(a,b):return bool(np.all(a[0]>=b[0]-TOL)&np.all(a[1]<=b[1]+TOL))

def reference(rs,cap):
    # Enumerate which one packet violates the direct constraints on each true
    # axis-min and axis-max. The extremal feasible min/max are then obtained
    # by saturating the diameter inequality.
    hyp=[];unknown=invalid=0
    for excluded in [None]+(list(range(len(rs))) if cap==1 else []):
        obs=[r for i,r in enumerate(rs) if i!=excluded and r is not None]
        if not obs:unknown+=1;continue
        max_a=np.min([np.array(r['low'])+E for r in obs],axis=0)
        min_b=np.max([np.array(r['high'])-E for r in obs],axis=0)
        if np.any(min_b>max_a+D+1e-10):invalid+=1;continue
        hyp.append([min_b-D,max_a+D])
    if unknown:return 'unknown',None,len(hyp),unknown,invalid
    if not hyp:return 'inconsistent',None,0,0,invalid
    a=np.asarray(hyp);return 'bounded',np.array([a[:,0].min(0),a[:,1].max(0)]),len(hyp),0,invalid

def ref_decision(rs,cap,purpose):
    state,b,nh,nu,ni=reference(rs,cap);rg=None;delta=None
    if b is not None:
        lo=G[0]+MOVE-b[0];hi=G[1]-MOVE-b[1]
        if np.all(lo<hi):rg=np.array([lo,hi]);delta=(lo+hi)/2
    elevated=sum(r is not None and r['zmax']>.12 for r in rs)>=2
    settled=sum(r is not None and r['zmax']<.10 for r in rs)>=2
    ok=(rg is not None and elevated) if purpose=='translate' else bool(b is not None and fits(b,G) and elevated) if purpose=='arrive' else bool(b is not None and fits(b+np.array([[-RELEASE],[RELEASE]]),G) and settled) if purpose=='release' else bool(b is not None and fits(b,G) and settled)
    return state,b,nh,nu,ni,rg,delta,elevated,settled,bool(ok)

def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def point_motion_error(before,after,q,parts):
    """Exact per-axis supremum of point displacement minus q over primitive
    boxes/cylinders, from evaluator rigid poses (never policy data).
    """
    R=rotation(after['orientation'])-rotation(before['orientation'])
    trans=np.array(after['base'])-np.array(before['base'])-np.array([*q,0.])
    result=np.zeros(2)
    for kind,off,h in parts:
        m=trans+R@np.array(off)
        if kind=='box':rad=np.abs(R)@np.array(h)
        else:rad=h[0]*np.linalg.norm(R[:,:2],axis=1)+h[1]*np.abs(R[:,2])
        result=np.maximum(result,np.abs(m[:2])+rad[:2])
    return result

def audit(data):
    scores=collections.defaultdict(collections.Counter);checks=collections.Counter();exceptions=[];paired={};oracles=collections.Counter()
    for row in data['rows']:
        family=row['family'];mode=row['mode'];parts=row['parts'];trace=row['trace'];groups=['all',family,'negative-controls' if family in OUT else 'intended-model']
        if family in ('asym-l','asym-offset','source-shift','single-fault'):groups+=['asymmetric']
        base={k:int(row[k]) for k in ('actual_success','actual_goal_xy','resting','lifted','release_authorized','verified','images','moves','tactile_reads','finger_commands','drops','source_shifted')}
        base['n']=1;base['false_verified']=int(row['verified'] and not row['actual_success'])
        base['false_authorized_release']=int(row['release_authorized'] and not row['actual_success'])
        base['unverified_actual_success']=int(row['actual_success'] and not row['verified'])
        base['transport_certificates']=0;base['release_certificates']=0
        checks['trial_rows']+=1
        assert len([e for e in trace if e['kind']=='look'])==row['images']
        assert row['actual_goal_xy']==fits(bbox(row['final']),G)
        assert row['actual_success']==(row['actual_goal_xy'] and row['resting']) # controller always opens before finish
        active_looks=[];pending=None;acq_records={};lift=None;src=[];transfer_ok=0
        for e in trace:
            kind=e['kind']
            if kind=='look':
                t=bbox(e['truth']);raw=e['raw'];rep=e['reported'];base['source_images' if e['phase'].startswith('source') else 'task_images']=base.get('source_images' if e['phase'].startswith('source') else 'task_images',0)+1
                if raw is not None:
                    raw_bad=bool(np.any(np.array(raw['low'])<t[0]-E-TOL) or np.any(np.array(raw['high'])>t[1]+E+TOL) or e['wrong_body_pixels'])
                    base['visible_packets']=base.get('visible_packets',0)+1;base['raw_packet_violations']=base.get('raw_packet_violations',0)+int(raw_bad);base['wrong_body_pixels']=base.get('wrong_body_pixels',0)+e['wrong_body_pixels']
                if e['phase'].startswith('source'):src.append((e['view'],e['phase'],raw))
                else:active_looks.append(e)
            elif kind=='lift-contact':
                lift=e;base['actual_elevated_lift']=int(e['truth']['extent'][0][2]>.10)
            elif kind=='acquisition':
                a=e['record'];ls=active_looks;active_looks=[]
                assert len(ls)==len(a['reports'])==len(a['views'])==len(a['history'])
                assert [z['reported'] for z in ls]==a['reports'] and [z['view'] for z in ls]==a['views']
                assert all(z['phase']==a['phase'] and z['truth']['step']==e['truth']['step'] for z in ls)
                cap=a['cap'];purpose=a['purpose']
                expected_order=[0,1,2,3,4,5] if purpose in ('verify','release') else [4,5,0,1,2,3]
                assert a['views']==expected_order[:len(ls)]
                for i,h in enumerate(a['history']):
                    ref=ref_decision(a['reports'][:i+1],cap,purpose);state,b,nh,nu,ni,rg,delta,el,st,ok=ref;v=h['bound']
                    assert state==v['status'] and (nh,nu,ni)==(v['bounded_hypotheses'],v['unknown_hypotheses'],v['inconsistent_hypotheses'])
                    if b is not None:assert np.allclose(v['box'],b,atol=TOL)
                    else:assert v['box'] is None
                    assert (rg is not None)==h['translation']['certified']
                    if rg is not None:
                        assert np.allclose(h['translation']['range'],rg,atol=TOL) and np.allclose(h['translation']['command'],delta,atol=TOL)
                    assert ok==h['certified'] and el==h['elevated'] and st==h['settled']
                    checks['prefix_replays']+=1
                    if i<len(ls)-1 and mode=='diameter-adaptive' and i>=1:assert not ok and state!='inconsistent'
                assert a['bound']==a['history'][-1]['bound'] and a['translation']==a['history'][-1]['translation'] and a['certified']==a['history'][-1]['certified']
                if mode=='diameter-adaptive' and len(ls)<6:assert len(ls)>=2 and (a['certified'] or a['bound']['status']=='inconsistent')
                else:assert len(ls)==6
                actual=bbox(e['truth']);bad=0
                for z in ls:
                    r=z['reported']
                    if r is not None and (np.any(np.array(r['low'])<actual[0]-E-TOL) or np.any(np.array(r['high'])>actual[1]+E+TOL) or z['wrong_body_pixels']):bad+=1
                legal=bad<=cap and np.all(actual[1]-actual[0]<=D+TOL)
                covered=a['bound']['status']=='bounded' and fits(actual,np.array(a['bound']['box']))
                base['acquisitions']=base.get('acquisitions',0)+1;base['measured_legal_acquisitions']=base.get('measured_legal_acquisitions',0)+int(legal)
                base['measured_illegal_acquisitions']=base.get('measured_illegal_acquisitions',0)+int(not legal)
                base['bounded_acquisitions']=base.get('bounded_acquisitions',0)+int(a['bound']['status']=='bounded')
                base['legal_bounded_cover']=base.get('legal_bounded_cover',0)+int(legal and covered)
                bad_bound=legal and (a['bound']['status']=='inconsistent' or (a['bound']['status']=='bounded' and not covered))
                base['legal_model_exclusions']=base.get('legal_model_exclusions',0)+int(bad_bound)
                if bad_bound:exceptions.append(dict(seed=row['seed'],family=family,mode=mode,phase=a['phase'],kind='legal-model-exclusion'))
                acq_records[a['phase']]=(e,legal,covered)
                # Post-protocol offline minimum among the same 6 static reports,
                # constrained to start with the first camera.
                if mode=='diameter-fixed' and family not in OUT:
                    oracles['snapshots']+=1;best=None
                    for k in range(2,7):
                        for ix in itertools.combinations(range(1,6),k-1):
                            oracles['subset_checks']+=1
                            if ref_decision([a['reports'][i] for i in (0,*ix)],1,purpose)[-1]:best=k;break
                        if best is not None:break
                    oracles['certifiable']+=int(best is not None)
                    oracles['minimum_images_with_cap']=oracles.get('minimum_images_with_cap',0)+(best if best is not None else 6)
                    oracles['fixed_images']+=6
                    first=next((i+1 for i,h in enumerate(a['history']) if i>=1 and (h['certified'] or h['bound']['status']=='inconsistent')),6)
                    oracles['prefix_images']+=first
            elif kind in ('transport-start','release-start'):
                assert pending is None
                pending=e
                if e['certified']:
                    base['transport_certificates' if kind=='transport-start' else 'release_certificates']+=1
                    actual=bbox(e['truth'])
                    b=e['bound'];covered=b['status']=='bounded' and fits(actual,np.asarray(b['box']))
                    base['certificates_true_footprint_covered']=base.get('certificates_true_footprint_covered',0)+int(covered)
                    assert fits(np.asarray(e['predicted']),G)
            elif kind in ('transport-end','release-end'):
                assert pending is not None and pending['kind'].split('-')[0]==kind.split('-')[0] and pending['certified']==e['certified']
                if e['certified']:
                    q=pending['q'] if kind=='transport-end' else [0.,0.];pad=MOVE if kind=='transport-end' else RELEASE
                    point_error=point_motion_error(pending['truth'],e['truth'],q,parts);actual=bbox(e['truth']);before=bbox(pending['truth'])
                    motion=np.maximum(0,np.maximum(before[0]+q-actual[0],actual[1]-before[1]-q))
                    mv=bool(np.any(motion>pad+TOL));predv=not fits(actual,np.array(e['predicted']));goalv=not fits(actual,G)
                    tag='transport' if kind=='transport-end' else 'release'
                    base[tag+'_motion_contract_violations']=base.get(tag+'_motion_contract_violations',0)+int(mv)
                    base[tag+'_predicted_footprint_violations']=base.get(tag+'_predicted_footprint_violations',0)+int(predv)
                    base[tag+'_actual_goal_violations']=base.get(tag+'_actual_goal_violations',0)+int(goalv)
                    if mv or predv or goalv:exceptions.append(dict(seed=row['seed'],family=family,mode=mode,phase=pending.get('phase','release'),kind=tag,motion_error_mm=(motion*1000).tolist(),point_motion_error_mm=(point_error*1000).tolist(),motion_violation=mv,predicted_footprint_violation=predv,actual_goal_violation=goalv))
                    base[tag+'_max_motion_error_mm']=max(base.get(tag+'_max_motion_error_mm',0),float(max(motion)*1000))
                    base[tag+'_max_point_motion_error_mm']=max(base.get(tag+'_max_point_motion_error_mm',0),float(max(point_error)*1000))
                pending=None
        assert pending is None and not active_looks
        if row['lifted']:assert lift is not None
        if row['verified']:assert acq_records['final'][0]['record']['certified']
        paired[row['seed'],family,mode]=dict(source=src,lifted=row['lifted'],actual_success=row['actual_success'],verified=row['verified'],images=row['images'],task_images=base.get('task_images',0))
        for g in groups:
            z=scores[g,mode]
            for k,v in base.items():
                if k.endswith('_max_motion_error_mm') or k.endswith('_max_point_motion_error_mm'):z[k]=max(z[k],v)
                else:z[k]+=v
    out={}
    for (g,m),z in scores.items():out.setdefault(g,{})[m]=dict(z)
    pairs=collections.Counter()
    for seed in data['seeds']:
        for f in data['families']:
            keys=[(seed,f,m) for m in data['modes']]
            r=[paired[k] for k in keys if k in paired]
            if len(r)>1:
                assert all(x['source']==r[0]['source'] and x['lifted']==r[0]['lifted'] for x in r),'paired pre-transport mismatch'
                checks['paired_sources']+=1
            k=(seed,f,'diameter-fixed');l=(seed,f,'diameter-adaptive')
            if k in paired and l in paired and f not in OUT:
                a,b=paired[k],paired[l];pairs['n']+=1
                pairs['adaptive_fewer_images']+=int(b['images']<a['images']);pairs['adaptive_equal_images']+=int(b['images']==a['images']);pairs['adaptive_more_images']+=int(b['images']>a['images'])
                pairs['images_saved']+=a['images']-b['images'];pairs['task_images_saved']+=a['task_images']-b['task_images']
                pairs['adaptive_only_success']+=int(b['actual_success'] and not a['actual_success']);pairs['fixed_only_success']+=int(a['actual_success'] and not b['actual_success'])
    return dict(n=len(data['rows']),scores=out,independent_checks=dict(checks),exceptions=exceptions,paired=dict(pairs),offline_oracle=dict(oracles))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    d=audit(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(d,indent=2)+'\n')
    print(json.dumps({k:d['scores'][k] for k in ('intended-model','negative-controls') if k in d['scores']},indent=2));print(d['independent_checks'],d['paired'],d['offline_oracle'])
