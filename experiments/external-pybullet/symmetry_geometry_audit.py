"""Independent audit of 065 evidence. Uses a conflict hitting-set formulation
rather than estimator subset enumeration; no hidden pose in acquisition replay."""
import argparse,base64,collections,json,math
from pathlib import Path
import numpy as np

SIZE=10000
GRID=.005
HALF=GRID/2
C=np.stack(np.meshgrid(np.arange(.25+HALF,.75,GRID),np.arange(-.35+HALF,.15,GRID),indexing='ij'),axis=-1).reshape(-1,2)
LIMIT=.020
def decode(s):return np.unpackbits(np.frombuffer(base64.b64decode(s),dtype=np.uint8),bitorder='little')[:SIZE].astype(bool)
def encode(a):return base64.b64encode(np.packbits(a,bitorder='little').tobytes()).decode()

def endpoint_mask(row,ids,cap,symmetry=True,guard=False):
    """A cell survives cap-one iff its conflict sets have a common single view.
    Zero conflicts survive either budget; each binary violation requires
    removing i or j. This independently computes exact mask for that abstraction."""
    allowed=np.full(SIZE,sum(1<<i for i in ids),dtype=np.uint16)
    count=np.zeros(SIZE,dtype=np.uint16)
    for i in ids:
        bad=~decode(row['unary'][i]);count+=bad;allowed[bad]&=1<<i
        if guard and not row['reports'][i]['anchor_ok']:count+=1;allowed&=1<<i
    if symmetry:
        for i in ids:
            for j in ids:
                bad=~decode(row['pairs'][i][j]);count+=bad;allowed[bad]&=(1<<i)|(1<<j)
                if guard and not row['guard'][i][j]:count+=1;allowed&=(1<<i)|(1<<j)
    return (count==0) if cap==0 else ((count==0)|(allowed!=0))

def decision(mask):
    q=C[mask]
    if not len(q):return None,None
    lo=q.min(0)-HALF;hi=q.max(0)+HALF;m=(lo+hi)/2
    b=float(np.max(np.sqrt(np.sum((np.abs(q-m)+HALF)**2,axis=1))))
    return m,b

def choose(positions,selected,mask):
    pts=C[mask] if np.any(mask) else C;center=pts.mean(0);v=pts-center
    D=np.asarray(positions)-np.array([*center,.03]);D/=np.linalg.norm(D,axis=1)[:,None]
    span=np.max(pts,axis=0)-np.min(pts,axis=0);axis=0 if span[0]>span[1]+1e-10 else 1
    scores=[(round(abs(float(D[i,axis]))+.80*min(1-float(np.dot(D[i],D[j])) for j in selected),12),-i,i) for i in range(len(positions)) if i not in selected]
    return max(scores)[2]

