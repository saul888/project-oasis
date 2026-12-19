"""Independent numerical trace replay; exhaustive (not DP) fault histories.
Uses 068 independent geometric reference, not production temporal code.
"""
import argparse,collections,itertools,json
from pathlib import Path
import numpy as np
from group_witness_audit import group_reference,legal_packet,drift
from diameter_task_audit import G,D,E,MOVE,TOL,bbox,fits
from temporal_witness_oracle import enumerate_costs # pure enumeration; no production calls in reference

GS=['camera','range']
PHASES=['carry','arrival','pre-unload','withdraw','final']
PERSIST={'clean','persistent-camera','persistent-range','persistent-clutter'}
ONE={'camera-to-range','range-to-camera','within-switch','subtle-switch'}
def expected(f,t,ph):
    if ph.startswith('source'):return [0.,0.,0.]
    if f=='persistent-camera' or (f in ('camera-to-range','subtle-switch') and t==0) or (f=='range-to-camera' and t==1) or (f=='within-switch' and t==0 and ph=='carry') or (f=='alternating' and (t*5+PHASES.index(ph))%2==0) or (f=='common-mode' and t==0):return [.16,0.,0.]
    if f=='persistent-range' or (f=='camera-to-range' and t==1) or (f=='range-to-camera' and t==0) or f=='within-switch' or f=='alternating':return [0.,.16,0.]
    if f=='subtle-switch':return [0.,.075,0.]
    if f=='common-mode':return [.16,.16,.16]
    return [0.,0.,0.]
def prefix_prior(hist,k):
    if k is None:return [0,0]
    return enumerate_costs(hist+[(True,True)],k)
def check_box(v,branches,prior,anchor):
    good=[(i,b) for i,b in enumerate(branches) if prior[i] is not None and b[1] is not None]
    feasible=[GS[i] for i,_ in good]
    boxes=np.array([b[1] for _,b in good]) if good else None
    b=np.array([boxes[:,0].min(0),boxes[:,1].max(0)]) if good else None
    status='unknown' if anchor is None else 'bounded' if good else 'inconsistent'
    assert v['status']==status and v['feasible_groups']==feasible
    assert v['hypotheses']==sum(q[3] for _,q in good)
    assert v['inconsistent_hypotheses']==sum(q[4] for i,q in enumerate(branches) if prior[i] is not None)
    if b is not None:assert np.allclose(v['box'],b,atol=TOL)
    else:assert v['box'] is None
    return b,[prior[i] if GS[i] in feasible else None for i in range(2)],status

