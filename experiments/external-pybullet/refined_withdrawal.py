"""073: staged dense-ray negative evidence and revocable withdrawal monitor.
A contact witness is a change sentinel, not a bound on target displacement.
"""
import numpy as np
from enclosure_witness_robot import levels as coarse_levels
from enclosure_witness import N,TILE

BURST=4
SUPPORT_MARGIN=.010
OPEN_STEPS=160
MOVE_STEPS=290
def level_plan(b,air):
    # Include the original levels verbatim, then resolve all clear columns
    # on 1mm pitch through public z slab. Use integer mm to deduplicate.
    coarse=[int(round(z*1000)) for z in coarse_levels(b,air)]
    limit=285 if air else 57
    dense=sorted(set(coarse)|set(range(coarse[0],limit)))
    ids=[dense.index(z) for z in coarse]
    return np.array(dense)/1000.,ids

def refined_plan(b,air,n,coarse_hits):
    z,coarse=level_plan(b,air)
    # Coarse hit already implies nonclear; do not refine that column.
    hitcols={i//len(z) for i in coarse_hits}
    refined=[i for i in range(n) if i not in hitcols]
    extra=[i*len(z)+j for i in refined for j in range(len(z)) if j not in coarse]
    return refined,extra

def pressure_ok(read):
    return bool(read is not None and read['packet'] is not None and read['load']>=.12 and not read['robot_contact'])
def guard_decision(baseline,current,margin=SUPPORT_MARGIN):
    if not pressure_ok(baseline) or not pressure_ok(current):return dict(ok=False,reason='support-missing',excursion=None)
    x=baseline['packet'];y=current['packet']
    excursion=max(0.,*(min(y['low'][a]-x['low'][a],y['high'][a]-x['high'][a]) for a in (0,1)),*(min(x['low'][a]-y['low'][a],x['high'][a]-y['high'][a]) for a in (0,1)))
    return dict(ok=bool(excursion<=margin+1e-9),reason='ok' if excursion<=margin+1e-9 else 'support-shift',excursion=float(excursion))

HEIGHT_ACTIVATE=.17
HEIGHT_CHANGE_MM=4
HEIGHT_GRID=(.32,.04,.01,32)
def height_decision(baseline,current):
    """Sparse positive 1mm-quantized depth profile over public goal grid.
    A change sentinel; does not estimate actual object pose or certify drift.
    """
    if baseline is None:return dict(ok=True,reason='not-active',changed=0,peak_mm=0)
    if not baseline or current is None or not current:return dict(ok=False,reason='height-missing',changed=None,peak_mm=None)
    a=dict(baseline);b=dict(current);changed=sum(abs(a.get(i,0)-b.get(i,0))>=HEIGHT_CHANGE_MM for i in set(a)|set(b))
    peak=abs(max(a.values())-max(b.values()))
    ok=changed<2 and peak<3
    return dict(ok=ok,reason='ok' if ok else 'height-change',changed=changed,peak_mm=peak)