def audit(data):
    scores=collections.defaultdict(collections.Counter);diag=collections.defaultdict(collections.Counter);checks=collections.Counter()
    for row in data['rows']:
        f=row['family'];truth=np.asarray(row['truth'][:2])
        in_model=f not in ('target-only','coherent-shift','coherent-no-anchor','asymmetric','oversize')
        groups=['all',f,'in-model' if in_model else 'out-of-model']
        if f in ('nominal','rotated','small','large','rectangular','sphere'):groups+=['unoccluded']
        if f in ('occluded-y','occluded-x','combined-occlusion'):groups+=['occluded']
        tcell=np.all(np.abs(C-truth)<=HALF+1e-9,axis=1)
        for g in groups:
            a=diag[g];a['checkpoints']+=1;a['visible_views']+=sum(z['pixels']>0 for z in row['reports'])
            a['visible_pixels']+=sum(z['pixels'] for z in row['reports']);a['wrong_body_pixels']+=sum(z['bad_color_pixels'] for z in row['reports'])
            a['anchor_rejections']+=sum(not z['anchor_ok'] for z in row['reports'])
            a['support_raw_violation_views']+=sum(z['raw_low'] is not None and (np.any(np.asarray(z['raw_low'][:2])<truth-.051-1e-8) or np.any(np.asarray(z['raw_high'][:2])>truth+.051+1e-8)) for z in row['reports'])
            good=[i for i in range(6) if not(f=='single-view-fault' and i==1)]
            if in_model:
                a['good_unary_checks']+=len(good)
                a['good_unary_truth_exclusions']+=sum(not np.any(decode(row['unary'][i])&tcell) for i in good)
                a['good_pair_checks']+=len(good)**2
                a['good_pair_truth_exclusions']+=sum(not np.any(decode(row['pairs'][i][j])&tcell) for i in good for j in good)
                a['good_positive_guard_rejections']+=sum(not row['guard'][i][j] for i in good for j in good)
        for mode,d in row['decisions'].items():
            selected=d['selected'];mask=decode(d['mask']);xy,b=decision(mask)
            assert len(set(selected))==len(selected) and all(0<=i<6 for i in selected)
            assert int(mask.sum())==d['n'] and bool(np.any(tcell&mask))==d['truth_cell'];checks['mask_count_and_truth']+=1
            if b is None:assert not d['certified'] and d['bound'] is None
            else:
                assert np.allclose(xy,d['command'],atol=1e-8) and abs(b-d['bound'])<1e-8
                assert d['certified']==(d['bound']<=LIMIT and (mode!='anchor-gated-task-prefix' or d['anchor_count']>=2))
                checks['bound_recomputations']+=1
            cap=0 if mode=='symmetry-all-zero' else 1;guard=mode.startswith('guarded-') or mode=='anchor-gated-task-prefix';sym=mode!='broad-all'
            if mode=='nominal-all':
                h=(.025 if row['color']=='red' else .024)+.006+HALF
                cnt=np.zeros(SIZE,int)
                for z in row['reports']:
                    pts=np.asarray(z['witnesses'])
                    if len(pts):cnt+=~np.all((C>=pts[:,:2].max(0)-h)&(C<=pts[:,:2].min(0)+h),axis=1)
                expect=cnt<=1
            else:expect=endpoint_mask(row,selected,cap,sym,guard)
            assert np.array_equal(mask,expect),(row['seed'],f,mode);checks['endpoint_cells']+=SIZE
            if 'prefix' in d:
                prefix=[];prev=np.ones(SIZE,bool)
                for z,idx in zip(d['prefix'],selected):
                    need=0 if not prefix else (min(i for i in range(6) if i not in prefix) if mode=='guarded-fixed-prefix' else choose(data['positions'],prefix,prev))
                    # Floating-point near-ties can vary with tiny differences in grid
                    # construction. Report any mismatch rather than silently accepting.
                    assert need==idx,(row['seed'],row['family'],mode,prefix,need,idx)
                    checks['selector_matches']+=1
                    assert z['view']==idx
                    prefix.append(idx);prev=endpoint_mask(row,prefix,1,True,guard);_,bd=decision(prev)
                    assert z['n']==int(prev.sum()) and (bd is None)==(z['bound'] is None)
                    if bd is not None:assert abs(bd-z['bound'])<1e-8
                    if mode=='anchor-gated-task-prefix':
                        ac=sum(row['reports'][i]['anchor_pixels']>=5 and row['reports'][i]['anchor_ok'] for i in prefix)
                        assert z['anchor_count']==ac and z['certified']==(z['geometry_certified'] and ac>=2)
                    if len(prefix)<len(selected) and len(prefix)>=2:assert z['n'] and not z['certified']
                    checks['prefix_steps']+=1
                assert len(prefix)==len(selected)
            for g in groups:
                a=scores[g,mode];a['n']+=1;a['selected_views']+=len(selected)
                a['nonempty']+=int(d['n']>0);a['truth_covered']+=int(d['truth_cell']);a['certified']+=int(d['certified'])
                a['certified_views']+=len(selected)*int(d['certified'])
                if d['certified']:
                    err=math.dist(d['command'],truth)
                    a['actual_violations']+=int(err>LIMIT+1e-8);a['bound_violations']+=int(err>d['bound']+1e-8)
                    a['max_certified_error_mm']=max(a['max_certified_error_mm'],err*1000)
    z={}
    for (g,m),a in scores.items():z.setdefault(g,{})[m]={k:(v.item() if isinstance(v,np.generic) else v) for k,v in a.items()}
    return dict(n=len(data['rows']),seeds=data['seeds'],scores=z,diagnostic={g:{k:(v.item() if isinstance(v,np.generic) else v) for k,v in a.items()} for g,a in diag.items()},independent_checks=dict(checks))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('output');x=a.parse_args()
    d=audit(json.loads(Path(x.input).read_text()));Path(x.output).write_text(json.dumps(d,indent=2)+'\n')
    print(json.dumps({k:d['scores'][k] for k in ['in-model','out-of-model','unoccluded','occluded']},indent=2));print(d['independent_checks'])
