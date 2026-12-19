"""Post-protocol pack/verification utility: preserves all checkpoint numeric traces."""
import argparse,base64,gzip,hashlib,itertools,json,os,platform,subprocess
from pathlib import Path
from temporal_witness_audit import audit

def compact(x):return json.dumps(x,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def keys(d):return list(itertools.product(d['seeds'],d['families'],d['modes'],[0,1]))
def rowkeys(rows):return [(r['seed'],r['family'],r['mode'],r['task']) for r in rows]
SOURCES=('temporal_witness.py','temporal_witness_robot.py','temporal_witness_audit.py','temporal_witness_oracle.py','temporal_witness_pack.py','group_witness.py','group_witness_robot.py','group_witness_audit.py','diameter_task.py','diameter_task_robot.py','diameter_task_audit.py','support_release.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')

def paired(d):
    """Paired task and remote count differences; no hidden same-trajectory assumption."""
    x={(r['seed'],r['family'],r['mode'],r['task']):r for r in d['rows']};res={}
    for f in d['families']:
        for t in [0,1]:
            for m in d['modes']:
                a=[x[s,f,'memory-free',t] for s in d['seeds']]
                b=[x[s,f,m,t] for s in d['seeds']]
                n=dict(n=len(a),both_verified_success=0,baseline_only=0,policy_only=0,neither=0,images_saved=0,range_packets_saved=0,rays_saved=0)
                for i,j in zip(a,b):
                    g=i['actual_success'] and i['verified'];h=j['actual_success'] and j['verified']
                    n['both_verified_success']+=int(g and h);n['baseline_only']+=int(g and not h);n['policy_only']+=int(h and not g);n['neither']+=int(not g and not h)
                    for k,out in [('images','images_saved'),('range_reads','range_packets_saved'),('rays','rays_saved')]:n[out]+=i[k]-j[k]
                res.setdefault(f,{}).setdefault(str(t),{})[m]=n
    return res

def pack(src,dst,log,oracle,label):
    raw=Path(src).read_bytes();d=json.loads(raw);dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    assert rowkeys(d['rows'])==keys(d)
    logb=Path(log).read_bytes();assert [json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    chunks={};rows=[]
    for s in d['seeds']:
        for j in range(0,len(d['families']),2):
            fs=d['families'][j:j+2];rs=[r for r in d['rows'] if r['seed']==s and r['family'] in fs];b=compact(rs)
            name=f'experiment-069-{label}-seed{s}-part{j//2+1}.json.gz.b64'
            (dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
            assert gzip.decompress(base64.b64decode((dst/name).read_text()))==b
            chunks[name]=sha(b);rows.extend(json.loads(b))
    assert rows==d['rows']
    root=Path(__file__).parent
    idx=dict(seeds=d['seeds'],families=d['families'],modes=d['modes'],label=label,audit=audit(d),paired=paired(d),oracle=json.loads(Path(oracle).read_text()),
             evidence_sha256=chunks,original_output_sha256=sha(raw),console_log_sha256=sha(logb),
             source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in SOURCES},
             environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS=os.getenv('OPENBLAS_NUM_THREADS')))
    p=dst/f'experiment-069-{label}-index.json';p.write_bytes(compact(idx)+b'\n');return p

def verify(index):
    p=Path(index);j=json.loads(p.read_text());rows=[]
    for name,h in j['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_text()));assert sha(b)==h;rows.extend(json.loads(b))
    assert rowkeys(rows)==keys(j)
    d=dict(j,rows=rows);assert json.loads(compact(audit(d)))==j['audit'];assert paired(d)==j['paired']
    return len(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--label',choices=['dev','held']);p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle,a.label))
