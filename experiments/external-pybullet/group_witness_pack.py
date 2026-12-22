"""068 raw numeric trace archive, independent paired and offline subset diagnostics."""
import argparse,base64,gzip,hashlib,itertools,json,platform,subprocess,collections
from pathlib import Path
import numpy as np
from group_witness_audit import audit,OUT,group_reference,G,MOVE,TOL,fits,bbox
def digest(b):return hashlib.sha256(b).hexdigest()
def compact(o):return json.dumps(o,separators=(',',':')).encode()
def carry(r):return next((e for e in r['trace'] if e['kind']=='group-acquisition' and e['record']['phase']=='carry'),None)
def transport(r):return next((e for e in r['trace'] if e['kind']=='transport-end'),None)
def good_transport(r):
    t=transport(r);return t is not None and fits(bbox(t['truth']),G)
def paired(d):
    idx={(r['seed'],r['family'],r['mode']):r for r in d['rows']};z=collections.defaultdict(collections.Counter)
    for s,f in itertools.product(d['seeds'],d['families']):
        for a,b in [('legacy-067','group-adaptive'),('camera-contact','group-adaptive'),('range-contact','group-adaptive'),('group-full','group-adaptive')]:
            x=idx[s,f,a];y=idx[s,f,b]
            for g in [f,'negative-controls' if f in OUT else 'intended-model']:
                v=z[g,a+' vs '+b];v['pairs']+=1
                v['first_only_success']+=int(x['actual_success'] and not y['actual_success']);v['second_only_success']+=int(y['actual_success'] and not x['actual_success'])
                v['both_success']+=int(x['actual_success'] and y['actual_success']);v['both_fail']+=int(not x['actual_success'] and not y['actual_success'])
                for k in ('images','range_reads','rays','pressure_reads','contact_reads','moves'):
                    v['first_'+k]+=x[k];v['second_'+k]+=y[k]
                v['first_correct_transport']+=int(good_transport(x));v['second_correct_transport']+=int(good_transport(y))
                v['second_only_correct_transport']+=int(good_transport(y) and not good_transport(x));v['first_only_correct_transport']+=int(good_transport(x) and not good_transport(y))
    out={}
    for (g,k),v in z.items():out.setdefault(g,{})[k]=dict(v)
    return out
def offline_carry(d):
    """Post-protocol clairvoyant task-sufficient subset on same physical carry snapshot.
    Uses all full-mode packets; not an online baseline and no hardware cost claim.
    """
    idx={(r['seed'],r['family'],r['mode']):r for r in d['rows']};stats=collections.defaultdict(collections.Counter);details=[]
    for s,f in itertools.product(d['seeds'],d['families']):
        x=carry(idx[s,f,'group-full']);y=carry(idx[s,f,'group-adaptive'])
        if x is None or y is None:continue
        assert x['truth']==y['truth'],'different pre-transport physical snapshot'
        a=x['record'];b=y['record'];anchor=a['anchor_record']['packet'];assert a['anchor_record']==b['anchor_record']
        assert a['cam'][:len(b['cam'])]==b['cam'] and a['range'][:len(b['range'])]==b['range']
        sizes=[];checks=0
        if anchor is not None and anchor['zmin']>.12:
            for cm in range(1<<len(a['cam'])):
                c=[v for i,v in enumerate(a['cam']) if cm>>i&1]
                for rm in range(1<<len(a['range'])):
                    r=[v for i,v in enumerate(a['range']) if rm>>i&1]
                    state,bb,*_=group_reference(anchor,c,r,'group');checks+=1
                    if state=='bounded' and np.all(G[0]+MOVE-bb[0]<G[1]-MOVE-bb[1]):sizes.append((len(c),len(r)))
        frontier=sorted(set(q for q in sizes if not any(v!=q and v[0]<=q[0] and v[1]<=q[1] for v in set(sizes))))
        minimum=min((sum(q) for q in frontier),default=None)
        # Additional packets shrink the set; if inconsistent, they may expose
        # model violations. In-model full certainty must cover earlier certificate.
        used=len(b['sequence'])
        if b['certified']:assert minimum is not None and minimum<=used
        item=dict(seed=s,family=f,minimum_packets=minimum,pareto_camera_range=[list(q) for q in frontier],adaptive_packets=used,adaptive_certified=b['certified'],full_certified=a['certified'],checks=checks)
        details.append(item)
        for g in (f,'negative-controls' if f in OUT else 'intended-model'):
            st=stats[g];st['snapshots']+=1;st['subset_checks']+=checks;st['oracle_certifiable']+=int(minimum is not None);st['adaptive_certified']+=int(b['certified']);st['full_certified']+=int(a['certified'])
            st['adaptive_packets']+=used;st['full_packets']+=len(a['sequence'])
            if b['certified']:
                st['adaptive_at_minimum']+=int(used==minimum);st['adaptive_extra_packets_when_certified']+=used-minimum
                st['minimum_on_adaptive_certificates']+=minimum;st['adaptive_packets_on_certificates']+=used
    return dict(groups={g:dict(v) for g,v in stats.items()},details=details)
def pack(src,dst,log,oracle):
    raw=Path(src).read_bytes();d=json.loads(raw);dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    keys=list(itertools.product(d['seeds'],d['families'],d['modes']))
    assert keys==[(r['seed'],r['family'],r['mode']) for r in d['rows']] and len(keys)==len(set(keys))==300
    logb=Path(log).read_bytes()
    assert [json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    chunks={};allrows=[]
    for s in d['seeds']:
        for j in range(0,len(d['families']),3):
            fs=d['families'][j:j+3];rows=[r for r in d['rows'] if r['seed']==s and r['family'] in fs]
            assert len(rows)==len(fs)*len(d['modes'])
            name=f'experiment-068-seed{s}-part{j//3+1}.json.gz.b64'
            b=compact(rows);(dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
            assert gzip.decompress(base64.b64decode((dst/name).read_text()))==b
            chunks[name]=digest(b);allrows.extend(json.loads(b))
    assert allrows==d['rows']
    root=Path(__file__).parent;srcs=('group_witness.py','group_witness_robot.py','group_witness_audit.py','group_witness_oracle.py','group_witness_pack.py','support_release.py','support_release_audit.py','diameter_task.py','diameter_task_robot.py','diameter_task_audit.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    idx={k:v for k,v in d.items() if k!='rows'}
    idx.update(audit=audit(d),paired=paired(d),offline_carry=offline_carry(d),integer_oracle=json.loads(Path(oracle).read_text()),evidence_sha256=chunks,original_output_sha256=digest(raw),console_log_sha256=digest(logb),
               source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in srcs},
               environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    p=dst/'experiment-068-index.json';p.write_text(json.dumps(idx,indent=2)+'\n');return p
def verify(index):
    p=Path(index);j=json.loads(p.read_text());rows=[]
    for name,sha in j['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_text()));assert digest(b)==sha;rows.extend(json.loads(b))
    assert [(r['seed'],r['family'],r['mode']) for r in rows]==list(itertools.product(j['seeds'],j['families'],j['modes']))
    d=dict(j,rows=rows);assert json.loads(json.dumps(audit(d)))==j['audit'];assert paired(d)==j['paired'];assert offline_carry(d)==j['offline_carry']
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle))
