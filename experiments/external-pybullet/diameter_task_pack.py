"""066: archive numeric traces by seed and family group; verify digest and audit."""
import argparse,base64,gzip,hashlib,itertools,json,platform,subprocess
from pathlib import Path
from diameter_task_audit import audit

def digest(b):return hashlib.sha256(b).hexdigest()
def compact(o):return json.dumps(o,separators=(',',':')).encode()
def pack(src,dst,log,oracle):
    raw=Path(src).read_bytes();d=json.loads(raw);dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    keys=[(s,f,m) for s,f,m in itertools.product(d['seeds'],d['families'],d['modes'])]
    assert keys==[(r['seed'],r['family'],r['mode']) for r in d['rows']]
    assert len(keys)==len(set(keys))==144
    logb=Path(log).read_bytes()
    lines=[json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]
    assert lines==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    chunks={};allrows=[]
    for s in d['seeds']:
        for j in range(0,len(d['families']),3):
            fs=d['families'][j:j+3];rows=[r for r in d['rows'] if r['seed']==s and r['family'] in fs]
            assert len(rows)==len(fs)*len(d['modes'])
            name=f'experiment-066-seed{s}-part{j//3+1}.json.gz.b64'
            b=compact(rows);(dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
            assert gzip.decompress(base64.b64decode((dst/name).read_text()))==b
            chunks[name]=digest(b);allrows.extend(json.loads(b))
    assert allrows==d['rows']
    root=Path(__file__).parent
    srcs=('diameter_task.py','diameter_task_robot.py','diameter_task_audit.py','diameter_task_oracle.py','diameter_task_pack.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    idx={k:v for k,v in d.items() if k!='rows'}
    idx.update(audit=audit(d),integer_oracle=json.loads(Path(oracle).read_text()),evidence_sha256=chunks,original_output_sha256=digest(raw),console_log_sha256=digest(logb),
               source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in srcs},
               environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    p=dst/'experiment-066-index.json';p.write_text(json.dumps(idx,indent=2)+'\n');return p

def verify(index):
    p=Path(index);j=json.loads(p.read_text());rows=[]
    for name,sha in j['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_text()));assert digest(b)==sha;rows.extend(json.loads(b))
    assert [(r['seed'],r['family'],r['mode']) for r in rows]==list(itertools.product(j['seeds'],j['families'],j['modes']))
    assert json.loads(json.dumps(audit(dict(j,rows=rows))))==j['audit']
    return len(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle))
