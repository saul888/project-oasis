"""Post-protocol diagnostic: same pre-unload snapshot, pressure geometry ablation."""
import argparse,collections,itertools,json
from pathlib import Path
import numpy as np
from support_release_audit import G,D,E,reference,mandatory_reference,fits
def diag(data):
    ix={(r['seed'],r['family'],r['mode']):r for r in data['rows']}
    stats=collections.defaultdict(collections.Counter);gains=collections.defaultdict(list);details=[]
    def pre(r):return next((e for e in r['trace'] if e['kind']=='supported-acquisition' and e['record']['phase']=='pre-unload'),None)
    def margin(b):return None if b is None else float(min(np.min(b[0]-G[0]),np.min(G[1]-b[1]))*1000)
    for s,f in itertools.product(data['seeds'],data['families']):
        x=pre(ix[s,f,'robust-supported-vision']);y=pre(ix[s,f,'robust-supported'])
        if x is None or y is None:continue
        assert x['truth']==y['truth'],'paired pre-unload physical snapshot mismatch'
        a=x['record'];b=y['record'];p=a['pressure']['packet'];assert a['pressure']==b['pressure']
        # Replay the ablation's *same acquired packets*, not future cameras.
        # Pressure+vision may independently choose an earlier stop.
        v=reference(a['reports'],1);w=mandatory_reference(a['reports'],p)
        nv,nw=v[1],w[1];mv,mw=margin(nv),margin(nw)
        bad_cameras=0
        if p is not None:
            for r in a['reports']:
                if r is not None and np.any(np.maximum(p['high'],r['high'])-np.minimum(p['low'],r['low'])>D+2*E+1e-10):bad_cameras+=1
        # If two cameras conflict with mandatory pressure, their two conflict
        # edges cannot be hit by dropping one camera. This is sufficient, not necessary.
        if bad_cameras>=2:assert w[0]=='inconsistent'
        item=dict(seed=s,family=f,vision_margin_mm=mv,fused_margin_mm=mw,
                  camera_packets_conflicting_with_pressure=bad_cameras,fused_state=w[0],
                  pressure_outside_goal=p is None or not fits(np.array([p['low'],p['high']])+np.array([[-E],[E]]),G),
                  vision_pre_gate=a['certified'],fused_pre_gate=b['certified'],vision_images=len(a['views']),fused_images=len(b['views']))
        details.append(item)
        for g in [f,'negative-controls' if f in ('common-shift','dual-shift','oversize') else 'intended-model']:
            t=stats[g];t['matched_snapshots']+=1;t['vision_gate']+=int(a['certified']);t['fused_gate']+=int(b['certified'])
            t['fused_only']+=int(b['certified'] and not a['certified']);t['vision_only']+=int(a['certified'] and not b['certified'])
            t['pressure_outside_goal']+=int(item['pressure_outside_goal']);t['two_or_more_camera_conflicts']+=int(bad_cameras>=2);t['inconsistent_with_pressure']+=int(w[0]=='inconsistent')
            if mv is not None and mw is not None:gains[g].append(mw-mv)
    out={g:dict(v) for g,v in stats.items()}
    for g,v in gains.items():out[g]['same_packet_margin_gain_mm']=dict(n=len(v),minimum=float(min(v)),median=float(np.median(v)),maximum=float(max(v)))
    return dict(groups=out,details=details)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();r=diag(json.loads(Path(a.input).read_text()))
    Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['groups'],indent=2))
