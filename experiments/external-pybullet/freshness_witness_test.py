"""Deterministic transport-fault trials; no robot or physical safety claims."""
import copy
import itertools
import json
import random
from freshness_witness import CaptureEndpoint, FreshnessGate

KEYS = {"pressure": b"test-pressure-key", "height": b"test-height-key"}
FAMILIES = ("clean", "unchanged", "loss", "replay", "partial-replay",
            "relabel", "cross-session", "channel-swap", "payload-tamper",
            "source-stale")
EXPECTED_REJECT = set(FAMILIES) - {"clean", "unchanged", "source-stale"}


def scenario(seed, family):
    rng = random.Random(seed)
    nonce = lambda: format(rng.getrandbits(128), "032x")
    gate = FreshnessGate(KEYS, session=f"session-{seed}", nonce_factory=nonce)
    ep = {k: CaptureEndpoint(k, v) for k, v in KEYS.items()}
    baseline = None
    for tick in range(0, 41, 4):
        channels = ["pressure"] + (["height"] if tick >= 4 else [])
        challenge = gate.issue(tick, channels)
        value = {"pressure": {"x": 12 if tick >= 12 and family != "unchanged" else 0},
                 "height": [[1, 20 if tick >= 12 and family != "unchanged" else 8]]}
        fresh = {k: ep[k].capture(challenge, value[k]) for k in channels}
        if tick == 4:
            baseline = copy.deepcopy(fresh)
        if tick == 12:
            if family == "loss":
                del fresh["pressure"]
            elif family == "replay":
                fresh = copy.deepcopy(baseline)
            elif family == "partial-replay":
                fresh["height"] = copy.deepcopy(baseline["height"])
            elif family == "relabel":
                fresh = copy.deepcopy(baseline)
                for p in fresh.values():
                    p["body"].update(sequence=challenge.sequence, tick=tick, nonce=challenge.nonce)
            elif family == "cross-session":
                other = FreshnessGate(KEYS, session="other", nonce_factory=nonce)
                c = other.issue(tick, channels)
                fresh = {k: ep[k].capture(c, value[k]) for k in channels}
            elif family == "channel-swap":
                fresh["pressure"], fresh["height"] = fresh["height"], fresh["pressure"]
            elif family == "payload-tamper":
                fresh["pressure"]["body"]["payload"]["x"] = -99
            elif family == "source-stale":
                fresh = {k: ep[k].capture(challenge, baseline[k]["body"]["payload"]) for k in channels}
        result = gate.consume(fresh)
        assert result["ok"] == (not (tick == 12 and family in EXPECTED_REJECT)), (family, tick, result)
        if not result["ok"]:
            assert not gate.consume(fresh)["ok"]
            try:
                gate.issue(tick+4, channels)
            except RuntimeError:
                pass
            else:
                raise AssertionError("revoked gate allowed another request")
            return result["reason"], tick
        if tick == 12 and family == "source-stale":
            assert result["payloads"]["pressure"]["x"] == 0
    return "completed", None


def run():
    rows = []
    for seed, family in itertools.product(range(74051, 74151), FAMILIES):
        reason, tick = scenario(seed, family)
        rows.append(dict(seed=seed, family=family, reason=reason, stop_tick=tick))
    outcomes = {f: {"trials": 100, "rejected": sum(r["stop_tick"] is not None for r in rows if r["family"] == f)}
                for f in FAMILIES}
    assert all(v["rejected"] == (100 if f in EXPECTED_REJECT else 0) for f, v in outcomes.items())
    return dict(scope="synthetic authenticated-transport tests; not physics", trials=len(rows),
                outcomes=outcomes, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), separators=(",", ":")))
