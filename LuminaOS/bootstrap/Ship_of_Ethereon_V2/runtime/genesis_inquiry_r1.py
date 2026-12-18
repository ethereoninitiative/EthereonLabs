"""Genesis Inquiry R1: bounded, deterministic inquiry opportunities.

Standalone experiment. No model calls, persistence, wake, execution or authority.
The caller supplies bounded snapshots, declared expectations and dismissed IDs.
"""
from __future__ import annotations

import hashlib
import json
import math

MAX_FIELDS = 64
MAX_TEXT = 512
MAX_DISMISSED = 256
RANK = {"mismatch": 0, "missing": 1, "changed": 2, "unexplored": 3}


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def snapshot(value):
    if type(value) is not dict or len(value) > MAX_FIELDS:
        raise ValueError("expected bounded snapshot")
    for key, item in value.items():
        if type(key) is not str or not key.strip() or len(key) > MAX_TEXT:
            raise ValueError("invalid snapshot key")
        if type(item) not in (str, int, float, bool, type(None)):
            raise ValueError("snapshot values must be scalar")
        if type(item) is str and len(item) > MAX_TEXT:
            raise ValueError("snapshot text too long")
        if type(item) is int and item.bit_length() > 256:
            raise ValueError("snapshot integer too large")
        if type(item) is float and not math.isfinite(item):
            raise ValueError("nonfinite snapshot value")
    return dict(value)


def equal(a, b):
    return digest(a) == digest(b)


def propose(*, current, previous, expectations, dismissed=()):
    """Return at most one structured candidate, not a resident intention.

    Prior and current are caller-provided observations, not verified facts.
    An empty/stable state may produce no candidate. No timer is consulted.
    """
    current, previous, expectations = map(
        snapshot, (current, previous, expectations))
    if type(dismissed) not in (list, tuple) or len(dismissed) > MAX_DISMISSED:
        raise ValueError("expected bounded dismissal list")
    if any(type(x) is not str or len(x) != 64
           or any(c not in "0123456789abcdef" for c in x) for x in dismissed):
        raise ValueError("invalid dismissed candidate ID")
    candidates = []

    def add(kind, key, evidence):
        signal = {"kind": kind, "subject": key, "evidence": evidence}
        identifier = digest(signal)
        if identifier not in dismissed:
            candidates.append({"candidate_id": identifier, **signal})

    for key, expected in expectations.items():
        if key not in current:
            add("missing", key, {"expected": expected})
        elif not equal(current[key], expected):
            add("mismatch", key, {"expected": expected, "observed": current[key]})

    for key, observed in current.items():
        if key not in previous:
            add("unexplored", key, {"observed": observed})
        elif not equal(previous[key], observed):
            add("changed", key, {"prior": previous[key], "observed": observed})
    for key, prior in previous.items():
        if key not in current and key not in expectations:
            add("missing", key, {"prior": prior})

    candidates.sort(key=lambda row: (RANK[row["kind"]], row["subject"],
                                     row["candidate_id"]))
    return {
        "schema_version": "genesis-inquiry-r1",
        "input_hash": digest({"current": current, "previous": previous,
                              "expectations": expectations,
                              "dismissed": sorted(set(dismissed))}),
        "candidate": candidates[0] if candidates else None,
        "eligible_count": len(candidates),
        "selection_policy": "fixed host heuristic; not resident preference",
        "provenance": "caller-supplied state; no identity authentication",
        "authority_effect": False,
        "wake_requested": False,
        "intention_created": False,
    }
