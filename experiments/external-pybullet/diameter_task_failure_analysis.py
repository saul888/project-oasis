"""Post-protocol diagnostic; no controller updates or counterfactual success claim."""
import argparse,collections,json
from pathlib import Path
import numpy as np
from diameter_task_audit import G,RELEASE,reference,bbox,point_motion_error
def summary(v):
    if not v:return None
    return dict(n=len(v),minimum=float(min(v)),median=float(np.median(v)),maximum=float(max(v)))
def analyze(data):
    stats=collections.defaultdict(list);reasons=collections.defaultdict(collections.Counter)
    for r in data['rows']:
        if r['family'] in ('common-shift','oversize'):continue
        m=r['mode'];reasons[m][r['reason']]+=1
        best=[];width=[];start=None
        for e in r['trace']:
            if e['kind']=='acquisition':
                a=e['record']
                if a['purpose']!='release':continue
                _,b,*_=reference(a['reports'],a['cap'])
                if b is None or not a['settled']:continue
                best.append(1000*float(min(np.min(b[0]-G[0]),np.min(G[1]-b[1]))))
                width.append(1000*float(max(b[1]-b[0])+2*RELEASE))
            elif e['kind']=='release-start':start=e
            elif e['kind']=='release-end':
                assert start is not None
                before=bbox(start['truth']);after=bbox(e['truth'])
                drift=max(0,float(np.max(np.maximum(before[0]-after[0],after[1]-before[1]))))*1000
                stats[m,'actual_release_drift_mm'].append(drift)
                start=None
        if best:stats[m,'best_observed_centered_release_margin_mm'].append(max(best))
        if width:stats[m,'minimum_square_side_even_with_perfect_recentering_mm'].append(min(width))
    out={}
    for (m,k),v in stats.items():out.setdefault(m,{})[k]=summary(v)
    for m,r in reasons.items():out.setdefault(m,{})['terminal_reasons']=dict(r)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    r=analyze(json.loads(Path(a.input).read_text()));Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
