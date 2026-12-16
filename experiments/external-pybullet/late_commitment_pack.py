"""Package complete evidence in digest-verified seed chunks for review via GitHub."""
import argparse
import base64
import gzip
import hashlib
import json
import platform
import subprocess
from pathlib import Path
from late_commitment_audit import audit, load_results
from late_commitment_failure_analysis import diagnose


def pack(source,dest,prefix,log=None):
    source=Path(source);dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    raw=source.read_bytes();data=json.loads(raw);results=audit(data)
    digest=lambda b:hashlib.sha256(b).hexdigest()
    evidence=[];hashes={}
    for seed in data['seeds']:
        filename=f'{prefix}-seed{seed}.json.gz.b64'
        content=json.dumps([r for r in data['rows'] if r['seed']==seed],separators=(',',':')).encode()
        (dest/filename).write_text(base64.b64encode(gzip.compress(content,mtime=0)).decode()+'\n')
        evidence.append(filename);hashes[filename]=digest(content)
    index={k:v for k,v in data.items() if k!='rows'}
    root=Path(__file__).parent
    sources=['late_commitment.py','late_commitment_audit.py','late_commitment_failure_analysis.py','late_commitment_geometry_test.py','late_commitment_pack.py','pilot.py','unified.py','revision.py','composition.py','requirements.txt']
    index.update(evidence_files=evidence,evidence_sha256=hashes,original_output_sha256=digest(raw),audit=results,failure_analysis=diagnose(data),
                 source_blob_shas={f:subprocess.check_output(['git','hash-object',str(root/f)],text=True).strip() for f in sources},
                 environment=dict(python=platform.python_version(),node=subprocess.check_output(['node','--version'],text=True).strip(),platform=platform.system()+' '+platform.machine(),pybullet='3.2.7',numpy='1.26.4',OPENBLAS_NUM_THREADS='1'))
    if log is not None:
        log=Path(log);logged=[json.loads(l.split(' ',1)[1]) for l in log.read_text().splitlines() if l.startswith('LATE_TRIAL ')]
        assert logged==[{k:v for k,v in r.items() if k not in ('trace','checks_trace','config','releases')} for r in data['rows']]
        index['console_log_sha256']=digest(log.read_bytes());index['console_rows_match']=True
    path=dest/f'{prefix}-index.json';path.write_text(json.dumps(index,indent=2)+'\n')
    assert load_results(path)['rows']==data['rows'];assert audit(load_results(path))==results
    return path

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--dest',required=True);p.add_argument('--prefix',required=True);p.add_argument('--log');a=p.parse_args();print(pack(a.source,a.dest,a.prefix,a.log))
