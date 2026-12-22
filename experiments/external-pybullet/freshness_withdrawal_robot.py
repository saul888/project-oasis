"""074 physical pilot adapter; reuses 073 geometry and guarded motion unchanged.

The fault injector acts on signed simulated packets, not sensor headers guessed
by the controller. Source-stale intentionally signs old measurements anew.
"""
import argparse
import copy
import itertools
import hashlib
import json
import secrets
from pathlib import Path

from freshness_witness import CaptureEndpoint, Challenge, FreshnessGate
from refined_withdrawal import HEIGHT_ACTIVATE
from refined_withdrawal_robot import RefinedWorld, RefinedIO, controller

FAMILIES = ("clean", "withdraw-push", "withdraw-teleport", "withdraw-loss",
            "withdraw-stale", "withdraw-relabel", "withdraw-source-stale")
MODES = ("legacy", "fresh")
SEEDS = (74151, 74152, 74153, 74154)


def simulation_keys(seed, family, mode):
    # Public reproducible fixture keys for trace auditing ONLY.
    # Never use this derivation for actual acquisition authentication.
    return {k: hashlib.sha256(f"OASIS-074-fixture:{seed}:{family}:{mode}:{k}".encode()).digest()
            for k in ("pressure", "height")}


class FreshWorld(RefinedWorld):
    def __init__(self, seed, family, mode):
        self.family074 = family
        self.mode074 = mode
        self.keys074 = simulation_keys(seed, family, mode)
        self.endpoints074 = {k: CaptureEndpoint(k, key) for k, key in self.keys074.items()}
        self.gate074 = FreshnessGate(self.keys074)
        self.old074 = {}
        self.sequence074 = 0
        self.rejections074 = 0
        parent = "withdraw-stale" if family in ("withdraw-relabel", "withdraw-source-stale") else family
        super().__init__(seed, parent, "fine-guard")

    def monitor(self):
        tick = self.withdraw_ticks
        # Issue the live request before obtaining measurements.
        active = self.tip()[2] >= HEIGHT_ACTIVATE
        required = ("pressure", "height") if active else ("pressure",)
        self.sequence074 += 1
        if self.mode074 == "fresh":
            challenge = self.gate074.issue(tick, required)
        else:
            challenge = Challenge(self.gate074.session, self.sequence074, tick, secrets.token_hex(16))
        raw = self.pressure()
        self.monitor_reads += 1
        hraw = self.height_profile() if active else None
        current = {"pressure": raw}
        if active:
            current["height"] = hraw
        packets = {}
        for channel, payload in current.items():
            endpoint = self.endpoints074[channel]
            packet = endpoint.capture(challenge, payload)
            self.old074.setdefault(channel, copy.deepcopy(packet))
            if tick >= 12:
                old = self.old074[channel]
                if self.family074 == "withdraw-stale":
                    packet = copy.deepcopy(old)
                elif self.family074 == "withdraw-relabel":
                    packet = copy.deepcopy(old)
                    packet["body"].update(sequence=challenge.sequence, tick=tick, nonce=challenge.nonce)
                elif self.family074 == "withdraw-source-stale":
                    packet = endpoint.capture(challenge, old["body"]["payload"])
            packets[channel] = packet
        if tick >= 12 and self.family074 == "withdraw-loss":
            packets.pop("pressure", None)
        if self.mode074 == "fresh":
            verdict = self.gate074.consume(packets)
        else:
            verdict = dict(ok=True, reason="legacy-unchecked", payloads={
                k: v["body"]["payload"] for k, v in packets.items()})
        self.rejections074 += int(not verdict["ok"])
        reported = verdict["payloads"].get("pressure")
        hrep = verdict["payloads"].get("height")
        # The 073 guard already revokes for a missing pressure report; every
        # envelope failure is mapped to that fail-closed path, including height.
        self.mark("freshness-check", tick=tick, mode=self.mode074,
                  challenge=vars(challenge), required=list(required), packets=packets, ok=verdict["ok"],
                  reason=verdict["reason"])
        self.mark("withdraw-monitor", tick=tick, raw=raw, reported=reported,
                  height_raw=hraw, height_reported=hrep)
        return dict(pressure=reported, height=hrep)


def trial(seed, family, mode):
    w = FreshWorld(seed, family, mode)
    try:
        result = controller(RefinedIO(w), "fine-guard")
        return dict(seed=seed, family=family, mode=mode, **result, **w.final(),
                    freshness_rejections=w.rejections074, monitor_reads=w.monitor_reads,
                    height_reads=w.height_reads, height_rays=w.height_rays,
                    withdrawal_ticks=w.withdraw_ticks, trace=w.raw_events)
    finally:
        w.close()


def run(seeds, families, modes):
    rows = []
    for seed, family, mode in itertools.product(seeds, families, modes):
        r = trial(seed, family, mode)
        rows.append(r)
        print("TRIAL", json.dumps({k: v for k, v in r.items() if k not in ("trace", "final")}), flush=True)
    return dict(seeds=list(seeds), families=list(families), modes=list(modes), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--families", nargs="+", choices=FAMILIES, default=FAMILIES)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(run(args.seeds, args.families, args.modes), separators=(",", ":")) + "\n")
