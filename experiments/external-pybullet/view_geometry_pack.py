"""Archive exact probe/task row records as digest-verified per-seed gzip/base64 text."""
import argparse,base64,gzip,hashlib,json,platform,subprocess
from pathlib import Path
from view_geometry_audit import audit_probe,audit_tasks


def sha(x):return hashlib.sha256(x).hexdigest()


def archive(source,dest,prefix,probe,log=None):
    source=Path(source);dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);raw=source.read_bytes();data=json.loads(raw);result=(audit_probe if probe else audit_tasks)(data)
    index={k:v for k,v in data.items() if k!='rows'};chunks={};rows=[]
    for seed in data['seeds']:
        group=[r for r in data['rows'] if r['seed']==seed];payload=json.dumps(group,separators=(',',':')).encode();name=f'{prefix}-seed{seed}.json.gz.b64';path=dest/name;path.write_text(base64.b64encode(gzip.compress(payload,mtime=0)).decode()+'\n');decoded=gzip.decompress(base64.b64decode(path.read_text()));assert decoded==payload;rows.extend(json.loads(decoded));chunks[name]=sha(payload)
    assert rows==data['rows'];root=Path(__file__).parent
    paths=('view_geometry.py','view_geometry_audit.py','view_geometry_pack.py','late_commitment.py','revision.py','unified.py','pilot.py','composition.py','requirements.txt')
    index.update(kind='probe' if probe else 'task',audit=result,evidence_sha256=chunks,original_output_sha256=sha(raw),source_blob_shas={p:subprocess.check_output(['git','hash-object',str(root/p)],text=True).strip() for p in paths},environment=dict(python=platform.python_version(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    if log:
        rawlog=Path(log).read_bytes();index['console_log_sha256']=sha(rawlog)
        if not probe:
            saved=[json.loads(line.split(' ',1)[1]) for line in rawlog.decode().splitlines() if line.startswith('VIEW_TRIAL ')];assert saved==[{k:v for k,v in r.items() if k not in ('trace','checks_trace','config','releases')} for r in rows];index['console_rows_match']=True
    path=dest/f'{prefix}-index.json';path.write_text(json.dumps(index,indent=2)+'\n');return path


def load_archive(path):
    path=Path(path);idx=json.loads(path.read_text());rows=[]
    for name,digest in idx['evidence_sha256'].items():
        raw=gzip.decompress(base64.b64decode((path.parent/name).read_text()));assert sha(raw)==digest;rows.extend(json.loads(raw))
    data={**idx,'rows':rows};assert json.loads(json.dumps((audit_probe if idx['kind']=='probe' else audit_tasks)(data)))==idx['audit'];return data

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--dest');p.add_argument('--prefix');p.add_argument('--probe',action='store_true');p.add_argument('--log');p.add_argument('--verify',action='store_true');a=p.parse_args()
    if a.verify:print('Verified archive rows:',len(load_archive(a.input)['rows']))
    else:print(archive(a.input,a.dest,a.prefix,a.probe,a.log))
