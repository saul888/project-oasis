"""Post-protocol lossless reproducible archive; no policy code."""
import argparse,base64,gzip,hashlib,itertools,json,os,platform,subprocess
from pathlib import Path
from cross_view_witness_audit import replay
from enclosure_witness_pack import SOURCES as PRIOR
SOURCES=('cross_view_witness.py','cross_view_witness_robot.py','cross_view_witness_audit.py','cross_view_witness_test.py','cross_view_witness_pack.py')+PRIOR
def compact(x):return json.dumps(x,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def rowkeys(rows):return [(r['seed'],r['family'],r['mode']) for r in rows]
def keys(d):return list(itertools.product(d['seeds'],d['families'],d['modes']))
def encoded(rs):return base64.b64encode(gzip.compress(compact(rs),mtime=0))+b'\n'
def paired(d):
    x={(r['seed'],r['family'],r['mode']):r for r in d['rows']};out={}
    for f in d['families']:
        for a,b in [('horizontal-071','hybrid-active'),('vertical-only','hybrid-active'),('hybrid-full','hybrid-active')]:
            if a not in d['modes'] or b not in d['modes']:continue
            res=dict(n=0,both_success=0,first_only=0,second_only=0,neither=0,h_queries_saved=0,v_queries_saved=0,h_rays_saved=0,v_rays_saved=0,changed_transport_command=0)
            for s in d['seeds']:
                i,j=x[s,f,a],x[s,f,b];u=i['actual_success'] and i['verified'];v=j['actual_success'] and j['verified']
                res['n']+=1;res['both_success']+=int(u and v);res['first_only']+=int(u and not v);res['second_only']+=int(not u and v);res['neither']+=int(not u and not v)
                for k,label in [('enclosure_queries','h_queries_saved'),('vertical_queries','v_queries_saved'),('enclosure_rays','h_rays_saved'),('vertical_rays','v_rays_saved')]:res[label]+=i[k]-j[k]
                cmds=[next((e['q'] for e in r['trace'] if e['kind']=='transport-start'),None) for r in (i,j)]
                if all(c is not None for c in cmds):res['changed_transport_command']+=int(max(abs(x-y) for x,y in zip(*cmds))>1e-8)
            out.setdefault(f,{})[a+'__'+b]=res
    return out
def pack(src,dst,log,oracle,label,audit):
    raw=Path(src).read_bytes();d=json.loads(raw);assert rowkeys(d['rows'])==keys(d)
    logb=Path(log).read_bytes();assert [json.loads(l[6:]) for l in logb.decode().splitlines() if l.startswith('TRIAL ')]==[{k:v for k,v in r.items() if k not in ('trace','final')} for r in d['rows']]
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True);chunks={};rows=[]
    # Preserve original rows without dropping any traces. Greedy packing below
    # 340 kB per blob. Sequential order and SHA of uncompressed content.
    for s in d['seeds']:
        seq=[r for r in d['rows'] if r['seed']==s];part=0;rs=[];cur=None
        def flush(rs,cur):
            nonlocal part
            part+=1;name=f'experiment-072-{label}-seed{s}-part{part:02d}.json.gz.b64'
            (dst/name).write_bytes(cur);b=gzip.decompress(base64.b64decode(cur));assert b==compact(rs)
            chunks[name]=sha(b);rows.extend(json.loads(b))
        for r in seq:
            add=encoded(rs+[r])
            if len(add)>340000 and rs:flush(rs,cur);rs=[r];cur=encoded(rs)
            else:rs.append(r);cur=add
            assert len(cur)<=340000,('single trace too large',s,r['family'],r['mode'],len(cur))
        if rs:flush(rs,cur)
    assert rows==d['rows'];root=Path(__file__).parent
    idx=dict(seeds=d['seeds'],families=d['families'],modes=d['modes'],label=label,audit=json.loads(Path(audit).read_text()),paired=paired(d),oracle=json.loads(Path(oracle).read_text()),
             evidence_sha256=chunks,original_output_sha256=sha(raw),console_log_sha256=sha(logb),
             source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in SOURCES},
             environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS=os.getenv('OPENBLAS_NUM_THREADS')))
    p=dst/f'experiment-072-{label}-index.json';p.write_bytes(compact(idx)+b'\n');return p
def verify(index):
    p=Path(index);d=json.loads(p.read_text());rows=[]
    for name,h in d['evidence_sha256'].items():
        b=gzip.decompress(base64.b64decode((p.parent/name).read_bytes()));assert sha(b)==h;rows.extend(json.loads(b))
    assert rowkeys(rows)==keys(d);z=dict(d,rows=rows)
    assert json.loads(compact(replay(z)))==d['audit'];assert paired(z)==d['paired']
    return len(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--log');p.add_argument('--oracle');p.add_argument('--audit');p.add_argument('--label',choices=['dev','held']);p.add_argument('--verify',action='store_true');a=p.parse_args()
    print(verify(a.input) if a.verify else pack(a.input,a.dest,a.log,a.oracle,a.label,a.audit))
