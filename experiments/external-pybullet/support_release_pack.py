"""067 numeric trace archive, post-protocol paired release diagnostic and replay."""
import argparse,base64,gzip,hashlib,itertools,json,platform,subprocess,collections
from pathlib import Path
import numpy as np
from support_release_audit import audit,drift,OUT
def digest(b):return hashlib.sha256(b).hexdigest()
def compact(o):return json.dumps(o,separators=(',',':')).encode()
def total_release(r):
    start=end=None
    for e in r['trace']:
        if e['kind']=='unload-start' or (e['kind']=='withdraw-start' and start is None):start=e
        if e['kind']=='withdraw-end':end=e
    if start is None or end is None:return None
    return drift(start['truth'],end['truth'])*1000
def paired(d):
    idx={(r['seed'],r['family'],r['mode']):r for r in d['rows']};z=collections.defaultdict(collections.Counter);delta=collections.defaultdict(list)
    for s,f in itertools.product(d['seeds'],d['families']):
        for a,b in [('point-abrupt','point-supported'),('robust-abrupt','robust-supported'),('robust-supported-vision','robust-supported')]:
            x=idx[s,f,a];y=idx[s,f,b];xa=total_release(x);ya=total_release(y)
            for g in [f,'negative-controls' if f in OUT else 'intended-model']:
                k=g,a+' vs '+b;v=z[k];v['pairs']+=1
                v['first_only_success']+=int(x['actual_success'] and not y['actual_success']);v['second_only_success']+=int(y['actual_success'] and not x['actual_success'])
                v['both_success']+=int(x['actual_success'] and y['actual_success']);v['both_fail']+=int(not x['actual_success'] and not y['actual_success'])
                v['first_images']+=x['images'];v['second_images']+=y['images']
                if xa is not None and ya is not None:
                    v['both_release_completed']+=1;v['second_lower_drift']+=int(ya<xa);v['second_higher_drift']+=int(ya>xa)
                    delta[k].append(xa-ya)
    out={}
    for (g,k),v in z.items():
        out.setdefault(g,{})[k]=dict(v)
        if delta[g,k]:out[g][k]['paired_drift_reduction_mm']=dict(median=float(np.median(delta[g,k])),min=float(min(delta[g,k])),max=float(max(delta[g,k])))
    return out
def pack(src,dst,log,oracle):
    raw=Path(src).read_bytes();d=json.loads(raw);dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    keys=list(itertools.product(d['seeds'],d['families'],d['modes']))
    assert keys==[(r['seed'],r['family'],r['mode']) for r in d['rows']] and len(keys)==len(set(keys))==220
    logb=Path(log).read_bytes()
    assert [json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    chunks={};allrows=[]
    for s in d['seeds']:
        for j in range(0,len(d['families']),3):
            fs=d['families'][j:j+3];rows=[r for r in d['rows'] if r['seed']==s and r['family'] in fs]
            assert len(rows)==len(fs)*len(d['modes'])
            name=f'experiment-067-seed{s}-part{j//3+1}.json.gz.b64'
            b=compact(rows);(dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
            assert gzip.decompress(base64.b64decode((dst/name).read_text()))==b
            chunks[name]=digest(b);allrows.extend(json.loads(b))
    assert allrows==d['rows']
    root=Path(__file__).parent;srcs=('support_release.py','support_release_audit.py','support_release_oracle.py','support_release_pack.py','diameter_task.py','diameter_task_robot.py','diameter_task_audit.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    idx={k:v for k,v in d.items() if k!='rows'}
    idx.update(audit=audit(d),paired_post_protocol=paired(d),integer_oracle=json.loads(Path(oracle).read_text()),evidence_sha256=chunks,original_output_sha256=digest(raw),console_log_sha256=digest(logb),
               source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in srcs},
               environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    p=dst/'experiment-067-index.json';p.write_text(json.dumps(idx,indent=2)+'\n');return p
def verify(index):
    p=Path(index);j=json.loads(p.read_text());rows=[]
    for name,sha in j['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_text()));assert digest(b)==sha;rows.extend(json.loads(b))
    assert [(r['seed'],r['family'],r['mode']) for r in rows]==list(itertools.product(j['seeds'],j['families'],j['modes']))
    d=dict(j,rows=rows);assert json.loads(json.dumps(audit(d)))==j['audit'];assert paired(d)==j['paired_post_protocol']
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle))
