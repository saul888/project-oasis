"""Check saved 061 rows independently of the running simulator."""
import argparse
import json
import math
from pathlib import Path

MODES = ['repeat-all', 'one-read', 'greedy', 'exact', 'task-hybrid']
FAMILIES = ['quiet', 'excess', 'corrupt']
GOALS = {0:(.43,.20), 1:(.62,.20)}


def audit(data):
    rows = data['rows']
    by_key = {(r['seed'], r['family'], r['mode']):r for r in rows}
    assert len(by_key) == len(rows) == len(data['seeds'])*len(FAMILIES)*len(MODES)
    assert set(by_key) == {(s,f,m) for s in data['seeds'] for f in FAMILIES for m in MODES}
    for row in rows:
        assert row['assumptions_met'] == (row['actual_errors'] <= 1 and row['actual_excess'] <= 1)
        assert row['diagnostic_frames'] <= 12 and row['diagnostic_frames'] >= 0
        assert row['history_frames'] == 5
        assert row['diagnostic_frames'] <= row['diagnostic_cost'] <= 3*row['diagnostic_frames']
        if row['actuated']:
            assert row['decision_correct'] == (row['answer'] == row['true_answer'])
            xyz = row['final_xyz']
            assert row['physical_task_success'] == (math.dist(xyz[:2], GOALS[row['true_answer']]) < .065 and .005 < xyz[2] < .065)
            assert row['goal'] == list(GOALS[row['answer']])
            assert row['decision_wall_ms'] >= 0 and row['actuation_wall_ms'] >= 0
            assert math.isclose(row['elapsed_ms'], row['decision_wall_ms']+row['actuation_wall_ms'], abs_tol=5)
        else:
            assert row['status'] == 'fault' and 'answer' not in row
        if row['mode'] == 'task-hybrid' and row['actuated']:
            assert row['status'] == 'certified'
            if row['assumptions_met']:
                assert row['decision_correct']
    for s in data['seeds']:
        for f in FAMILIES:
            active = [by_key[s,f,m] for m in MODES if by_key[s,f,m]['actuated']]
            assert len({r['true_answer'] for r in active}) <= 1
    summary = {}
    for m in MODES:
        rs = [r for r in rows if r['mode'] == m]
        summary[m] = {'trials':len(rs), 'faults':sum(r['status']=='fault' for r in rs)}
        for k in ('actuated','decision_correct','physical_task_success','success','assumptions_met','diagnostic_frames','diagnostic_cost','history_frames','planning_ms','decision_wall_ms','actuation_wall_ms','elapsed_ms'):
            summary[m][k] = sum(r.get(k,0) for r in rs)
        for k,v in summary[m].items():
            assert math.isclose(v,data['summary'][m][k],rel_tol=1e-10,abs_tol=1e-8)
    comparisons = {}
    for m in MODES[:-1]:
        deltas = [by_key[s,f,m]['diagnostic_cost']-by_key[s,f,'task-hybrid']['diagnostic_cost'] for s in data['seeds'] for f in FAMILIES]
        base = summary[m]['diagnostic_cost']
        comparisons[m] = dict(cost_reduction_pct=100*sum(deltas)/base if base else None,
                              lower=sum(v>0 for v in deltas), equal=sum(v==0 for v in deltas), higher=sum(v<0 for v in deltas), paired_deltas=deltas)
    calibration = data['calibration']
    assert sorted(x['seed'] for x in calibration) == sorted(data['seeds'])
    assert all(x['frames']==20 and 0<=x['errors']<=20 and x['history_frames']==5 and 0<=x['history_errors']<=5 for x in calibration)
    assert data['protocol_checks']==7 and data['detectable_inconsistent_history_rejected']
    assert data['undetectable_budget_violation']['reported_answer'] != data['undetectable_budget_violation']['true_answer']
    return dict(rows=len(rows), paired_comparisons=comparisons,
                calibration_frames=sum(x['frames'] for x in calibration), calibration_errors=sum(x['errors'] for x in calibration),
                controller_success_wrong_target=sum(r['success'] and not r['physical_task_success'] for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('result')
    print(json.dumps(audit(json.loads(Path(parser.parse_args().result).read_text())), indent=2))