def audit(data):
    scores=collections.defaultdict(collections.Counter);counts=collections.Counter();seqstats=collections.defaultdict(collections.Counter);errors=[];mem={};pair={};groupdrifts=collections.defaultdict(list)
    for r in data['rows']:
        s,f,m,t=[r[k] for k in ('seed','family','mode','task')];key=(s,f,m);K={'temporal-0':0,'temporal-1':1}.get(m)
        hist,truehist,prev=mem.get(key,([],[],[]));assert t==0 or key in mem
        groups=['all',f,'persistent' if f in PERSIST else 'one-switch' if f in ONE else f+'-control']
        if f!='common-mode':groups+=['local-model']
        if f in PERSIST or K!=0 and f in ONE or K is None and f=='alternating':groups+=['declared-model']
        q=collections.Counter(n=1)
        for name in ('actual_success','verified','release_authorized','withdrawal_authorized','lifted','images','range_reads','rays','contact_reads','pressure_reads','moves','source_shifted','drops'):q[name]=int(r[name])
        q['true_verified']=int(r['actual_success'] and r['verified'] and r['release_authorized'] and r['withdrawal_authorized'])
        q['false_verified']=int(r['verified'] and not r['actual_success'])
        assert r['actual_goal_xy']==fits(bbox(r['final']),G)
        assert r['resting']==(abs(r['final']['extent'][0][2])<=.009 and np.linalg.norm(r['final']['velocity'])<.035)
        assert not r['actual_success'] or r['actual_goal_xy'] and r['resting']
        tr=r['trace'];src=[];remote=[];contact=pressure=None;last=None;transport=unload=withdraw=None;phase_count=0
        for event,count_field in [('look','images'),('range-look','range_reads'),('contact-witness','contact_reads'),('pressure','pressure_reads')]:assert sum(e['kind']==event for e in tr)==r[count_field]
        assert sum(e['rays'] for e in tr if e['kind']=='range-look')==r['rays']
        def endpoint(kind,start,end,pad,shift=(0.,0.)):
            d=drift(start['truth'],end['truth'],shift);a=bbox(start['truth']);b=bbox(end['truth'])
            q[kind+'_endpoints']+=1
            for gg in groups:groupdrifts[gg,m,kind].append(d*1000)
            goalbad=not fits(b,G);motionbad=d>pad+TOL;predictionbad=not fits(b,np.array(start['predicted']));excluded=not fits(a,np.array(start['bound']['box']))
            assert start['certified'] and fits(np.array(start['predicted']),G)
            for k,v in [('goal_bad',goalbad),('drift_bad',motionbad),('prediction_bad',predictionbad),('initial_exclusion',excluded)]:q[kind+'_'+k]+=int(v)
            if any((goalbad,motionbad,predictionbad,excluded)):errors.append(dict(seed=s,family=f,mode=m,task=t,stage=kind,drift_mm=d*1000,goal_bad=goalbad,drift_bad=motionbad,prediction_bad=predictionbad,initial_exclusion=excluded))
        for e in tr:
            typ=e['kind'];truth=bbox(e['truth'])
            if typ in ('look','range-look'):
                iscam=typ=='look';idx=0 if iscam else 1;wrong=e['wrong_body_pixels' if iscam else 'wrong_hits']
                dx=expected(f,t,e['phase'])[idx];assert e['injected']==[dx,0.]
                if e['raw'] is not None:
                    v=e['reported'];assert v is not None
                    assert np.allclose(np.array(v['low'])-e['raw']['low'],[dx,0.],atol=TOL)
                    assert np.allclose(np.array(v['high'])-e['raw']['high'],[dx,0.],atol=TOL)
                    q[('camera' if iscam else 'range')+'_raw_bad']+=int(not legal_packet(e['raw'],truth,wrong))
                else:assert e['reported'] is None
                if e['phase'].startswith('source'):src.append((e['phase'],e['view'],e['raw']));q['source_images']+=1
                else:remote.append(e)
            elif typ=='contact-witness':
                contact=e;p=e['reported']['packet'];pts=np.array(e['reported']['cells'])
                if p is not None:
                    assert min(e['reported']['loads'])>.05 and len(pts)
                    assert np.allclose(p['low'],pts[:,:2].min(0)) and np.allclose(p['high'],pts[:,:2].max(0))
                    assert np.isclose(p['zmin'],pts[:,2].min())
            elif typ=='pressure':
                pressure=e;rr=e['reported'];p=rr['packet'];assert abs(sum(v for _,v in rr['cells'])-rr['load'])<1e-8
                if p is not None:
                    pts=np.array([v for v,_ in rr['cells']]);assert rr['load']>=.12 and not rr['robot_contact']
                    assert np.allclose(p['low'],pts.min(0)) and np.allclose(p['high'],pts.max(0))
            elif typ=='temporal-acquisition':
                a=e['record'];ph=a['phase'];assert ph==PHASES[phase_count];phase_count+=1
                ar=contact if a['air'] else pressure;assert ar is not None and ar['reported']==a['anchor_record'] and ar['truth']['step']==e['truth']['step']
                anchor=ar['reported']['packet'];assert all(x['phase']==ph and x['truth']['step']==e['truth']['step'] for x in remote)
                seq=[['camera',x['view']] if x['kind']=='look' else ['range',x['direction']] for x in remote]
                assert seq==a['sequence'] and len(a['history'])==1+len(seq)
                assert a['cam']==[x['reported'] for x in remote if x['kind']=='look'] and a['range']==[x['reported'] for x in remote if x['kind']=='range-look']
                prior=prefix_prior(hist,K);assert a['prior']==prior and a['previous']==prev
                corder=[4,5,0,1,2,3] if a['air'] else list(range(6))
                order=[z for i in range(6) for z in ([['range',i],['camera',corder[i]]] if i<4 else [['camera',corder[i]]])]
                if m=='priority-memory' and len(prev)==1:order.sort(key=lambda x:x[0]==prev[0])
                cc=[];rr=[];ix=0;camera_bad=range_bad=0
                anchor_legal=anchor is not None and legal_packet(anchor,truth,ar['wrong_contacts'])
                size_ok=np.all(truth[1]-truth[0]<=D+TOL)
                q['anchor_bad']+=int(not anchor_legal);q['diameter_bad']+=int(not size_ok)
                # Schedule-declared good groups, independent of missing samples.
                ca,ra,aa=expected(f,t,ph);design_good=[ca==0.,ra==0. and f!='persistent-clutter']
                legal_mask=[False,False]
                for i,h in enumerate(a['history']):
                    if i:
                        x=remote[i-1]
                        if x['kind']=='look':cc.append(x['reported']);camera_bad+=int(not legal_packet(x['reported'],truth,x['wrong_body_pixels']))
                        else:rr.append(x['reported']);range_bad+=int(not legal_packet(x['reported'],truth,x['wrong_hits']))
                    branches=[group_reference(anchor,cc,rr,g) for g in GS]
                    b,c,status=check_box(h['bound'],branches,prior,anchor);assert c==h['costs']
                    anchor_ok=anchor is not None and (anchor['zmin']>.12 if a['air'] else fits(np.array([anchor['low'],anchor['high']])+np.array([[-E],[E]]),G))
                    rg=None
                    if b is not None:
                        lo=G[0]+MOVE-b[0];hi=G[1]-MOVE-b[1]
                        if np.all(lo<hi):rg=np.array([lo,hi])
                    ok=bool(anchor_ok and (rg is not None if a['purpose']=='translate' else b is not None and fits(b+np.array([[-a['pad']],[a['pad']]]),G)))
                    assert h['anchor_ok']==anchor_ok and h['certified']==ok and h['translation']['certified']==(rg is not None)
                    if rg is not None:assert np.allclose(h['translation']['range'],rg,atol=TOL) and np.allclose(h['translation']['command'],rg.mean(0),atol=TOL)
                    if i<len(seq):
                        assert not ok and status!='inconsistent' and anchor is not None
                        if m!='memory-free':
                            while ix<len(order) and order[ix][0] not in h['bound']['feasible_groups']:ix+=1
                        assert ix<len(order) and order[ix]==seq[i];ix+=1
                    elif not ok and status!='inconsistent' and anchor is not None:
                        assert all(m!='memory-free' and x[0] not in h['bound']['feasible_groups'] for x in order[ix:])
                    legal_mask=[bool(anchor_legal and size_ok and aa==0. and d and good) for d,good in zip(design_good,[camera_bad<=1,range_bad==0])]
                    path=any(x is not None for x in enumerate_costs(truehist+[legal_mask],K)) if K is not None else any(legal_mask)
                    excl=b is None or not fits(truth,b)
                    counts['prefixes']+=1;counts['legal_temporal_prefixes']+=int(path);counts['legal_temporal_exclusions']+=int(path and excl)
                    assert not(path and excl),('in-contract exclusion',s,f,m,t,ph,i)
                assert all(a[k]==a['history'][-1][k] for k in ('bound','costs','translation','certified','anchor_ok'))
                hist.append(tuple(b[1] is not None for b in branches));truehist.append(legal_mask)
                current=[GS[i] for i in range(2) if c[i] is not None]
                if len(current)==1:prev=current
                elif not current:prev=[]
                q['acquisitions']+=1;q['legal_temporal_acquisitions']+=int(path)
                q['local_legal_acquisitions']+=int(any(legal_mask));q['excluded_truth']+=int(excl);q['certified_excluded_truth']+=int(ok and excl)
                q['anchor_only_certificates']+=int(ok and not seq);q['remote_packets']+=len(seq);q['single_prior']+=int(sum(x is not None for x in prior)==1)
                q['contradictions']+=int(status=='inconsistent')
                if ok and excl:errors.append(dict(seed=s,family=f,mode=m,task=t,stage=ph,certified_excluded_truth=True,declared_path=path))
                remote=[];last=a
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
        assert not remote and transport is None and withdraw is None
        assert not r['verified'] or last['phase']=='final' and last['certified']
        assert not r['release_authorized'] or any(e['kind']=='unload-start' for e in tr)
        assert not r['withdrawal_authorized'] or any(e['kind']=='withdraw-start' for e in tr)
        q['full_measured_contract']=int(q['true_verified'] and q['legal_temporal_acquisitions']==q['acquisitions'] and not q['certified_excluded_truth'] and not any(q[k+'_'+v] for k in ('transport','withdraw','total_release') for v in ('goal_bad','drift_bad','prediction_bad','initial_exclusion')))
        mem[key]=hist,truehist,prev;pair[s,f,m,t]=src
        for gg in groups:
            scores[gg,m].update(q);scores[gg+'-task'+str(t),m].update(q)
        seqstats[key].update(q);counts['trials']+=1
    # Verify paired physical initial/source measurements across policies.
    for s,f,t in itertools.product(data['seeds'],data['families'],[0,1]):
        v=[pair[s,f,m,t] for m in data['modes'] if (s,f,m,t) in pair];assert all(x==v[0] for x in v);counts['paired_sources']+=int(bool(v))
    sequence_scores=collections.defaultdict(collections.Counter)
    for (s,f,m),q in seqstats.items():
        g=['all',f,'persistent' if f in PERSIST else 'one-switch' if f in ONE else f+'-control']
        for gg in g:
            sequence_scores[gg,m].update(sequences=1,both_true_verified=int(q['true_verified']==2),both_full_contract=int(q['full_measured_contract']==2))
    def nested(d):
        out={}
        for (g,m),v in d.items():out.setdefault(g,{})[m]=dict(v)
        return out
    o=nested(scores)
    for (g,m,k),v in groupdrifts.items():o[g][m][k+'_drift_mm']=dict(n=len(v),max=float(max(v)),median=float(np.median(v)))
    return dict(scores=o,sequence_scores=nested(sequence_scores),checks=dict(counts),exceptions=errors)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src');p.add_argument('dst');a=p.parse_args();o=audit(json.loads(Path(a.src).read_text()));Path(a.dst).write_text(json.dumps(o,indent=2)+'\n');print(o['checks'])
