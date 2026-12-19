"""072: disjunctive coverage across independently surveyed modalities.
At least one modality has a common good pair covering all target projection
cells. Never intersect modality hulls: one could be systematically blind.
"""
import numpy as np
from enclosure_witness import enclosure,initial,choices,select,update,N
from diameter_task import translation,contains,goal_box,MOVE_PAD

def merge(states):
    """Hull of union of feasible modality hypotheses, not their intersection."""
    bs=[s[0] for s in states.values()]
    feasible=[b['box'] for b in bs if b['box'] is not None]
    return dict(status='bounded' if feasible else 'inconsistent',
                box=[np.min([q[0] for q in feasible],axis=0).tolist(),np.max([q[1] for q in feasible],axis=0).tolist()] if feasible else None,
                modalities={k:b[0] for k,b in states.items()})
def evaluate(raw,gate,purpose,pad):
    states={k:enclosure(v) for k,v in raw.items()}
    b=merge(states);q=translation(b,goal_box(),MOVE_PAD)
    ok=bool(gate and (q['certified'] if purpose=='translate' else contains(b,goal_box(),pad)))
    return dict(bound=b,translation=q,certified=ok),states
def local_ok(b,purpose,pad):
    if b['status']=='inconsistent':return True
    return translation(b,goal_box(),MOVE_PAD)['certified'] if purpose=='translate' else contains(b,goal_box(),pad)
def choose(remaining,raw,states,hint,purpose,pad):
    # Prefer cheap horizontal evidence, then complementary vertical coverage.
    # If both individual envelopes fit but union doesn't, refine cheap H first.
    eligible=[k for k,rs in remaining.items() if rs and states[k][0]['status']!='inconsistent']
    if not eligible:return None
    k=next((k for k in eligible if not local_ok(states[k][0],purpose,pad)),eligible[0])
    b,poss,mask=states[k]
    return k,select(remaining[k],raw[k],poss,mask,hint,purpose,pad)
def exhausted_impossible(remaining,states,purpose,pad):
    return any(not remaining[k] and not local_ok(v[0],purpose,pad) for k,v in states.items())
