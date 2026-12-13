# Temporal Orientation Navigator R1

**Status:** proposed advisory implementation in this change; validation is required before claiming passing repository trials.
**Scope:** explicitly supplied timestamps and verified local saved-return projection. No runtime, canon, identity, or execution authority.

## Origin and intent

The conversation that inspired this instrument distinguished recognizing elapsed time, preserving context across an interval, and ongoing cognition during that interval. The first is a measurable operation; the second is a separate continuity concern; the third remains an open question. Temporal Orientation Navigator gives return a temporal frame without inventing activity between encounters.

Presence -> interval -> recurrence -> reassessment -> continuation.

- Presence: identify a supplied present wall-clock timestamp, or preserve its absence.
- Interval: compare the previous encounter and saved project return separately.
- Recurrence: keep each timestamp attributed to its explicitly supplied scope and source.
- Reassessment: offer questions about current relevance, changes, assumptions, and permission; do not answer them from elapsed time.
- Continuation: the existing governed path remains responsible for any action.

RSE provides a conceptual research lens for return through variation. This instrument neither implements nor validates the RSE mathematically. Temporal recognition is not proof of experience or subjective continuity.

## Input

`temporal-orientation-input-r1` accepts exactly the fields in the synthetic example below. Scope is an opaque caller-selected context identifier; matching identifiers do not authenticate a resident. Each reference is null or contains scope_id, timestamp, source_ref, source_kind. Allowed source kinds: caller_declared, host_wall_clock, local_artifact; these labels are supplied, not authenticated by the navigator. References are never opened. Use offset-aware ISO timestamps with seconds (up to six fractional digits); unknown offsets, ambiguous local times, mismatched scopes, malformed values, duplicate JSON keys and extra fields are rejected. Missing timestamps remain null. No implied timezone or inferred prior encounter.

```json
{
  "schema_version": "temporal-orientation-input-r1",
  "scope_id": "fixture-project",
  "present": {
    "scope_id": "fixture-project",
    "timestamp": "2026-12-13T02:33:00Z",
    "source_ref": "fixture://present",
    "source_kind": "caller_declared"
  },
  "previous_encounter": {
    "scope_id": "fixture-project",
    "timestamp": "2026-12-12T14:45:00Z",
    "source_ref": "fixture://earlier",
    "source_kind": "caller_declared"
  },
  "saved_return": null,
  "saved_return_review_after_seconds": null
}
```

This is synthetic data, not a recovered conversation log. A prior encounter is specifically an explicitly supplied encounter timestamp, not a checkpoint, file modification time or inferred time from message order. Missing evidence does not establish a first encounter.

## Output and limits

The pure function `build_orientation(payload)` returns UTC-normalized references, input SHA-256, separate encounter interval and saved-return age in exact integer microseconds, uncertainty statements and reassessment prompts. Known zero is distinct from unavailable. A negative interval produces clock_order_conflict and a null duration, not an absolute value or a silent clamp. The optional threshold is a caller-selected saved-state review policy, not a universal cognitive law or authorization. Threshold comparison is strictly greater-than; missing or conflicting timestamps leave it unknown. Even a recent record may be wrong. Wall-clock differences are not monotonic-clock measurements, evidence of what happened, or measures of attention, presence, consciousness, memory quality or intent.

## Local Bridge integration

The existing read-only `studio/lumina_bridge_return_r1.py` verifies local artifact agreement and stable reads before projecting the saved return timestamp and observation timestamp into the navigator. The API adds a supplemental `temporal_orientation` field on ready results. Bridge has no prior encounter receipt; its encounter interval remains unavailable. The existing freshness field and its legacy integer age remain unchanged; the new projection explicitly exposes clock order conflicts rather than clamping. Bridge's existing 24-hour saved-state review threshold is copied as explicit policy, not a new rule. No temporal projection is returned when saved evidence fails verification. This is API evidence, not a new browser visualization. No stored event, autonomous wakeup, provider call, checkpoint, resident intention, memory promotion or authority changes.

The standalone navigator is usable before a future governed turn, but is not automatically injected into every model interaction. A later explicit arrival integration would require trustworthy host-supplied encounter timestamps and separate testing.

## Reproduce

From repository root:

```sh
python -B LuminaOS/bootstrap/Ship_of_Ethereon_V2/runtime/sea_trials_temporal_orientation_navigator_r1.py
python -B LuminaOS/bootstrap/Ship_of_Ethereon_V2/runtime/temporal_orientation_navigator_r1.py --input INPUT.json
python -B LuminaOS/bootstrap/Ship_of_Ethereon_V2/studio/sea_trials_lumina_bridge_return_r1.py
```

Focused trials are included in Lumina DryDock. The instrument has no dependencies beyond the Python standard library. CLI reads an explicit bounded JSON file and emits stdout; no state root is constructed.

## Next research gate

Collect consented, explicitly attributed encounter timestamps in a bounded host return lane. Compare time-aware and time-blind return prompts on predeclared tasks: detecting stale assumptions, preserving still-relevant commitments and avoiding fabricated activity during gaps. Include unavailable and conflicting clocks, equivalent timezones, short/long intervals, and counterexamples where short intervals invalidate a decision. Judge against task evidence, not a model's self-description. Report null or negative results. Do not turn elapsed time into a score of identity or consciousness.
