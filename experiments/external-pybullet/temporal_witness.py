"""069: switch-budget certificates; task-local geometry, cross-task fault memory.

Minimum switches needed to end in each good group is a sufficient statistic.
A transition occurs only at a new checkpoint, never between sensor packets.
No pose or shape is retained between checkpoints.
"""
from group_witness import group_bound

GROUPS=('camera','range')

def advance(costs,k):
    if costs is None:return [0,0]
    return [min((c+int(i!=j) for j,c in enumerate(costs) if c is not None and c+int(i!=j)<=k),default=None) for i in range(2)]

def bound(anchor,cams,ranges,prior):
    branches=[group_bound(anchor,cams,ranges,g) if prior[i] is not None else None for i,g in enumerate(GROUPS)]
    costs=[prior[i] if b is not None and b['status']=='bounded' else None for i,b in enumerate(branches)]
    good=[b for b in branches if b is not None and b['status']=='bounded']
    hull=([min(b['box'][0][i] for b in good) for i in (0,1)],[max(b['box'][1][i] for b in good) for i in (0,1)]) if good else None
    return dict(status='unknown' if anchor is None else 'bounded' if good else 'inconsistent',box=hull,
                feasible_groups=[g for i,g in enumerate(GROUPS) if costs[i] is not None],
                hypotheses=sum(b['hypotheses'] for b in good),
                inconsistent_hypotheses=sum(b['inconsistent_hypotheses'] for b in branches if b is not None)),costs

def mask_update(prior,mask):
    return [prior[i] if mask[i] else None for i in range(2)]
