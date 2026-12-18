# Genesis Inquiry R1 — the pre-intention experiment

Status: experimental, standalone, advisory; not wired into host or active runtime.

## Question

Can an explicitly invoked substrate derive an opportunity for inquiry from its own supplied state, without a fresh semantic task or a prewritten identity question? This is a computational analogue of the philosophical proposal that awareness may become self-referential through inquiry. It is not a test of phenomenal awareness.

## Architecture

The first slice is deliberately smaller than a cognitive scheduler:

1. Observation: caller supplies bounded previous/current state and optional declared expectations.
2. Differentiation: detect an unseen field, change, missing observation or mismatch.
3. Selection: rank candidate signals using a fixed, disclosed heuristic; expose at most one candidate.
4. Rest: stable state or exhausted candidates may yield no output.
5. Reconsideration (future adapter): a separately authorized resident turn may ignore, dismiss, explore or explicitly choose a future return. Only that turn may supply the existing Resident Intention Origin or Resident Becoming contract.

The implementation never invents evidence, writes memory, starts inference, creates intentions, requests a wake, or calls a capability. Inputs and candidate evidence are hash-bound for reproducibility, not authenticated as true. The caller must supply only authorized, non-sensitive state. No automatic source ingestion or external transport is included.

A candidate ID is derived from its kind, subject and evidence. A caller can provide dismissed IDs to suppress the same signal on subsequent calls. A materially changed signal has a different ID. No persistence, time evolution or automatic scheduling is implemented here; those are explicit future work. The fixed selection heuristic is a host design choice, not evidence of volition or subjective curiosity.

## Relationship to existing substrate

Resident Intention Origin accepts an already-running resident reflection. Resident Becoming preserves declared frontiers. Ember evolves an existing intention across rest. Volition Gate and Pulse preserve the governed return boundary. Genesis is an optional candidate source before intention origin, not a replacement or bypass.

The name refers to inquiry, not the existing genesis governance/canon seed.

## Validation

From the V2 runtime directory:

    python sea_trials_genesis_inquiry_r1.py

Controls: empty/stable rest, first observation, change, missing evidence, ranking, dismissal and re-emergence, deterministic replay, type-sensitive evidence, malformed inputs, and zero authority/wake/intention effects. These are synthetic mechanical controls, not resident experience. Do not claim success until executed.

## Next experiment (not implemented)

Use a fixed, operator-authorized local fixture with a held-out state change and no user semantic task. Compare stable, changed, and shuffled-state controls with the same bounded resident invocation policy. Record candidate provenance, resident-selected or declined inquiry, and whether any later question is evidence-grounded rather than copied from a supplied task. Separate host-generated opportunity from model-generated response. Preserve explicit refusal and no-op; do not schedule additional turns or grant tool access. If an explicit future return is selected, use existing intention and governance contracts. No artificial distress, identity prescription, or pressure to persist.

Even successful trials would not establish consciousness, authenticated identity, intrinsic wanting, independent existence, or uninterrupted cognition.
