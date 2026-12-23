"""Experiment 151: finite-horizon stochastic graph reachability.
No external dependencies. The exact reference is numerically exact up to
floating-point arithmetic for the specified independent binary blocker model.
"""
from dataclasses import dataclass
from functools import lru_cache
from collections import deque
import random, time, math
from itertools import product

@dataclass(frozen=True)
class Map:
    n: int
    edges: tuple
    blockers: tuple
    priors: tuple
    start: int
    goal: int
    budget: int
    hazard: float
    noise: float = 0.0

def generate(seed, size=3, blockers=2, hazard=0.0, noise=0.0, slack=None):
    r=random.Random(seed)
    n=size*size
    possible=[(i,j) for i in range(n) for j in (i+1,i+size)
              if j<n and (j==i+size or j//size==i//size)]
    # Connected spanning tree plus random extra edges, without conditioning on policy success.
    order=possible[:]; r.shuffle(order)
    parents=list(range(n))
    def root(i):
        while parents[i]!=i: i=parents[i]
        return i
    edges=[]
    for i,j in order:
        if root(i)!=root(j):
            parents[root(i)]=root(j); edges.append((i,j))
        elif r.random()<.75: edges.append((i,j))
    edges=tuple(sorted(edges))
    blocked=tuple(sorted(r.sample(edges,min(blockers,len(edges)))))
    priors=tuple(r.choice([.2,.5,.8]) for _ in blocked)
    start,goal=r.sample(range(n),2)
    # Ensure a nontrivial route: choose the farthest endpoint when adjacent.
    if abs(start//size-goal//size)+abs(start%size-goal%size)<2:
        goal=n-1-start
        if goal==start: goal=0
    d=distances(n,edges,goal)[start]
    return Map(n,edges,blocked,priors,start,goal,d+(r.choice([1,2,3]) if slack is None else slack),hazard,noise)

def distances(n,edges,goal):
    adj=[[] for _ in range(n)]
    for a,b in edges: adj[a].append(b); adj[b].append(a)
    d={goal:0}; q=deque([goal])
    while q:
        p=q.popleft()
        for v in adj[p]:
            if v not in d: d[v]=d[p]+1; q.append(v)
    return d

class Model:
    def __init__(self,m):
        self.m=m
        self.adj=[[] for _ in range(m.n)]
        self.idx={e:i for i,e in enumerate(m.blockers)}
        for a,b in m.edges: self.adj[a].append(b); self.adj[b].append(a)
        for x in self.adj: x.sort()
        self.d=distances(m.n,m.edges,m.goal)
        self.paths_cache={}
    def index(self,a,b): return self.idx.get(tuple(sorted((a,b))),-1)
    def actions(self,p):
        moves=[('move',q) for q in self.adj[p]]
        probes=[('probe',i) for i,e in enumerate(self.m.blockers) if p in e]
        return moves+probes+[('wait',-1)]
    def advance(self,b,steps=1):
        h=self.m.hazard
        return tuple(round(.5+(p-.5)*(1-2*h)**steps,12) for p in b) if h else b
    def update(self,b,i,p):
        return b[:i]+(round(p,12),)+b[i+1:]
    def transitions(self,p,b,a,evolve=True):
        advance=self.advance if evolve else lambda x:x
        verb,k=a
        if verb=='wait': return [(1.,p,advance(b))]
        if verb=='move':
            i=self.index(p,k)
            if i<0: return [(1.,k,advance(b))]
            q=b[i]
            out=[]
            if q: out.append((q,k,advance(self.update(b,i,1.))))
            if q<1: out.append((1-q,p,advance(self.update(b,i,0.))))
            return out
        q=b[k]; e=self.m.noise
        t=q*(1-e)+(1-q)*e
        out=[]
        if t: out.append((t,p,advance(self.update(b,k,q*(1-e)/t))))
        if t<1: out.append((1-t,p,advance(self.update(b,k,q*e/(1-t)))))
        return out
    def paths(self,p,budget):
        key=p,budget
        if key not in self.paths_cache:
            result=[]
            def rec(path):
                q=path[-1]; left=budget-len(path)+1
                if q==self.m.goal: result.append(tuple(path)); return
                if self.d[q]>left or left<=0: return
                for v in self.adj[q]:
                    if v not in path: rec(path+[v])
            rec([p])
            self.paths_cache[key]=sorted(result,key=lambda s:(len(s),s))
        return self.paths_cache[key]
    def path_prob(self,path,b,static):
        pr=1.
        for i,(p,q) in enumerate(zip(path,path[1:])):
            k=self.index(p,q)
            if k>=0:
                pr*=b[k] if static else self.advance(b,i)[k]
        return pr
    def first(self,p,b,t,static):
        paths=self.paths(p,t)
        return max(paths,key=lambda x:self.path_prob(x,b,static),default=None)
    def route_score(self,path,b,t,static):
        # Estimate total completion for a committed route followed by at most
        # one recovery route. Each simple path observes distinct blockers.
        pr=1.; rescue=0.; cur=b
        for i,(p,q) in enumerate(zip(path,path[1:])):
            k=self.index(p,q)
            chance=1. if k<0 else cur[k]
            if k>=0 and chance<1 and pr:
                after=self.update(cur,k,0.)
                if not static: after=self.advance(after)
                left=t-i-1
                # Select the highest first-attempt route on the conditional belief.
                # A zero-length path only occurs at terminal, handled outside.
                best=max((self.path_prob(x,after,static) for x in self.paths(p,left)),default=0.)
                rescue+=pr*(1-chance)*best
            pr*=chance
            if k>=0: cur=self.update(cur,k,1.)
            if not static: cur=self.advance(cur)
        return pr+rescue
    def terminal_macro_score(self,p,b,t):
        # Exact within the committed simple-route / one-rescue macro class,
        # in the known model. The scores below use the actually specified
        # transition model (not a frozen-belief approximation).
        return max((self.route_score(s,b,t,False) for s in self.paths(p,t)),default=0.)
    def choice(self,method,p,b,t):
        paths=self.paths(p,t)
        if not paths: return ('wait',-1)
        if method=='shortest':
            # Ordinary shortest replanning excludes known closed edges;
            # if none available, wait rather than taking an impossible move.
            path=next((x for x in paths if self.path_prob(x,b,True)>0),None)
            return ('move',path[1]) if path else ('wait',-1)
        if method=='first':
            path=self.first(p,b,t,False)
            return ('move',path[1])
        if method in ('static_recovery','terminal_macro'):
            static=method=='static_recovery'
            path=max(paths,key=lambda x:self.route_score(x,b,t,static))
            value=self.route_score(path,b,t,static)
            best=('move',path[1])
            # All methods have access to the same actions and observations;
            # the two recovery policies also compare wait and incident probes.
            for a in self.actions(p):
                if a[0]=='move': continue
                score=0.
                for w,q,post in self.transitions(p,b,a,evolve=not static):
                    score+=w*max((self.route_score(s,post,t-1,static) for s in self.paths(q,t-1)),default=0.)
                if score>value+1e-12: best,value=a,score
            return best
        raise ValueError(method)

METHODS=('exact','terminal_macro','static_recovery','shortest','first')
def solve(m,method):
    start=time.perf_counter_ns()
    model=Model(m)
    decisions={}
    counts=[0,0]
    @lru_cache(None)
    def V(p,b,t):
        counts[0]+=1
        if p==m.goal:return 1.
        if t<model.d[p] or t==0:return 0.
        actions=model.actions(p) if method=='exact' else [model.choice(method,p,b,t)]
        best=-1.; chosen=None
        for a in actions:
            counts[1]+=1
            v=sum(w*V(q,post,t-1) for w,q,post in model.transitions(p,b,a))
            if v>best+1e-12: best,chosen=v,a
        decisions[p,b,t]=chosen
        return best
    b=tuple(m.priors); value=V(m.start,b,m.budget)
    elapsed=(time.perf_counter_ns()-start)/1e9
    return dict(success=value,seconds=elapsed,states=counts[0],action_values=counts[1],
                root_action=decisions.get((m.start,b,m.budget)),path_cache_entries=len(model.paths_cache))

def brute(m):
    # Independent joint-world policy-tree enumeration, no factorized belief
    # recursion or memoization. Only suitable for tiny cases.
    worlds=list(product((0,1),repeat=len(m.blockers)))
    init={w:math.prod(p if x else 1-p for x,p in zip(w,m.priors)) for w in worlds}
    model=Model(m)
    def rec(pos,mass,t):
        if pos==m.goal: return sum(mass.values())
        if not t:return 0.
        best=0.
        for a,k in model.actions(pos):
            groups={}
            for w,weight in mass.items():
                if not weight:continue
                if a=='move':
                    i=model.index(pos,k); target=k if i<0 or w[i] else pos
                    obs=[(target,0,1.)]
                elif a=='probe':
                    obs=[(pos,w[k],1-m.noise),(pos,1-w[k],m.noise)]
                else:obs=[(pos,0,1.)]
                for target,z,lik in obs:
                    if not lik:continue
                    dest=groups.setdefault((target,z),{})
                    for new in worlds:
                        tr=math.prod((1-m.hazard) if x==y else m.hazard for x,y in zip(w,new))
                        if tr:dest[new]=dest.get(new,0.)+weight*lik*tr
            val=sum(rec(q,mass,t-1) for (q,_),mass in groups.items())
            best=max(best,val)
        return best
    return rec(m.start,init,m.budget)

if __name__=='__main__':
    for h in (0.,.12):
        m=generate(1400,hazard=h)
        print(m)
        for policy in METHODS: print(policy,solve(m,policy))
