"""065: task certificates for upright centrally symmetric objects without a size/shape template.

A cell is rejected only by a necessary support inequality or by reflection of a
positive occupied-point witness wholly into certified free space. The model is
conditional on RGB-D point and free-pixel-footprint contracts; it is not a grasp
or arbitrary-shape guarantee. All lengths in metres.
"""
import itertools
import math
import numpy as np

GRID=.005
HALF=GRID/2
H=.045
POINT=.006
DEPTH_PAD=.006
TOL=.020
NPIX=160
WINDOW=3
MIN_VIEWS=2
NEAR=.05
FAR=2.
X=np.arange(.25+HALF,.75,GRID)
Y=np.arange(-.35+HALF,.15,GRID)
CENTERS=np.stack(np.meshgrid(X,Y,indexing='ij'),axis=-1).reshape(-1,2)
CORNERS=np.array(list(itertools.product((-1.,1.),repeat=3)))*np.array([2*HALF+POINT,2*HALF+POINT,POINT])
ALL=np.ones(len(CENTERS),dtype=bool)

def min_depth_window(depth):
    """Minimum over an odd 7x7 neighborhood. Edge pixels never refute."""
    pad=np.pad(depth,((WINDOW,WINDOW),(0,0)),constant_values=-np.inf)
    d=np.minimum.reduce([pad[i:i+NPIX] for i in range(2*WINDOW+1)])
    pad=np.pad(d,((0,0),(WINDOW,WINDOW)),constant_values=-np.inf)
    return np.minimum.reduce([pad[:,i:i+NPIX] for i in range(2*WINDOW+1)])

def project_box_free(centers,witness,mat,mind):
    """For every proposed cell, test reflection uncertainty box against a depth window.
    Perspective clip w equals positive metric camera depth for this projection matrix.
    Positive-w linear-fractional extrema over a box occur at its vertices.
    """
    if len(centers)==0:return np.zeros(0,dtype=bool)
    q=np.column_stack((2*centers-witness[:2],np.full(len(centers),witness[2])))
    corners=q[:,None,:]+CORNERS[None,:,:]
    clip=corners@mat[:,:3].T+mat[:,3]
    w=clip[:,:,3];valid=np.all(w>0,axis=1)
    ndc=clip[:,:,:2]/np.maximum(w[:,:,None],1e-10)
    pix=np.stack(((ndc[:,:,0]+1)*NPIX/2,(1-ndc[:,:,1])*NPIX/2),axis=2)
    low=np.floor(np.min(pix,axis=1)).astype(int)
    high=np.floor(np.max(pix,axis=1)).astype(int)
    mid=(low+high)//2
    valid&=np.all(low>=0,axis=1)&np.all(high<NPIX,axis=1)&np.all(high-mid<=WINDOW,axis=1)&np.all(mid-low<=WINDOW,axis=1)
    mid=np.clip(mid,0,NPIX-1)
    return valid & (np.max(w,axis=1)+DEPTH_PAD < mind[mid[:,1],mid[:,0]])

def unary(points):
    if len(points)==0:return ALL.copy()
    lo=np.max(points[:,:2],axis=0)-H-POINT-HALF
    hi=np.min(points[:,:2],axis=0)+H+POINT+HALF
    return np.all((CENTERS>=lo-1e-10)&(CENTERS<=hi+1e-10),axis=1)

def witness_subset(points):
    """Deterministic extrema on four horizontal axes and height."""
    if len(points)==0:return points
    directions=np.array([[1,0,0],[0,1,0],[1,1,0],[1,-1,0],[0,0,1]],float)
    q=points@directions.T
    ix=np.unique(np.r_[np.argmin(q,axis=0),np.argmax(q,axis=0)])
    return points[ix]

