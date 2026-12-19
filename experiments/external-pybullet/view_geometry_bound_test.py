"""Conditional support/commitment invariants and explicit out-of-model counterexample.
Synthetic points only. No physical robot evidence.
"""
import argparse,json,math,random
from pathlib import Path
from view_geometry import envelope,classify,command_bound,HALF_SUPPORT,PIXEL_MARGIN,COMMAND_TOLERANCE,MOVE_THRESHOLD


def sample(r,xy,color):
    h=HALF_SUPPORT[color];views=[]
    for _ in range(4):
        points=[[xy[j]+r.uniform(-h,h)+r.uniform(-PIXEL_MARGIN,PIXEL_MARGIN) for j in range(2)] for _ in range(r.randrange(1,25))]
        lo=[min(q[j] for q in points) for j in range(2)];hi=[max(q[j] for q in points) for j in range(2)]
        views.append({color:dict(low=lo,high=hi,xyz=[*(sum(q[j] for q in points)/len(points) for j in range(2)),.05],top=.05,width=hi[0]-lo[0],pixels=len(points))})
    return views


def run():
    r=random.Random(63005);checks=0;moves=0;decisions=0;ambiguous=0;gates=0;selected=0
    for _ in range(3000):
        color=r.choice(list(HALF_SUPPORT));x=[r.uniform(.3,.6),r.uniform(-.2,.2)];y=[v+r.uniform(-.09,.09) for v in x];vs=sample(r,x,color);ws=sample(r,y,color)
        last=None
        for n in range(1,5):
            a=envelope(vs[:n],color);b=envelope(ws[:n],color);assert a is not None and b is not None
            for box,truth in ((a,x),(b,y)):
                assert all(l-1e-12<=z<=h+1e-12 for l,z,h in zip(box['lo'],truth,box['hi']));checks+=1
            if last is not None:
                assert all(a['lo'][i]>=last['lo'][i]-1e-12 and a['hi'][i]<=last['hi'][i]+1e-12 for i in range(2));assert a['radius']<=last['radius']+1e-12
            last=a;verdict=classify(a,b)
            if verdict=='ambiguous':ambiguous+=1
            else:
                assert (verdict=='moved')==(math.dist(x,y)>MOVE_THRESHOLD);decisions+=1
            cmd=[a['xyz'][i]+r.uniform(-.01,.01) for i in range(2)];q=command_bound(a,cmd);assert math.dist(cmd,x)<=q+1e-12;gates+=1
            if q<=COMMAND_TOLERANCE:assert math.dist(cmd,x)<=COMMAND_TOLERANCE+1e-12;selected+=1
        moves+=math.dist(x,y)>MOVE_THRESHOLD
    # Common-mode shifted mask: all reports consistent with a wrong center, violating declared point-error model.
    wrong={'red':dict(low=[.45,.175],high=[.50,.225],xyz=[.475,.20,.05],top=.05,width=.05,pixels=50)};box=envelope([wrong,wrong],'red');assert box is not None
    truth=[.375,.20];cmd=box['xyz'][:2];assert command_bound(box,cmd)<=COMMAND_TOLERANCE and math.dist(cmd,truth)>.09
    return dict(cases=3000,truth_inside_checks=checks,monotonic_prefix_checks=9000,definite_movement_decisions=decisions,ambiguous_movement_decisions=ambiguous,wrong_definite=0,command_bound_checks=gates,certified_commands=selected,certified_command_violations=0,out_of_model_false_accept_error_m=math.dist(cmd,truth))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();x=run();Path(a.output).write_text(json.dumps(x,indent=2)+'\n');print(json.dumps(x))
