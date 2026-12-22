"""Archive numeric constraint records; verify replay and per-seed digests.
Includes explicitly post-protocol paired and clairvoyant subset analysis.
"""
import argparse,base64,collections,gzip,hashlib,itertools,json,platform,subprocess
from pathlib import Path
import numpy as np
from symmetry_geometry_audit import audit,decode,C,HALF,LIMIT

OUT=('target-only','coherent-shift','coherent-no-anchor','asymmetric','oversize')
MODE='anchor-gated-task-prefix'
def digest(b):return hashlib.sha256(b).hexdigest()
def pairs(data):
    stats=collections.defaultdict(collections.Counter)
    for r in data['rows']:
        f=r['family'];d=r['decisions'];groups=['all',f,'in-model' if f not in OUT else 'out-of-model']
        if f in ('rotated','small','large','rectangular','sphere'):groups+=['unfamiliar-unoccluded']
        if f in ('occluded-y','occluded-x','combined-occlusion'):groups+=['occluded']
        for g in groups:
            z=stats[g];z['n']+=1
            a,b=d['guarded-task-prefix'],d['guarded-fixed-prefix'];la,lb=len(a['selected']),len(b['selected'])
            z['task_fewer']+=int(la<lb);z['task_equal']+=int(la==lb);z['task_more']+=int(la>lb)
            z['task_views_saved_vs_fixed']+=lb-la
            z['task_certified_only']+=int(a['certified'] and not b['certified']);z['fixed_certified_only']+=int(b['certified'] and not a['certified'])
            c=d[MODE];z['gate_extra_views']+=len(c['selected'])-la
            z['gate_blocks_geometric_cert']+=int(c.get('geometry_certified',False) and not c['certified'])
            z['full_cert_prefix_abstain']+=int(d['guarded-all-one']['certified'] and not c['certified'])
            z['prefix_cert_full_abstain']+=int(c['certified'] and not d['guarded-all-one']['certified'])
            for m in ['broad-all','nominal-all','guarded-all-one',MODE]:
                v=d[m];z[m+'-certified']+=int(v['certified']);z[m+'-views']+=len(v['selected']);z[m+'-covered']+=int(v['truth_cell'])
    return {k:dict(v) for k,v in stats.items()}

def subset_oracle(data):
    """Clairvoyant minimum anchored subset, fixed start=0; enumerates all subsets.
    Offline diagnostic only; not a fair online baseline, uses future observations.
    """
    stats=collections.defaultdict(collections.Counter)
    for r in data['rows']:
        if r['family'] in OUT:continue
        u=[decode(s) for s in r['unary']];v=[[decode(s) for s in q] for q in r['pairs']]
        # Cache exact good-set intersections; union all exclusions at most one.
        good={}
        def mask(ids):
            ids=tuple(ids)
            if ids not in good:
                if any(not r['reports'][i]['anchor_ok'] for i in ids) or any(not r['guard'][i][j] for i,j in itertools.product(ids,repeat=2)):good[ids]=np.zeros(len(C),bool)
                else:
                    a=np.ones(len(C),bool)
                    for i in ids:a&=u[i]
                    for i,j in itertools.product(ids,repeat=2):a&=v[i][j]
                    good[ids]=a
            return good[ids]
        choices=0;best=None
        for k in range(2,7):
            for tail in itertools.combinations(range(1,6),k-1):
                ids=(0,*tail);choices+=1
                if sum(r['reports'][i]['anchor_pixels']>=5 and r['reports'][i]['anchor_ok'] for i in ids)<2:continue
                a=mask(ids).copy()
                for i in ids:a|=mask(tuple(j for j in ids if j!=i))
                q=C[a]
                if not len(q):continue
                m=(q.min(0)+q.max(0))/2
                b=float(np.max(np.linalg.norm(np.abs(q-m)+HALF,axis=1)))+1e-12
                if b<=LIMIT:
                    best=k;break
            if best is not None:break
        d=r['decisions'][MODE];chosen=len(d['selected'])
        for f in ('in-model',r['family']):
            z=stats[f];z['n']+=1;z['subset_checks']+=choices;z['oracle_certified']+=int(best is not None)
            z['policy_certified']+=int(d['certified']);z['oracle_views_with_cap_on_abstention']+=best if best is not None else 6
            z['policy_views']+=chosen
            if d['certified']:
                assert best is not None and chosen>=best
                z['policy_cert_at_minimum']+=int(chosen==best);z['policy_cert_extra_views_vs_minimum']+=chosen-best
            elif best is not None:z['oracle_only_certified']+=1
    return {k:dict(v) for k,v in stats.items()}

def pack(src,dst,log):
    raw=Path(src).read_bytes();data=json.loads(raw);dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    allrows=[];chunks={}
    for seed in data['seeds']:
        rs=[r for r in data['rows'] if r['seed']==seed];assert len(rs)==len(data['families'])*2
        b=json.dumps(rs,separators=(',',':')).encode()
        name=f'experiment-065-seed{seed}.json.gz.b64';(dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
        q=gzip.decompress(base64.b64decode((dst/name).read_text()));assert q==b
        chunks[name]=digest(q);allrows+=json.loads(q)
    assert allrows==data['rows'];assert len(allrows)==len(data['seeds'])*len(data['families'])*2
    assert len({(r['seed'],r['family'],r['phase']) for r in allrows})==len(allrows)
    logb=Path(log).read_bytes();assert [l.split(' ',2)[1:] for l in logb.decode().splitlines() if l.startswith('PROBE ')]==[[str(s),f] for s in data['seeds'] for f in data['families']]
    root=Path(__file__).parent
    srcs=('symmetry_geometry.py','symmetry_geometry_probe.py','symmetry_geometry_audit.py','symmetry_geometry_projection_test.py','symmetry_geometry_pack.py','checkpoint_geometry_probe.py','checkpoint_geometry.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    idx={k:v for k,v in data.items() if k!='rows'}
    idx.update(audit=audit(data),paired_post_protocol=pairs(data),clairvoyant_post_protocol=subset_oracle(data),
        evidence_sha256=chunks,original_output_sha256=digest(raw),console_log_sha256=digest(logb),
        source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in srcs},
        environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    path=dst/'experiment-065-index.json';path.write_text(json.dumps(idx,indent=2)+'\n');return path

def verify(index):
    path=Path(index);j=json.loads(path.read_text());rows=[]
    for name,sha in j['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((path.parent/name).read_text()));assert digest(b)==sha;rows+=json.loads(b)
    d=dict(j,rows=rows);assert json.loads(json.dumps(audit(d)))==j['audit']
    assert pairs(d)==j['paired_post_protocol'];assert subset_oracle(d)==j['clairvoyant_post_protocol']
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log))
