"""064: set-valued checkpoint geometry with shared translation and cumulative bad-view budget.

Only report extrema, stated support/registration bounds and declared transitions enter
the estimator. All boxes are closed. Coordinates are metres, XY only.
"""
from itertools import combinations
import math

WORKSPACE=((.25,-.35),(.75,.15))
REFERENCE=(.48,.20)
REFERENCE_SUPPORT=.065
POINT_ERROR=.006
BIAS_BOUND=.08
BROAD_SUPPORT=.045
TOL=.020
ROUND_PAD=1e-12  # outward numerical padding; not an additional physical error allowance

def intersect(a,b):
    if a is None or b is None:return None
    lo=tuple(max(x,y) for x,y in zip(a[0],b[0])); hi=tuple(min(x,y) for x,y in zip(a[1],b[1]))
    return (lo,hi) if all(x<=y for x,y in zip(lo,hi)) else None

def expand(b,d):
    return (tuple(x-y-ROUND_PAD for x,y in zip(b[0],d)),tuple(x+y+ROUND_PAD for x,y in zip(b[1],d)))

def contains(a,b):
    return all(x<=y for x,y in zip(a[0],b[0])) and all(x>=y for x,y in zip(a[1],b[1]))

def midpoint(b):
    return tuple((a+c)/2 for a,c in zip(*b))

def hull(boxes):
    bs=list(boxes)
    if not bs:return None
    return (tuple(min(b[0][i] for b in bs) for i in range(2)),tuple(max(b[1][i] for b in bs) for i in range(2)))

def command_bound(boxes,command):
    b=hull(boxes)
    if b is None:return None
    return math.hypot(*(max(abs(x-b[0][i]),abs(x-b[1][i])) for i,x in enumerate(command)))+ROUND_PAD

def support_box(report,radius):
    # Necessary condition: max observed point - support <= center <= min point + support.
    h=radius+POINT_ERROR
    b=(tuple(x-h-ROUND_PAD for x in report['high']),tuple(x+h+ROUND_PAD for x in report['low']))
    return b if all(a<=c for a,c in zip(*b)) else None

def observation_box(views,color,radius,calibrate=True):
    """Projection of the joint feasible set (u=x+b,b), in this box abstraction.
    Good reports constrain u and b separately; missing masks impose no constraint.
    Bias is constant across the selected views at a checkpoint, not between checkpoints.
    """
    z=BIAS_BOUND if calibrate else 0.
    b=((-z,-z),(z,z))
    u=expand(WORKSPACE,(z,z))
    for v in views:
        if color in v:u=intersect(u,support_box(v[color],radius))
        if calibrate and 'goal' in v:
            r=support_box(v['goal'],REFERENCE_SUPPORT)
            b=intersect(b,None if r is None else (tuple(x-y-ROUND_PAD for x,y in zip(r[0],REFERENCE)),tuple(x-y+ROUND_PAD for x,y in zip(r[1],REFERENCE))))
        if u is None or b is None:return None
    return intersect(WORKSPACE,(tuple(x-y-ROUND_PAD for x,y in zip(u[0],b[1])),tuple(x-y+ROUND_PAD for x,y in zip(u[1],b[0]))))

def hypotheses(views,color,radius,error_cap,calibrate=True):
    """All possible sets of declared-bad view pairs; costs are exclusions, not measured faults."""
    result=[]
    for e in range(min(error_cap,len(views))+1):
        for drop in combinations(range(len(views)),e):
            b=observation_box([v for i,v in enumerate(views) if i not in drop],color,radius,calibrate)
            if b is not None:result.append((e,b))
    return prune(result)

def prune(items):
    """Larger box with no greater expense dominates the smaller box forever."""
    out=[]
    for e,b in sorted(items,key=lambda x:x[0]):
        if any(f<=e and contains(c,b) for f,c in out):continue
        out=[(f,c) for f,c in out if not(e<=f and contains(b,c))]
        out.append((e,b))
    return out

class Tracker:
    def __init__(self,cap):
        if not isinstance(cap,int) or cap<0:raise ValueError('nonnegative integer cap required')
        self.cap=cap;self.states=[(0,WORKSPACE)]
    def predict(self,d):
        if len(d)!=2 or any(x<0 for x in d):raise ValueError('invalid drift')
        self.states=prune([(e,c) for e,b in self.states if (c:=intersect(WORKSPACE,expand(b,d))) is not None])
    def observe(self,views,color,radius,calibrate=True):
        hs=hypotheses(views,color,radius,self.cap,calibrate)
        self.states=prune([(e+f,c) for e,b in self.states for f,q in hs
                           if e+f<=self.cap and (c:=intersect(b,q)) is not None])
    def boxes(self):return [b for _,b in self.states]

def decision(boxes,command=None):
    h=hull(boxes)
    if h is None:return dict(box=None,command=None,bound=None,certified=False)
    if command is None:command=midpoint(h)
    q=command_bound([h],command)
    return dict(box=h,command=command,bound=q,certified=q<=TOL)
