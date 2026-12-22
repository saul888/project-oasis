"""Independent MiniGrid integration. Agent receives standard partial observations only."""
from collections import deque
import argparse
import json
import time
import gymnasium as gym
import minigrid  # registers official tasks
from minigrid.core.constants import OBJECT_TO_IDX as OBJ

DIR = [(1, 0), (0, 1), (-1, 0), (0, -1)]
LEFT, RIGHT, FORWARD, PICKUP, TOGGLE = 0, 1, 2, 3, 5
EMPTY, WALL, GOAL, BALL, KEY, DOOR, UNSEEN = (OBJ[x] for x in ("empty","wall","goal","ball","key","door","unseen"))
def add(p, d, n=1):
    return (p[0]+d[0]*n,p[1]+d[1]*n)
def front(s):
    return add(s[:2],DIR[s[2]])
def transition(s,a):
    if a==LEFT: return (*s[:2],(s[2]-1)%4)
    if a==RIGHT: return (*s[:2],(s[2]+1)%4)
    return (*front(s),s[2])
def tiles(obs,pos):
    im=obs["image"]
    d=int(obs["direction"]); f=DIR[d]; r=DIR[(d+1)%4]
    w,h=im.shape[:2]
    for x in range(w):
        for y in range(h):
            if (x,y)==(w//2,h-1): continue
            obj,col,state=map(int,im[x,y])
            if obj==UNSEEN: continue
            yield add(add(pos,f,h-1-y),r,x-w//2),(obj,col,state)
class Agent:
    def __init__(self,selective):
        self.selective=selective
        self.pos=(0,0); self.map={}; self.tick=0; self.path=[]
        self.plans=0; self.reuses=0; self.expanded=0; self.ambiguous=0
        self.visits={}; self.last=None; self.old_dir=0
    def walkable(self,p):
        a=self.map.get(p)
        if not a: return False
        o,_,s,t=a
        return o in (EMPTY,GOAL) or (o==DOOR and s==0)
    def observe(self,obs):
        # MiniGrid compass is part of observation. Translation is inferred, never env.agent_pos.
        if self.last==FORWARD:
            expected=add(self.pos,DIR[self.old_dir])
            def mismatch(p):
                n=0
                for cell,(obj,_,_) in tiles(obs,p):
                    old=self.map.get(cell)
                    if old and ((old[0] in (WALL,GOAL)) or (obj in (WALL,GOAL))):
                        n+=int(old[0]!=obj)
                return n
            a,b=mismatch(expected),mismatch(self.pos)
            if a<=b:
                if a==b:self.ambiguous+=1
                self.pos=expected
            else:self.path=[]
        self.tick+=1
        for cell,a in list(self.map.items()):
            if a[0]==BALL and self.tick-a[3]>2:del self.map[cell]
        for cell,value in tiles(obs,self.pos): self.map[cell]=(*value,self.tick)
        self.map[self.pos]=(EMPTY,0,0,self.tick)
        self.state=(*self.pos,int(obs["direction"]))
        self.visits[self.state]=self.visits.get(self.state,0)+1
        self.carried=int(obs["image"][obs["image"].shape[0]//2,-1,0])==KEY
        self.door_task="key" in obs["mission"].lower() or "door" in obs["mission"].lower()
    def objective(self):
        keys={p for p,v in self.map.items() if v[0]==KEY}
        doors={p for p,v in self.map.items() if v[0]==DOOR and v[2]!=0}
        goals={p for p,v in self.map.items() if v[0]==GOAL}
        if self.door_task and not self.carried and keys:return "key",keys
        if self.door_task and self.carried and doors:return "door",doors
        if goals:return "goal",goals
        return "frontier",set()
    def target(self,s,kind,cells):
        if kind=="goal":return s[:2] in cells
        if kind in ("key","door"):return front(s) in cells
        return front(s) not in self.map
    def plan(self,kind,cells):
        self.plans+=1
        q=deque([(self.state,[])])
        seen={self.state}
        frontier=None
        while q:
            s,path=q.popleft();self.expanded+=1
            if path and self.target(s,kind,cells):return path
            if path and front(s) not in self.map and frontier is None:frontier=path
            for a in (FORWARD,LEFT,RIGHT):
                nxt=transition(s,a)
                if nxt in seen or (a==FORWARD and not self.walkable(nxt[:2])):continue
                seen.add(nxt);q.append((nxt,path+[a]))
        if frontier:return frontier
        # Revisit the least-visited reachable orientation, then reobserve.
        # This fallback does not assume a hidden goal direction.
        actions=[LEFT,RIGHT]+([FORWARD] if self.walkable(front(self.state)) else [])
        return [min(actions,key=lambda a:(self.visits.get(transition(self.state,a),0),a))]
    def can_reuse(self,kind,cells):
        if not self.path:return False
        s=self.state
        for a in self.path:
            s=transition(s,a)
            if a==FORWARD and not self.walkable(s[:2]):return False
        return self.target(s,kind,cells)
    def act(self,obs):
        self.observe(obs)
        kind,cells=self.objective()
        if kind in ("key","door") and self.target(self.state,kind,cells):
            self.path=[];action=PICKUP if kind=="key" else TOGGLE
        else:
            if self.selective and self.can_reuse(kind,cells):self.reuses+=1
            else:self.path=self.plan(kind,cells)
            action=self.path.pop(0)
        # Final local collision guard uses the actual observed front tile, not cached map.
        im=obs["image"];obj,_,state=map(int,im[im.shape[0]//2,-2])
        if action==FORWARD and not (obj in (EMPTY,GOAL) or (obj==DOOR and state==0)):
            self.path=[];action=LEFT
        self.last=action;self.old_dir=int(obs["direction"])
        return action

def run(env_id,seed,selective):
    env=gym.make(env_id,render_mode=None)
    agent=Agent(selective)
    obs,_=env.reset(seed=seed)
    start=time.perf_counter()
    reward=0;terminated=truncated=False;steps=0
    try:
        for steps in range(1,513):
            a=agent.act(obs)
            assert env.action_space.contains(a)
            obs,reward,terminated,truncated,_=env.step(a)
            if terminated or truncated:break
        return {"env":env_id,"seed":seed,"policy":"selective" if selective else "full",
                "success":bool(terminated and reward>0),"reward":float(reward),"steps":steps,
                "terminated":bool(terminated),"truncated":bool(truncated),
                "plans":agent.plans,"reuses":agent.reuses,"expanded":agent.expanded,
                "ambiguousOdometry":agent.ambiguous,"elapsedMs":(time.perf_counter()-start)*1000}
    finally:env.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default="minigrid-results.json")
    args=parser.parse_args()
    # Only public, fixed development seeds; do not tune and call this a blind test.
    envs=["MiniGrid-Dynamic-Obstacles-8x8-v0","MiniGrid-Dynamic-Obstacles-16x16-v0","MiniGrid-DoorKey-6x6-v0","MiniGrid-DoorKey-8x8-v0"]
    seeds=[104729,1299709,15485863,32452843,49979687,67867967,86028121,104395301]
    rows=[run(e,s,p) for e in envs for s in seeds for p in (False,True)]
    summary={}
    for e in envs:
        summary[e]={}
        for policy in ("full","selective"):
            r=[x for x in rows if x["env"]==e and x["policy"]==policy]
            summary[e][policy]={"trials":len(r),"completed":sum(x["success"] for x in r),
              **{k:sum(x[k] for x in r) for k in ("steps","plans","reuses","expanded","ambiguousOdometry")},
              "negativeReward":sum(x["reward"]<0 for x in r)}
    print("MINIGRID_RESULTS "+json.dumps(summary,sort_keys=True))
    with open(args.output,"w") as f:json.dump({"environments":envs,"seeds":seeds,"summary":summary,"rows":rows},f,indent=2)
    assert len(rows)==64
    assert all(x["steps"]<=512 for x in rows)
    print("PASS official external environment protocol; no superiority assertion")
if __name__=="__main__":main()
