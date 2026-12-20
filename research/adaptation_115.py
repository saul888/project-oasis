"""Sensor-only manipulation policy. No simulator, seed or scene imports."""

import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Target:
    x: float
    y: float
    top: float

    def shifted(self, dx):
        return replace(self, x=self.x + dx)


@dataclass(frozen=True)
class Command:
    channel: int
    travel: float


POLICIES = (
    "direct",
    "periodic",
    "geometry",
    "geometry_retry",
    "probe_once",
    "probe_retry",
    "adaptive",
)
PROBE = 0.030
TOLERANCE = 0.012


def estimate_response(before, during):
    """Estimate signed motion per metre of commanded travel, allowing abstention."""
    if before is None or during is None:
        return None
    if abs(before.y - during.y) > 0.01 or abs(before.top - during.top) > 0.01:
        return None
    slope = (during.x - before.x) / PROBE
    if abs(slope) <= 0.18:
        return 0.0
    if 0.24 <= abs(slope) <= 1.35:
        return slope
    return None


def plan(policy, command, io):
    """Use only camera readings, a public belt command and measured finger gaps.

    The scene advances the same amount in each pre-grasp slot even if idle.
    A missing frame is never evidence for a stationary target.
    """
    if policy not in POLICIES:
        raise ValueError(policy)
    state = {
        "replans": 0,
        "retries": 0,
        "response": None,
        "forecast": None,
        "grasped": False,
        "reason": "unseen",
        "first_guess": None,
        "alternate": False,
    }

    def revise(old, new):
        if new is None:
            return old
        if old is not None and math.hypot(old.x - new.x, old.y - new.y) > TOLERANCE:
            state["replans"] += 1
        return new

    target = io.look("initial")
    io.approach(target)
    # Reacquire after the first motion. Direct tracking waits until the end.
    anchor = None
    if policy != "direct":
        anchor = io.look("before")
        target = revise(target, anchor)
    coefficient = None
    for slot in range(2):
        # Reserve one frame for direct confirmation after motion. A second
        # intervention is useful only if the first left the effect ambiguous.
        probe = (
            policy in ("adaptive", "probe_once", "probe_retry")
            and anchor is not None
            and abs(command.travel) > TOLERANCE
            and coefficient is None
            and io.remaining >= 2
            and (slot == 0 or policy != "probe_once")
        )
        during = io.probe(slot, probe)
        if probe:
            coefficient = estimate_response(target, during)
        elif policy == "periodic" and io.remaining >= 2:
            target = revise(target, io.look(f"periodic{slot}"))

    state["response"] = coefficient
    if target is not None and policy not in ("direct", "periodic"):
        # Nominal lane-to-channel correspondence is a fallible prior.
        gain = (
            float(int(target.y > 0) == command.channel)
            if coefficient is None
            else coefficient
        )
        forecast = target.shifted(gain * command.travel)
        state["forecast"] = [forecast.x, forecast.y]
        target = revise(target, forecast)
    io.execute_command()
    if policy == "periodic" and io.remaining >= 2:
        target = revise(target, io.look("after"))
    io.wait_for_confirmation()
    # With one frame left and a measured effect, defer the frame until
    # tactile feedback signals a miss. Keep the goal and the drop plan.
    defer = policy == "adaptive" and coefficient is not None and io.remaining == 1
    confirmation = None if defer else io.look("confirm")
    target = revise(target, confirmation)
    if target is None:
        return state
    state["first_guess"] = [target.x, target.y]
    for attempt in range(2):
        gap = io.grasp(target)
        if 0.012 < gap < 0.067:
            state.update(grasped=True, reason="released")
            io.place(target)
            return state
        state["reason"] = "empty_grasp"
        if attempt:
            break
        fallback = (
            policy in ("adaptive", "geometry_retry")
            and anchor is not None
            and confirmation is None
            and abs(command.travel) > TOLERANCE
        )
        if not io.remaining and not fallback:
            break
        io.clear()
        updated = io.look("recovery") if io.remaining else None
        if updated is None and fallback:
            # Simulation-only search over the two nominal endpoints. A failed
            # grasp is evidence against the current endpoint, never proof.
            candidates = (anchor, anchor.shifted(command.travel))
            updated = max(candidates, key=lambda x: abs(x.x - target.x))
            state["alternate"] = True
        if updated is None:
            state["reason"] = "recovery_unseen"
            break
        target = revise(target, updated)
        state["retries"] += 1
    return state
