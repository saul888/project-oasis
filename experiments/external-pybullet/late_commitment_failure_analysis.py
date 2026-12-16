"""Post-hoc diagnostics; do not use to tune or reclassify the frozen 062 test."""
import argparse
import collections
import itertools
import json
import math
from pathlib import Path
from late_commitment_audit import load_results


def diagnose(data):
    out={}
    for mode in data['modes']:
        rs=[r for r in data['rows'] if r['mode']==mode]
        failed=[r for r in rs if not r['success']]
        counts=collections.Counter(r['reason'] for r in failed)
        missing=collections.Counter();accepted_bias=collections.Counter();samples=[]
        for r in rs:
            if mode not in ('adaptive-two-three','full-three'):continue
            batches=[list(v) for k,v in itertools.groupby(r['trace'],key=lambda t:t['type']=='sense') if k]
            batches=[b for b in batches if len(b)>1]
            assert len(batches)==len(r['checks_trace'])
            for c,b in zip(r['checks_trace'],batches):
                name=c['name'];present=sum(name in t['reported'] for t in b)
                tag='failed_trial' if not r['success'] else 'successful_trial'
                if not c['accepted']:
                    reason='fewer_than_two_visible' if present<2 else 'no_agreeing_pair'
                    missing[f'{tag}/{c["phase"]}/{reason}']+=1
                    if len(samples)<12 and not r['success']:
                        samples.append(dict(seed=r['seed'],family=r['family'],phase=c['phase'],present=present,reads=len(b),truth=b[0]['truth'][name][:2],reports=[None if name not in t['reported'] else t['reported'][name]['xyz'][:2] for t in b]))
                else:
                    error=math.dist(c['xy'],b[0]['truth'][name][:2]);accepted_bias[f'{tag}/{c["phase"]}/accepted']+=1
                    accepted_bias[f'{tag}/{c["phase"]}/above_20mm']+=error>.020
        out[mode]=dict(failed=len(failed),terminal_reasons=dict(counts),rejected_check_causes=dict(missing),accepted_bias_counts=dict(accepted_bias),example_rejected_checks=samples)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result');p.add_argument('--output');a=p.parse_args();s=json.dumps(diagnose(load_results(a.result)),indent=2)+'\n'
    if a.output:Path(a.output).write_text(s)
    else:print(s)
