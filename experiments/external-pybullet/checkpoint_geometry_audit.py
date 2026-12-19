"""Independent evaluator: score all decisions including abstentions and stale commands."""
import argparse,collections,json,math
from pathlib import Path

def inside(b,x):
    return b is not None and all(a-1e-8<=v<=c+1e-8 for a,c,v in zip(b[0],b[1],x))

def audit(data):
    groups=collections.defaultdict(collections.Counter); temporal=collections.defaultdict(collections.Counter)
    previous={}
    for r in data['rows']:
        family=r['family'];truth=r['truth'][:2];key=(r['seed'],family)
        groupset=('all',family,'outside-stated-model' if family in ('target-only','oversize') else 'declared-model')
        if family in ('nominal','shared-bias','single-view-fault'):groupset+=('known-support-model',)
        for group in groupset:
            z=temporal[group];z['checkpoints']+=1
            if r['phase']:
                old=previous[key];z['transitions']+=1
                z['declared_drift_violations']+=int(any(abs(a-b)>d+1e-8 for a,b,d in zip(old['truth'],truth,r['drift'])))
                if r['stale_prior'] is not None:
                    err=math.dist(r['stale_prior'],truth);z['stale_commands']+=1;z['stale_violations']+=int(err>.020+1e-8)
                    d=r['predicted_prior'];z['prediction_retained']+=int(d['certified']);z['prediction_violations']+=int(d['certified'] and err>.020+1e-8)
                if r['stale_known_prior'] is not None:
                    err=math.dist(r['stale_known_prior'],truth);z['known_stale_commands']+=1;z['known_stale_violations']+=int(err>.020+1e-8)
                    d=r['predicted_known_prior'];z['known_prediction_retained']+=int(d['certified']);z['known_prediction_violations']+=int(d['certified'] and err>.020+1e-8)
            z['raw_target_masks']+=sum(r['color'] in v for v in r['raw'])
            z['raw_reference_masks']+=sum('goal' in v for v in r['raw'])
            z['view_pairs']+=len(r['raw'])
            for m,d in r['decisions'].items():
                a=groups[(group,m)];a['n']+=1;a['nonempty']+=int(d['box'] is not None)
                a['covered']+=int(inside(d['box'],truth));a['certified']+=int(d['certified'])
                if d['certified']:
                    e=math.dist(d['command'],truth);a['actual_violations']+=int(e>.020+1e-8);a['bound_violations']+=int(e>d['bound']+1e-8)
                    a['certified_and_covered']+=int(inside(d['box'],truth))
            z['cumulative_union_covered']+=int(any(inside(b,truth) for _,b in r['states']))
            z['cumulative_nonempty']+=int(bool(r['states']))
            z['peak_branches']=max(z['peak_branches'],len(r['states']))
        previous[key]=r
    out={}
    for (f,m),v in groups.items():out.setdefault(f,{})[m]=dict(v)
    return dict(seeds=data['seeds'],families=data['families'],n=len(data['rows']),scores=out,temporal={k:dict(v) for k,v in temporal.items()})
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('output');x=a.parse_args()
    result=audit(json.loads(Path(x.input).read_text()));Path(x.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['scores'],indent=2));print(json.dumps(result['temporal'],indent=2))
