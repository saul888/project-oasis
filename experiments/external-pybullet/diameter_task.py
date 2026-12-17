"""066: origin-free task containment from positive coordinate witnesses.

The model is a nonempty arbitrary compact target whose axis-wise occupied
extent is at most D. Good reports are positive coordinate witnesses accurate to
eps, not complete silhouettes. No symmetry, named shape, or hidden origin.
One whole bad view packet per stationary acquisition unless stated otherwise.
"""
import itertools
import math

D=.105
EPS=.006
ROUND_PAD=1e-12
REFERENCE=(.48,.20)
GOAL_HALF=.140
MOVE_PAD=.035
RELEASE_PAD=.055
FOOTPRINT_LIMIT=(.28,.28)

def subset_bound(reports,d=D,eps=EPS):
    """Exact hull for the axis-wise necessary abstraction (real arithmetic).
    A missing packet supplies no constraint. Unknown differs from inconsistent.
    """
    seen=[r for r in reports if r is not None]
    if not seen:return 'unknown',None
    low=[min(r['low'][i] for r in seen) for i in (0,1)]
    high=[max(r['high'][i] for r in seen) for i in (0,1)]
    if any(b-a>d+2*eps+ROUND_PAD for a,b in zip(low,high)):return 'inconsistent',None
    # All occupied points must lie within D of every actual witness along each axis.
    return 'bounded',([b-d-eps-ROUND_PAD for b in high],[a+d+eps+ROUND_PAD for a in low])

def footprint(reports,cap=1,d=D,eps=EPS):
    if cap<0 or int(cap)!=cap:raise ValueError('invalid cap')
    boxes=[];unknown=0;inconsistent=0
    for e in range(min(cap,len(reports))+1):
        for drop in itertools.combinations(range(len(reports)),e):
            status,b=subset_bound([r for i,r in enumerate(reports) if i not in drop],d,eps)
            if status=='unknown':unknown+=1
            elif status=='inconsistent':inconsistent+=1
            else:boxes.append(b)
    status='unknown' if unknown else 'bounded' if boxes else 'inconsistent'
    hull=([min(b[0][i] for b in boxes) for i in (0,1)],[max(b[1][i] for b in boxes) for i in (0,1)]) if status=='bounded' else None
    return dict(status=status,box=hull,bounded_hypotheses=len(boxes),unknown_hypotheses=unknown,inconsistent_hypotheses=inconsistent)

def goal_box(center=REFERENCE,half=GOAL_HALF):
    return ([x-half for x in center],[x+half for x in center])

def translation(bound,goal,pad=MOVE_PAD):
    """All translations q whose post-transport support is inside goal, given
    post-action occupied extent is contained in pre-action extent plus q and pad.
    Exact robust translation interval for the abstract footprint hull; no point correspondence required.
    """
    if bound['status']!='bounded':return dict(certified=False,range=None,command=None)
    b=bound['box']
    lo=[g+pad-x+ROUND_PAD for g,x in zip(goal[0],b[0])]
    hi=[g-pad-x-ROUND_PAD for g,x in zip(goal[1],b[1])]
    if any(a>c for a,c in zip(lo,hi)):return dict(certified=False,range=None,command=None)
    return dict(certified=True,range=[lo,hi],command=[(a+c)/2 for a,c in zip(lo,hi)])

def contains(bound,goal,pad=0.):
    return bool(bound['status']=='bounded' and all(a-pad>=g-1e-10 and b+pad<=h+1e-10 for a,b,g,h in zip(bound['box'][0],bound['box'][1],goal[0],goal[1])))

def occupied_contained(box,container,tol=1e-8):
    return bool(all(a>=g-tol and b<=h+tol for a,b,g,h in zip(box[0],box[1],container[0],container[1])))

def predicted_footprint(bound,q,pad):
    if bound['status']!='bounded':return None
    return ([x+y-pad for x,y in zip(bound['box'][0],q)],[x+y+pad for x,y in zip(bound['box'][1],q)])
