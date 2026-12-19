"""068: exact outer bbox hull for hierarchical whole-modality fault hypotheses.
Conditional on a mandatory independent positive contact packet, and at least
one remote group good (camera <=1 arbitrary packet, or range all packets good).
"""
import itertools
from diameter_task import subset_bound

def group_bound(anchor,cam,range_packets,mode='group'):
    if mode not in ('group','camera','range'):raise ValueError(mode)
    if anchor is None:return dict(status='unknown',box=None,feasible_groups=[],hypotheses=0,inconsistent_hypotheses=0)
    boxes=[];feasible=[];bad=0
    for group in ('camera','range'):
        if mode not in ('group',group):continue
        packets=cam if group=='camera' else range_packets
        drops=[()] + [(i,) for i in range(len(packets))] if group=='camera' else [()]
        group_ok=False
        for excluded in drops:
            status,b=subset_bound([anchor]+[r for i,r in enumerate(packets) if i not in excluded])
            if status=='bounded':boxes.append(b);group_ok=True
            else:bad+=1
        if group_ok:feasible.append(group)
    hull=([min(b[0][i] for b in boxes) for i in (0,1)],[max(b[1][i] for b in boxes) for i in (0,1)]) if boxes else None
    return dict(status='bounded' if boxes else 'inconsistent',box=hull,feasible_groups=feasible,hypotheses=len(boxes),inconsistent_hypotheses=bad)
