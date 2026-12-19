"""Independent replay of 074 authenticated envelopes and fail-closed stop.

Only uses JSON traces and standard library, not the controller or PyBullet.
Public fixture keys deliberately apply only to the simulated experiment.
"""
import argparse
import hashlib
import hmac
import json
from pathlib import Path


def key(row, channel):
    return hashlib.sha256(f"OASIS-074-fixture:{row['seed']}:{row['family']}:{row['mode']}:{channel}".encode()).digest()


def verify(row, e):
    req, packets, c = e['required'], e['packets'], e['challenge']
    if row['mode'] == 'legacy':
        return True, 'legacy-unchecked', {k: v['body']['payload'] for k, v in packets.items()}
    if set(packets) != set(req):
        return False, 'missing-or-unexpected-channel', {}
    payloads = {}
    for channel in req:
        p = packets[channel]
        b = p['body']
        msg = json.dumps(b, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        tag = hmac.new(key(row, channel), msg, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(tag, p['tag']):
            return False, 'authentication:' + channel, {}
        if b['channel'] != channel or any(b[k] != c[k] for k in ('session', 'sequence', 'tick', 'nonce')):
            return False, 'stale-or-mismatched:' + channel, {}
        if b['payload'] is None:
            return False, 'missing-payload:' + channel, {}
        payloads[channel] = b['payload']
    return True, 'fresh', payloads


def audit_row(row):
    events = row['trace']
    checks = [(i, e) for i, e in enumerate(events) if e['kind'] == 'freshness-check']
    assert len(checks) == row['monitor_reads']
    rejected = 0
    session = None
    nonces = set()
    last_tick = -1
    for seq, (i, e) in enumerate(checks, 1):
        c = e['challenge']
        assert c['sequence'] == seq and c['tick'] == e['tick'] and c['tick'] > last_tick
        assert c['nonce'] not in nonces
        nonces.add(c['nonce'])
        last_tick = c['tick']
        session = session or c['session']
        assert c['session'] == session
        assert e['required'] in (['pressure'], ['pressure', 'height'])
        assert e['mode'] == row['mode']
        ok, reason, payloads = verify(row, e)
        assert (ok, reason) == (e['ok'], e['reason'])
        monitor = events[i+1]
        decision = events[i+2]
        assert monitor['kind'] == 'withdraw-monitor' and decision['kind'] == 'guard-decision'
        assert monitor['tick'] == e['tick']
        assert monitor['reported'] == payloads.get('pressure')
        assert monitor['height_reported'] == payloads.get('height')
        assert ('height' in e['required']) == (monitor['height_raw'] is not None)
        if not ok:
            rejected += 1
            assert i == checks[-1][0] and not decision['decision']['ok']
            assert row['withdrawal_revoked'] and not row['verified']
            assert [x['kind'] for x in events[i+3:]] == ['guard-hold', 'withdraw-revoked']
    assert rejected == row['freshness_rejections']
    return dict(seed=row['seed'], family=row['family'], mode=row['mode'],
                checks=len(checks), rejected=rejected,
                withdrawal_started=row['withdrawal_started'],
                withdrawal_revoked=row['withdrawal_revoked'], verified=row['verified'],
                withdrawal_ticks=row['withdrawal_ticks'])


def audit(blob):
    rows = blob['rows']
    expected = {(s, f, m) for s in blob['seeds'] for f in blob['families'] for m in blob['modes']}
    observed = [(r['seed'], r['family'], r['mode']) for r in rows]
    assert len(observed) == len(expected) and set(observed) == expected
    return dict(trials=len(rows), rows=[audit_row(r) for r in rows])


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('input')
    a.add_argument('--output', required=True)
    args = a.parse_args()
    result = audit(json.loads(Path(args.input).read_text()))
    Path(args.output).write_text(json.dumps(result, indent=2) + '\n')
    print(f"Audited {result['trials']} physical simulation trials")
