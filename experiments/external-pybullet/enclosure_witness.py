"""071: robust negative-occupancy enclosure without a target diameter prior.
Cells are possible until surveyed columns and their radius-neighborhood clear.
Robot or other body blocks a beam; missing measurement is never clear.
"""
import itertools
import numpy as np
from diameter_task import MOVE_PAD,goal_box

LOW=(.16,-.42);N=(70,92);STEP=.010;RADIUS=1;TILE=8
BANKS=(0,1,2)
def initial():return [np.ones((3,n),dtype=bool) for n in N] # true = not cleared
def choices(banks=BANKS):
    return [(b,a,k,float(LOW[a]+STEP*(min(k*TILE+TILE,N[a])+k*TILE)/2)) for b in banks for a in (0,1) for k in range((N[a]+TILE-1)//TILE)]
def update(raw,packet):
    if packet['clear'] is None:return
    b,a,k=[packet[z] for z in ('bank','axis','tile')]
    i=k*TILE;v=np.array(packet['clear'],dtype=bool)
    raw[a][b,i:i+len(v)] &= ~v
def expanded(raw):
    out=[]
    for a,arr in enumerate(raw):
        mask=arr.copy()
        for j in range(1,RADIUS+1):
            mask[:,j:] |= arr[:,:-j];mask[:,:-j] |= arr[:,j:]
        out.append(mask)
    return out
def enclosure(raw,single=False):
    mask=expanded(raw); pairs=[(0,)] if single else list(itertools.combinations(BANKS,2))
    possible=[np.zeros(n,dtype=bool) for n in N];branches=[]
    for g in pairs:
        axes=[np.all(m[list(g)],axis=0) for m in mask]
        feasible=all(v.any() for v in axes)
        branches.append(dict(keep=list(g),feasible=bool(feasible)))
        if feasible:
            for a in (0,1):possible[a] |= axes[a]
    if not any(b['feasible'] for b in branches):
        return dict(status='inconsistent',box=None,branches=branches,counts=[0,0]),possible,mask
    lo=[float(LOW[a]+STEP*np.flatnonzero(possible[a])[0]-1e-12) for a in (0,1)]
    hi=[float(LOW[a]+STEP*(np.flatnonzero(possible[a])[-1]+1)+1e-12) for a in (0,1)]
    return dict(status='bounded',box=[lo,hi],branches=branches,counts=[int(v.sum()) for v in possible]),possible,mask
def select(remaining,raw,possible,mask,hint,purpose,pad):
    """Prioritize outer cells needed for the task; query order cannot change semantics.
    Favor an existing clear vote (two independent clear-bank votes remove a cell).
    All candidates remain available if the target window hint is wrong.
    """
    goal=goal_box()
    target=[]
    for a in (0,1):
        xx=LOW[a]+STEP*(np.arange(N[a])+.5)
        if purpose=='translate':
            half=(goal[1][a]-goal[0][a]-2*MOVE_PAD)/2
            outside=(xx<hint[a]-half)|(xx>hint[a]+half)
        else:outside=(xx<goal[0][a]+pad)|(xx>goal[1][a]-pad)
        target.append(outside)
    def rank(item):
        b,a,k,mid=item;i=max(0,k*TILE-RADIUS);j=min(N[a],(k+1)*TILE+RADIUS)
        v=possible[a][i:j] & mask[a][b,i:j]
        unresolved=target[a][i:j] & v
        second=mask[a][:,i:j].sum(axis=0)==2
        return (-int(np.sum(unresolved & second)),-int(np.sum(unresolved)),-int(np.sum(v)),-abs(mid-hint[a]),b,a,k)
    return min(remaining,key=rank)
