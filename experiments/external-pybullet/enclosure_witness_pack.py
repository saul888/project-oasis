"""Post-protocol reproducible numeric trace archive; no policy code."""
import argparse,base64,gzip,hashlib,itertools,json,os,platform,subprocess
from pathlib import Path
from enclosure_witness_audit import replay

def compact(x):return json.dumps(x,separators=(',',':')).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def keys(d):return list(itertools.product(d['seeds'],d['families'],d['modes']))
def rowkeys(rows):return [(r['seed'],r['family'],r['mode']) for r in rows]
SOURCES=('enclosure_witness.py','enclosure_witness_robot.py','enclosure_witness_audit.py','enclosure_witness_test.py','enclosure_witness_pack.py','reference_witness.py','reference_witness_robot.py','reference_witness_audit.py','reference_witness_oracle.py','reference_witness_pack.py','group_witness.py','group_witness_robot.py','group_witness_audit.py','diameter_task.py','diameter_task_robot.py','diameter_task_audit.py','support_release.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')

def paired(d):
    x={(r['seed'],r['family'],r['mode']):r for r in d['rows']};out={}
    for f in d['families']:
        for a,b in [('positive-070','negative-selective'),('negative-single','negative-selective'),('negative-full','negative-selective'),('negative-prefix','negative-selective')]:
            if a not in d['modes'] or b not in d['modes']:continue
            res=dict(n=0,both_success=0,first_only=0,second_only=0,neither=0,queries_saved=0,ref_rays_saved=0,images_saved=0)
            for s in d['seeds']:
                i,j=x[s,f,a],x[s,f,b];g=i['actual_success'] and i['verified'];h=j['actual_success'] and j['verified']
                res['n']+=1;res['both_success']+=int(g and h);res['first_only']+=int(g and not h);res['second_only']+=int(h and not g);res['neither']+=int(not g and not h)
                for k,z in [('enclosure_queries','queries_saved'),('enclosure_rays','rays_saved'),('images','images_saved')]:res[z]+=i[k]-j[k]
            out.setdefault(f,{})[a+'__'+b]=res
    return out
def pack(src,dst,log,oracle,label):
    raw=Path(src).read_bytes();d=json.loads(raw);assert rowkeys(d['rows'])==keys(d)
    logb=Path(log).read_bytes();assert [json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True);chunks={};rows=[]
    for s in d['seeds']:
        for j in range(0,len(d['families']),2):
            fs=d['families'][j:j+2];rs=[r for r in d['rows'] if r['seed']==s and r['family'] in fs];b=compact(rs)
            name=f'experiment-071-{label}-seed{s}-part{j//2+1}.json.gz.b64'
            (dst/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
            assert gzip.decompress(base64.b64decode((dst/name).read_text()))==b
            chunks[name]=digest(b);rows.extend(json.loads(b))
    assert rows==d['rows'];root=Path(__file__).parent
    idx=dict(seeds=d['seeds'],families=d['families'],modes=d['modes'],label=label,audit=replay(d),paired=paired(d),oracle=json.loads(Path(oracle).read_text()),
             evidence_sha256=chunks,original_output_sha256=digest(raw),console_log_sha256=digest(logb),
             source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in SOURCES},
             environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS=os.getenv('OPENBLAS_NUM_THREADS')))
    p=dst/f'experiment-071-{label}-index.json';p.write_bytes(compact(idx)+b'\n');return p
def verify(index):
    p=Path(index);d=json.loads(p.read_text());rows=[]
    for name,h in d['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_text()));assert digest(b)==h;rows.extend(json.loads(b))
    assert rowkeys(rows)==keys(d)
    z=dict(d,rows=rows);assert json.loads(compact(replay(z)))==d['audit'];assert paired(z)==d['paired']
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--label',choices=['dev','held']);p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle,a.label))