class Evidence:
    """Cache only acquired indices. Bad-view exclusion invalidates both its witnesses
    and its depth, including all cross-view constraints involving it.
    """
    def __init__(self,provider,matrices,positions,cache=None):
        self.provider=provider;self.matrices=matrices;self.positions=np.array(positions);self.cache=cache
        self.data={};self.unary={};self.pairs={};self.guard={}
    def acquire(self,i):
        if i in self.data:return
        z=self.provider(i);self.data[i]=z;self.unary[i]=unary(z['points']) if self.cache is None else self.cache.unary[i].copy()
        old=list(self.data)
        for j in old:
            for a,b in [(i,j)]+([(j,i)] if i!=j else []):
                if self.cache is None:self.pairs[a,b]=self.pair(a,b);self.guard[a,b]=self.consistent(a,b)
                else:self.pairs[a,b]=self.cache.pairs[a,b].copy();self.guard[a,b]=self.cache.guard[a,b]
    def pair(self,i,j):
        # No need to evaluate cells already rejected by either unary constraint.
        idx=np.flatnonzero(self.unary[i]&self.unary[j])
        depth=self.data[j]['mind'];mat=self.matrices[j]
        for p in self.data[i]['witnesses']:
            bad=project_box_free(CENTERS[idx],p,mat,depth)
            idx=idx[~bad]
            if len(idx)==0:break
        keep=np.zeros(len(CENTERS),dtype=bool);keep[idx]=True
        return keep
    def consistent(self,i,j):
        # A purported positive witness must not itself be wholly in free space.
        # Guard is a necessary constraint independent of the proposed center.
        return not any(bool(project_box_free(p[None,:2],p,self.matrices[j],self.data[j]['mind'])[0]) for p in self.data[i]['witnesses'])
    def feasible(self,selected,cap=1,symmetry=True,guarded=False):
        out=np.zeros(len(CENTERS),dtype=bool)
        for e in range(min(cap,len(selected))+1):
            for drop in itertools.combinations(selected,e):
                good=[i for i in selected if i not in drop]
                keep=ALL.copy()
                for i in good:keep&=self.unary[i]
                if guarded and (any(not self.data[i]['anchor_ok'] for i in good) or any(not self.guard[i,j] for i,j in itertools.product(good,repeat=2))):continue
                if symmetry:
                    for i,j in itertools.product(good,repeat=2):keep&=self.pairs[i,j]
                out|=keep
        return out

def envelope(mask):
    pts=CENTERS[mask]
    if len(pts)==0:return dict(n=0,box=None,command=None,bound=None,certified=False)
    lo=np.min(pts,axis=0)-HALF;hi=np.max(pts,axis=0)+HALF
    q=(lo+hi)/2
    # Exact worst-case distance from this q to a retained square cell.
    d=np.abs(pts-q)+HALF;bound=float(np.max(np.linalg.norm(d,axis=1))+1e-12)
    return dict(n=len(pts),box=[lo.tolist(),hi.tolist()],command=q.tolist(),bound=bound,certified=bound<=TOL)

def choose_view(evidence,selected,mask):
    """Task-directed heuristic, no access to unacquired frames. Rank views by
    depth-direction alignment with the widest candidate extent and angular novelty.
    When no center or only one cell remains, prefer angular novelty.
    """
    remaining=[i for i in range(len(evidence.positions)) if i not in selected]
    if not remaining:return None
    q=CENTERS[mask]
    if len(q)==0:q=CENTERS
    m=q.mean(axis=0)
    # Task-relevant coordinate: widest current candidate extent; y breaks ties.
    span=np.ptp(q,axis=0);axis=0 if span[0]>span[1]+1e-10 else 1
    dirs=evidence.positions-np.array([*m,.03]);dirs/=np.linalg.norm(dirs,axis=1)[:,None]
    # Views aligned with ambiguous motion distinguish it in depth; a second term
    # favors a novel direction (including when no target pixels are available).
    def score(i):
        novelty=min(1-float(dirs[i]@dirs[j]) for j in selected) if selected else 1
        alignment=abs(float(dirs[i,axis]))
        return (round(alignment+.80*novelty,12),-i)
    return max(remaining,key=score)

def replay_masks(unary_masks,pair_masks,selected,cap,symmetry):
    """Independent acquisition replay primitive (only selected masks used)."""
    out=np.zeros(len(CENTERS),dtype=bool)
    for e in range(min(cap,len(selected))+1):
        for drop in itertools.combinations(selected,e):
            ids=[i for i in selected if i not in drop];q=ALL.copy()
            for i in ids:q&=unary_masks[i]
            if symmetry:
                for i,j in itertools.product(ids,repeat=2):q&=pair_masks[i,j]
            out|=q
    return out
