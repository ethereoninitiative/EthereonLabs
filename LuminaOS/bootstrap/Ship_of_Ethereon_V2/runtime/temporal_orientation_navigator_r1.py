"""Temporal Orientation Navigator R1: deterministic, advisory wall-time comparison.

Compare explicitly supplied references, not presumed cognitive activity.
No clock reads, locator resolution, stores, provider calls or execution.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

INPUT_SCHEMA = "temporal-orientation-input-r1"
SCHEMA = "temporal-orientation-navigator-r1"
MAX_BYTES = 65536
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII)
BOUNDARY = (
    "Advisory comparison of supplied wall-clock timestamps, not a measure of subjective time. "
    "Sources are not authenticated here; no activity, identity, authority, consent or cognition "
    "during an interval is inferred. A fresh governed decision remains required."
)
FIELDS = {"schema_version", "scope_id", "present", "previous_encounter", "saved_return",
          "saved_return_review_after_seconds"}
SOURCE_KINDS = {"caller_declared", "host_wall_clock", "local_artifact"}


def _text(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label} must be nonempty text of at most {limit} characters")
    return value


def _record(value, scope, label):
    if value is None:
        return None, None
    if not isinstance(value, dict) or set(value) != {"scope_id", "timestamp", "source_ref", "source_kind"}:
        raise ValueError(f"{label} must be null or a timestamp reference")
    if value["scope_id"] != scope:
        raise ValueError(f"{label} scope mismatch")
    stamp = _text(value["timestamp"], label + ".timestamp", 40)
    source = _text(value["source_ref"], label + ".source_ref", 2048)
    kind = value["source_kind"]
    if not isinstance(kind, str) or kind not in SOURCE_KINDS:
        raise ValueError(f"{label} has unknown source kind")
    if not STAMP.fullmatch(stamp) or stamp.endswith("-00:00"):
        raise ValueError(f"{label} requires an explicit known UTC offset and seconds")
    try:
        instant = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"{label} timestamp is invalid") from exc
    return {"scope_id": scope, "timestamp": stamp, "timestamp_utc": instant.isoformat(),
            "source_ref": source, "source_kind": kind}, instant


def _interval(present, prior):
    if present is None or prior is None:
        return {"status": "unavailable", "elapsed_microseconds": None}
    delta = present - prior
    micros = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    if micros < 0:
        return {"status": "clock_order_conflict", "elapsed_microseconds": None}
    return {"status": "known", "elapsed_microseconds": micros}


def build_orientation(payload):
    """Deterministic projection; sources remain attributed, not verified."""
    if not isinstance(payload, dict) or set(payload) != FIELDS:
        raise ValueError("unexpected temporal orientation input fields")
    if payload["schema_version"] != INPUT_SCHEMA:
        raise ValueError("unexpected schema_version")
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise ValueError("input exceeds 64 KiB")
    scope = _text(payload["scope_id"], "scope_id", 200)
    threshold = payload["saved_return_review_after_seconds"]
    if threshold is not None and (type(threshold) is not int or not 0 <= threshold <= 3155760000):
        raise ValueError("review threshold must be null or bounded nonnegative integer seconds")
    present, p = _record(payload["present"], scope, "present")
    encounter, e = _record(payload["previous_encounter"], scope, "previous_encounter")
    saved, s = _record(payload["saved_return"], scope, "saved_return")
    encounter_gap = _interval(p, e)
    saved_age = _interval(p, s)
    exceeded = None
    if threshold is not None and saved_age["status"] == "known":
        exceeded = saved_age["elapsed_microseconds"] > threshold * 1000000
    uncertainties = []
    if p is None:
        uncertainties.append("Present timestamp not supplied.")
    if e is None:
        uncertainties.append("Previous encounter timestamp not supplied; first encounter is not established.")
    if s is None:
        uncertainties.append("Saved return timestamp not supplied.")
    if any(x["status"] == "clock_order_conflict" for x in (encounter_gap, saved_age)):
        uncertainties.append("Timestamp order conflicts; verify sources or clock before interpreting elapsed time.")
    return {
        "schema_version": SCHEMA, "scope_id": scope,
        "input_sha256": sha256(encoded).hexdigest(),
        "present": present, "previous_encounter": encounter, "saved_return": saved,
        "encounter_interval": encounter_gap, "saved_return_age": saved_age,
        "review_policy": {"saved_return_review_after_seconds": threshold,
                          "threshold_exceeded": exceeded,
                          "basis": "explicit caller policy; not expiry or permission"},
        "reassessment": {
            "questions": [
                "Which prior intentions are still relevant?",
                "What has changed, and what evidence supports the change?",
                "What assumptions, permissions or time-sensitive facts need rechecking?",
                "What should be continued, revised, suspended or left unresolved?"
            ],
            "changes_during_interval": "unknown",
            "action_selected": False,
        },
        "uncertainties": uncertainties,
        "read_only": True, "references_opened": False, "references_authenticated": False,
        "execution_authorized": False, "identity_authenticated": False,
        "ongoing_cognition_inferred": False, "authority_boundary": BOUNDARY,
    }


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("nonfinite JSON number")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds 64 KiB")
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_reject_constant)
        print(json.dumps(build_orientation(payload), indent=2, sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        print(f"temporal-orientation: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
