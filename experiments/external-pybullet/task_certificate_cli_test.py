"""Independent endpoint oracle and JSON-lines process regression (no PyBullet)."""
import argparse
import json
import random
import select
import subprocess
from pathlib import Path

AGENT = Path(__file__).with_name('task_certificate_agent.mjs')


def endpoint_errors(cfg):
    """Exhaustively enumerate small binary histories, retaining minimum excess."""
    n = len(cfg['initial'])
    states = range(1 << n)
    dp = {(sum(v << i for i, v in enumerate(cfg['initial'])), 0): 0}
    for step in cfg['history']:
        nxt = {}
        for (x, e), ex in dp.items():
            for y in states:
                ne = e + sum((y >> i & 1) != v for i, v in step['obs'])
                nx = ex + max(0, (x ^ y).bit_count() - step['k'])
                if ne <= cfg['E'] and nx <= cfg['B']:
                    key = (y, ne)
                    nxt[key] = min(nxt.get(key, cfg['B'] + 1), nx)
        dp = nxt
    return {x: min(e for y, e in dp if x == y) for x in {y for y, _ in dp}}


def scenario(seed):
    rng = random.Random(seed)
    n = 3 + seed % 4
    E, B = seed % 3, (seed // 3) % 3
    initial = [rng.randrange(2) for _ in range(n)]
    truth = initial[:]
    history = []
    errors, excess = 0, 0
    for t in range(3):
        k = rng.randrange(min(n, 2) + 1)
        count = k + int(excess < B and k < n and t == 1)
        excess += max(0, count - k)
        for i in rng.sample(range(n), count):
            truth[i] ^= 1
        obs = [[i, truth[i]] for i in range(n) if rng.random() < .65]
        if obs and errors < E and t == 0 and seed % 2:
            obs[0][1] ^= 1
            errors += 1
        history.append(dict(k=k, obs=obs))
    w = [rng.randrange(-3, 5) for _ in range(n)]
    value = sum(x*y for x, y in zip(w, truth))
    cfg = dict(op='init', initial=initial, history=history, E=E, B=B, w=w,
               threshold=value + seed % 2, cost=[rng.randrange(1, 5) for _ in range(n)])
    return cfg, truth, errors


def run():
    ranges = reads = cases = protocol_checks = 0
    rows = []
    proc = subprocess.Popen(['node', str(AGENT)], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, bufsize=1)
    def call(msg):
        proc.stdin.write((msg if isinstance(msg, str) else json.dumps(msg)) + '\n')
        proc.stdin.flush()
        if not select.select([proc.stdout], [], [], 30)[0]:
            raise RuntimeError('CLI response timeout')
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError('CLI terminated')
        return json.loads(line)
    def fault(msg):
        nonlocal protocol_checks
        z = call(msg)
        assert z['status'] == 'fault' and 'answer' not in z, z
        protocol_checks += 1
    try:
        fault({'op':'read','i':0,'y':0})
        fault('{invalid json')
        for seed in range(61100, 61160):
            cfg, truth, errors = scenario(seed)
            endpoints = endpoint_errors(cfg)
            assert endpoints
            transcript = []
            z = call(cfg)
            while True:
                xs = [sum(w * (x >> i & 1) for i, w in enumerate(cfg['w']))
                      for x, e in endpoints.items()
                      if e + sum((x >> i & 1) != y for i, y in transcript) <= cfg['E']]
                assert xs, (seed, transcript)
                assert z['range'] == [min(xs), max(xs)], (seed, z, xs)
                ranges += 1
                expected = int(sum(w * v for w, v in zip(cfg['w'], truth)) >= cfg['threshold'])
                if z['status'] == 'certified':
                    assert z['answer'] == expected and z['i'] is None
                    assert min(xs) >= cfg['threshold'] or max(xs) < cfg['threshold']
                    break
                assert z['status'] == 'observe' and 'answer' not in z
                assert min(xs) < cfg['threshold'] <= max(xs)
                i = z['i']
                assert type(i) is int and 0 <= i < len(truth)
                assert sum(j == i for j, _ in transcript) < 2*cfg['E']+1
                y = truth[i]
                if errors < cfg['E'] and not transcript and seed % 3 == 0:
                    y ^= 1
                    errors += 1
                transcript.append((i, y))
                reads += 1
                z = call(dict(op='read', i=i, y=y))
            cases += 1
            rows.append(dict(seed=seed, n=len(truth), E=cfg['E'], B=cfg['B'], reads=len(transcript), answer=z['answer'], truth=expected, actual_errors=errors))
            fault(dict(op='read', i=0, y=0))
            fault(dict(op='read', i=0, y=0))
        cfg = dict(op='init', initial=[0,0], history=[dict(k=1,obs=[])], E=1, B=0, w=[1,1], threshold=1, cost=[1,1])
        z = call(cfg); assert z['status'] == 'observe'
        fault(dict(op='read',i=1-z['i'],y=0))
        fault(dict(op='read',i=z['i'],y=0))
        z = call(cfg); assert z['status'] == 'observe'
        fault(dict(op='read',i=z['i'],y=2))
        z = call(cfg); assert z['status'] == 'observe'
        fault(dict(cfg,cost=[0,1]))
        fault(dict(op='read',i=0,y=0))
        fault(dict(cfg,history=[dict(k=0,obs=[[0,1],[1,1]])]))
        fault('null')
        z = call(cfg); assert z['status'] == 'observe'
        proc.stdin.close()
        assert proc.wait(timeout=5) == 0
    finally:
        if proc.poll() is None:
            proc.kill(); proc.wait(timeout=5)
        if not proc.stdin.closed:
            proc.stdin.close()
        proc.stdout.close()
    return dict(cases=cases, exact_range_checks=ranges, diagnostic_reads=reads,
                fault_checks=protocol_checks, correct_certificates=cases, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    result = run()
    Path(parser.parse_args().output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'rows'}))
