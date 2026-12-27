# Psi-42 reciprocal exchange R1

Standalone synthetic transport experiment, not a runtime integration. Uses the existing frequency-domain probe without modifying it. The question is whether two simulated endpoints can exchange independently generated challenges over a sampled waveform and verify a three-message round trip, rather than merely detect a tone.

432 Hz and 528 Hz encode binary symbols; 963 Hz marks the frame. These assignments are engineering conventions, not claims about special frequencies or cognitive effects. Samples use a nominal 4096 Hz rate, 128 samples per symbol, known frame/symbol boundaries, randomized phase, gain 0.65 and bounded uniform additive noise with peak 0.12.

A sends its challenge; B returns that challenge and B's own challenge; A returns B's challenge and its original challenge. Completion requires B to accept the final acknowledgement. Distinct deterministic PRNG streams supply the challenges. This is a simulation in one process, not independent physical endpoints or an authentication protocol.

Acceptance: all eight healthy trials complete, and each of six fault conditions fails completion on all eight trials: self-echo, stale/mismatched challenge, silence, truncation, missing final acknowledgement, wrong acknowledgement. The stale condition is a constructed mismatch rather than a recorded replay. The controls do not address active forgery, all bit errors, timing offsets, real acoustic channels, or statistically independent validation. Thresholds are prototype settings, not preregistered estimates. A local reconstructed amplitude-probe implementation passed all 56 checks; the repository probe must be tested independently.

Run from the repository root:

    python research/psi42_reciprocal_exchange_r1/sea_trial.py

The script prints a JSON receipt and returns a nonzero exit status if any expectation fails.

Next gates: compare arbitrary matched tone sets; sweep held-out phase/noise/gain and timing offsets, add frame integrity and synchronization, and separate endpoints into isolated processes with an explicit transport. Only then consider carrying validated IRP packets, retaining disagreement and provenance. RSE feedback remains a separate research lane until the instrument uncertainty and predictive benchmark gates are met.

No change to runtime authority, canon, governance, identity, or consciousness claims.
