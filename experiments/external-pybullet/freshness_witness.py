"""074: authenticated capture envelopes for withdrawal evidence.

Threat model: independent acquisition endpoints, trusted controller tick and
key material; transport may lose, replay, duplicate or modify envelopes.
Authentication proves a cooperating endpoint signed a capture, not that its
sensor actually refreshed. Never treat this as physical safety evidence.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import secrets


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


@dataclass(frozen=True)
class Challenge:
    session: str
    sequence: int
    tick: int
    nonce: str


class CaptureEndpoint:
    def __init__(self, channel, key):
        self.channel = channel
        self._key = key

    def capture(self, challenge, payload):
        body = dict(channel=self.channel, session=challenge.session,
                    sequence=challenge.sequence, tick=challenge.tick,
                    nonce=challenge.nonce, payload=payload)
        # Detached snapshot: later payload mutation cannot silently alter capture.
        body = json.loads(canonical(body))
        tag = hmac.new(self._key, canonical(body), hashlib.sha256).hexdigest()
        return dict(body=body, tag=tag)


class FreshnessGate:
    def __init__(self, keys, session=None, nonce_factory=None):
        self._keys = dict(keys)
        self.session = session or secrets.token_hex(16)
        self._nonce = nonce_factory or (lambda: secrets.token_hex(16))
        self._sequence = 0
        self._last_tick = -1
        self._pending = None
        self._revoked = False

    def issue(self, tick, channels):
        if self._revoked or self._pending is not None:
            raise RuntimeError("revoked or outstanding request")
        if type(tick) is not int or tick <= self._last_tick:
            raise ValueError("capture ticks must strictly increase")
        channels = tuple(channels)
        if not channels or len(set(channels)) != len(channels) or not set(channels) <= self._keys.keys():
            raise ValueError("invalid required channels")
        self._sequence += 1
        self._last_tick = tick
        c = Challenge(self.session, self._sequence, tick, self._nonce())
        self._pending = (c, channels)
        return c

    def consume(self, packets):
        if self._revoked or self._pending is None:
            return dict(ok=False, reason="no-live-request", payloads={})
        c, channels = self._pending
        self._pending = None  # one use, even for a failed check

        def reject(reason):
            self._revoked = True
            return dict(ok=False, reason=reason, payloads={})

        if not isinstance(packets, dict) or set(packets) != set(channels):
            return reject("missing-or-unexpected-channel")
        values = {}
        for channel in channels:
            packet = packets[channel]
            try:
                if not isinstance(packet, dict) or set(packet) != {"body", "tag"}:
                    return reject("malformed:" + channel)
                body = packet["body"]
                if set(body) != {"channel", "session", "sequence", "tick", "nonce", "payload"}:
                    return reject("malformed:" + channel)
                expected = hmac.new(self._keys[channel], canonical(body), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, packet["tag"]):
                    return reject("authentication:" + channel)
                if (body["channel"], body["session"], body["sequence"], body["tick"], body["nonce"]) != (
                        channel, c.session, c.sequence, c.tick, c.nonce):
                    return reject("stale-or-mismatched:" + channel)
                if body["payload"] is None:
                    return reject("missing-payload:" + channel)
                values[channel] = body["payload"]
            except (TypeError, KeyError, ValueError, OverflowError):
                return reject("malformed:" + channel)
        return dict(ok=True, reason="fresh", payloads=values)
