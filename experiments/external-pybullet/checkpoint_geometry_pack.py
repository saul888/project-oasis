"""Archive and verify held-out checkpoint geometry evidence, preserving exact row order."""
import argparse,base64,gzip,hashlib,json,platform,subprocess,math
from pathlib import Path
from collections import defaultdict,Counter
from checkpoint_geometry_audit import audit,inside

def sha(v):return hashlib.sha256(v).hexdigest()

def contracts(data):
    """Post-protocol diagnostic of stated measurement assumptions, not a new success criterion."""
    stats=defaultdict(Counter)
    for r in data['rows']:
        c=r['color'];x=r['truth'][:2];f=r['family']
        for g in [f]+(['broad-model'] if f not in ('oversize','target-only') else [])+(['known-model'] if f in ('nominal','shared-bias','single-view-fault') else []):
            z=stats[g];z['checkpoints']+=1
            z['known_union_covered']+=int(any(inside(b,x) for _,b in r['known_states']))
            for v in r['raw']:
                for name,center,h,field in [(c,x,.045,'broad-target'),(c,x,.025 if c=='red' else .024,'known-target'),('goal',r['reference'],.065,'reference')]:
                    if name not in v:continue
                    z[field+'-visible']+=1
                    z[field+'-violations']+=int(any(v[name]['low'][i]<center[i]-h-.006-1e-8 or v[name]['high'][i]>center[i]+h+.006+1e-8 for i in range(2)))
    return {g:dict(z) for g,z in stats.items()}

def pack(input,dest,log):
    raw=Path(input).read_bytes();data=json.loads(raw);dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    chunks={};rows=[]
    for s in data['seeds']:
        a=[r for r in data['rows'] if r['seed']==s];assert len(a)==len(data['families'])*4
        b=json.dumps(a,separators=(',',':')).encode();name=f'experiment-064-seed{s}.json.gz.b64'
        (dest/name).write_text(base64.b64encode(gzip.compress(b,mtime=0)).decode()+'\n')
        chunks[name]=sha(b);rows.extend(json.loads(gzip.decompress(base64.b64decode((dest/name).read_text()))))
    assert rows==data['rows'];assert len(rows)==len(data['seeds'])*len(data['families'])*4
    assert len({(r['seed'],r['family'],r['phase']) for r in rows})==len(rows)
    assert all(len(r['raw'])==len(r['reports'])==4 for r in rows)
    root=Path(__file__).parent
    paths=('checkpoint_geometry.py','checkpoint_geometry_probe.py','checkpoint_geometry_audit.py','checkpoint_geometry_oracle_test.py','checkpoint_geometry_pack.py','view_geometry.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    idx={k:v for k,v in data.items() if k!='rows'}
    lg=Path(log).read_bytes()
    observed=[x.split(' ',2)[1:] for x in lg.decode().splitlines() if x.startswith('PROBE ')]
    assert observed==[[str(s),f] for s in data['seeds'] for f in data['families']]
    idx.update(audit=audit(data),post_protocol_contract_diagnostic=contracts(data),evidence_sha256=chunks,
       original_output_sha256=sha(raw),console_log_sha256=sha(lg),source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in paths},
       environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    dest=dest/'experiment-064-index.json';dest.write_text(json.dumps(idx,indent=2)+'\n');return dest

def verify(index):
    path=Path(index);idx=json.loads(path.read_text());rows=[]
    for name,digest in idx['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((path.parent/name).read_text()));assert sha(b)==digest;rows.extend(json.loads(b))
    data=dict(idx,rows=rows)
    assert json.loads(json.dumps(audit(data)))==idx['audit'];assert contracts(data)==idx['post_protocol_contract_diagnostic']
    return len(rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('--dest');a.add_argument('--log');a.add_argument('--verify',action='store_true');x=a.parse_args()
    print(verify(x.input) if x.verify else pack(x.input,x.dest,x.log))
