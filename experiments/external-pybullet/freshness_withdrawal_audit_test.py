"""Test independent audit against generated packet traces and tampering."""
import copy
from freshness_witness import FreshnessGate, CaptureEndpoint
from freshness_withdrawal_audit import key, audit_row


def fixture(family):
    row = dict(seed=74151, family=family, mode="fresh", monitor_reads=2,
               withdrawal_started=True, withdrawal_revoked=family == "withdraw-stale",
               verified=family == "clean", freshness_rejections=int(family == "withdraw-stale"),
               withdrawal_ticks=4, trace=[])
    keys = {c: key(row, c) for c in ("pressure", "height")}
    gate = FreshnessGate(keys, session="fixture")
    endpoints = {c: CaptureEndpoint(c, keys[c]) for c in keys}
    previous = None
    for tick in (0, 4):
        challenge = gate.issue(tick, keys)
        packets = {c: endpoints[c].capture(challenge, [tick]) for c in keys}
        if tick and family == "withdraw-stale":
            packets = previous
        previous = packets
        d = gate.consume(packets)
        row["trace"].extend([
            dict(kind="freshness-check", tick=tick, challenge=vars(challenge), mode="fresh",
                 required=list(keys), packets=packets, ok=d["ok"], reason=d["reason"]),
            dict(kind="withdraw-monitor", tick=tick, reported=d["payloads"].get("pressure"),
                 height_reported=d["payloads"].get("height"), height_raw=[tick]),
            dict(kind="guard-decision", decision=dict(ok=d["ok"])),
        ])
    if row["withdrawal_revoked"]:
        row["trace"] += [dict(kind="guard-hold"), dict(kind="withdraw-revoked")]
    else:
        row["trace"] += [dict(kind="withdraw-end")]
    return row


def test():
    for family in ("clean", "withdraw-stale"):
        row = fixture(family)
        assert audit_row(row)["rejected"] == int(family == "withdraw-stale")
        for mutate in (
            lambda r: r["trace"][0]["packets"]["pressure"]["body"].update(payload=[99]),
            lambda r: r["trace"][0]["challenge"].update(sequence=99),
            lambda r: r["trace"][1].update(reported=[99]),
        ):
            altered = copy.deepcopy(row)
            mutate(altered)
            try:
                audit_row(altered)
            except AssertionError:
                pass
            else:
                raise AssertionError("audit accepted tampered trace")
    print("Passed two independent replay cases and six tampered-trace checks")


if __name__ == "__main__":
    test()
