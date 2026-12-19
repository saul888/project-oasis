"""Post-protocol diagnostic: exact minimax command over a union of 2D boxes.

Compare the frozen hull-midpoint bound with the smallest enclosing circle of
all box corners. This is standard minimum-enclosing-circle geometry.
"""
import argparse,collections,itertools,json,math
from pathlib import Path

def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
def convex_hull(points):
    p=sorted(set(points))
    if len(p)<=1:return p
    def half(xs):
        h=[]
        for x in xs:
            while len(h)>=2 and cross(h[-2],h[-1],x)<=0:h.pop()
            h.append(x)
        return h
    return half(p)[:-1]+half(reversed(p))[:-1]

def enclosing(states):
    pts=convex_hull([p for _,b in states for p in itertools.product(*zip(*b))])
    if not pts:return None
    if len(pts)==1:return pts[0],0.
    best=None
    def consider(c):
        nonlocal best
        rad=max(math.dist(c,p) for p in pts) # compute actual covering radius even with rounding
        if best is None or rad<best[1]:best=(c,rad)
    for p,q in itertools.combinations(pts,2):consider(tuple((x+y)/2 for x,y in zip(p,q)))
    for p,q,r in itertools.combinations(pts,3):
        bx,by=q[0]-p[0],q[1]-p[1];cx,cy=r[0]-p[0],r[1]-p[1]
        d=2*(bx*cy-by*cx)
        if abs(d)<1e-18:continue
        bb=bx*bx+by*by;cc=cx*cx+cy*cy
        consider((p[0]+(bb*cy-cc*by)/d,p[1]+(bx*cc-cx*bb)/d))
    return best

def run(data):
    stats=collections.defaultdict(collections.Counter)
    for row in data['rows']:
        f=row['family'];truth=row['truth'][:2]
        groups=[f]
        if f not in ('target-only','oversize'):groups+=['broad-model']
        if f in ('nominal','shared-bias','single-view-fault'):groups+=['known-model']
        for name,states in [('cumulative-budget',row['states']),('cumulative-known-budget',row['known_states'])]:
            d=row['decisions'][name];q=enclosing(states)
            for g in groups:
                a=stats[(g,name)];a['checkpoints']+=1
                a['hull_certified']+=int(d['certified'])
                if q:
                    c,r=q;assert r<=d['bound']+1e-8
                    a['nonempty']+=1;a['union_certified']+=int(r+1e-12<=.020)
                    a['max_radius_improvement_mm']=max(a['max_radius_improvement_mm'],(d['bound']-r)*1000)
                    if r+1e-12<=.020:a['union_command_violations']+=int(math.dist(c,truth)>.020+1e-8)
    out={}
    for (g,m),s in stats.items():out.setdefault(g,{})[m]=dict(s)
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('output');v=a.parse_args()
    r=run(json.loads(Path(v.input).read_text()));Path(v.output).write_text(json.dumps(r,indent=2)+'\n')
