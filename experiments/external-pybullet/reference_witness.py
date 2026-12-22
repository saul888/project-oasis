"""070: absolute, axis-only positive beam witnesses, <=1 bad whole bank.

No negative/free-space inference, no target origin. Each positive beam is an
independent survey-axis coordinate, not the ray's hit coordinate. Missing data
give no constraint; unknown feasible hypotheses prohibit action.
"""
import itertools
from diameter_task import D,EPS,ROUND_PAD,MOVE_PAD,goal_box,translation,contains

def branches(packets,groups):
    out=[]
    for keep in groups:
        axes=[];inconsistent=False
        for a in (0,1):
            p=[r['interval'] for r in packets if r['bank'] in keep and r['axis']==a and r['interval'] is not None]
            if not p:axes.append(None);continue
            lo=min(r[0] for r in p);hi=max(r[1] for r in p)
            if hi-lo>D+2*EPS+ROUND_PAD:inconsistent=True
            axes.append([hi-D-EPS-ROUND_PAD,lo+D+EPS+ROUND_PAD])
        out.append(dict(keep=list(keep),status='inconsistent' if inconsistent else 'unknown' if None in axes else 'bounded',axes=axes))
    return out

def reference_bound(packets,single=False):
    hypotheses=branches(packets,[(0,)] if single else list(itertools.combinations(range(3),2)))
    possible=[r for r in hypotheses if r['status']!='inconsistent']
    axes=[]
    for a in (0,1):
        axes.append([min(r['axes'][a][0] for r in possible),max(r['axes'][a][1] for r in possible)] if possible and all(r['axes'][a] is not None for r in possible) else None)
    status='inconsistent' if not possible else 'unknown' if None in axes else 'bounded'
    box=[[r[0] for r in axes],[r[1] for r in axes]] if status=='bounded' else None
    return dict(status=status,box=box,axes=axes,hypotheses=hypotheses)

def challenge(bound,anchor):
    """Can any surviving good-bank pair also admit reported old anchor XY?
    Only records outright incompatibility; nondetection is not validation."""
    if anchor is None:return False
    possible=[r for r in bound['hypotheses'] if r['status']!='inconsistent']
    if not possible:return False
    # Recover extrema of positive witnesses from hull; then add anchor.
    for r in possible:
        ok=True
        for a,x in enumerate(r['axes']):
            lo=anchor['low'][a];hi=anchor['high'][a]
            if x is not None:
                lo=min(lo,x[1]-D-EPS-ROUND_PAD);hi=max(hi,x[0]+D+EPS+ROUND_PAD)
            if hi-lo>D+2*EPS+ROUND_PAD:ok=False
        if ok:return False
    return True

def need_axis(x,a,purpose,pad):
    if x is None:return True
    g=goal_box()
    if purpose=='translate':return x[1]-x[0]>g[1][a]-g[0][a]-2*MOVE_PAD-1e-9
    return x[0]-pad<g[0][a]+1e-9 or x[1]+pad>g[1][a]-1e-9

def choose_active(remaining,packets,b,purpose,pad,initial):
    # Heuristic only. Count unresolved compatible pairs and favor a tile near
    # the median center of measured bank extrema (or independent encoder/goal).
    centers=[]
    for a in (0,1):
        mids=[]
        for bank in range(3):
            ps=[r['interval'] for r in packets if r['bank']==bank and r['axis']==a and r['interval'] is not None]
            if ps:mids.append((min(v[0] for v in ps)+max(v[1] for v in ps))/2)
        mids.sort()
        centers.append((mids[(len(mids)-1)//2]+mids[len(mids)//2])/2 if mids else initial[a])
    feasible=[r for r in b['hypotheses'] if r['status']!='inconsistent']
    def rank(item):
        bank,a,tile,mid=item
        union_need=need_axis(b['axes'][a],a,purpose,pad)
        local_need=sum(bank in r['keep'] and need_axis(r['axes'][a],a,purpose,pad) for r in feasible)
        incident=sum(bank in r['keep'] for r in feasible)
        return (-int(union_need),-local_need,-incident,abs(mid-centers[a]),bank,a,tile)
    return min(remaining,key=rank)
