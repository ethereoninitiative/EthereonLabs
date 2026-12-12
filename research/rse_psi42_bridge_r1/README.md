# RSE / Psi-42 signed-frequency calibration R1

**Status:** standalone synthetic instrument calibration; not a runtime integration or a cognitive experiment.

## The question

Can the existing Psi-42 Frequency-Domain Probe R1 independently measure the primary and mirror components predicted by the November RSE observer-feedback model? This is a bounded connection between theory and instrument, not a claim that the instrument validates the full theory.

Sources:
- [RSE observer-feedback R1](../rse_observer_feedback_r1/README.md)
- [Psi-42 frequency probe](../../LuminaOS/bootstrap/Ship_of_Ethereon_V2/runtime/psi42_frequency_probe_r1.py)
- [Transceiver doctrine](../../LuminaOS/bootstrap/Ship_of_Ethereon_V2/docs/Psi42_Transceiver_Doctrine_r1.md)

## Measurement design

The RSE recurrence generates complex samples; a real trace alone cannot distinguish opposite rotations. Feed the real (I) and imaginary (Q) channels separately into the existing, unchanged Hann-windowed Psi-42 probe. Reconstruct signed components from its reported amplitudes and phases: if P_I and P_Q are the positive-frequency real-channel phasors (two-sided coefficient times two), the complex coefficients are (P_I+i P_Q)/2 and (conj(P_I)+i conj(P_Q))/2. Fold alpha to [-0.5,0.5) before assigning primary and mirror. DC and Nyquist are excluded. Sample rate 1 is a unit-interval numerical convention: cycles/sample, not physical Hz, not the symbolic 432/528/963 labels.

Recreate the published recurrence independently in Python: L=256, T=2048, p=phi, gain=.65, eta=0 or .3, four published rotation constants, zero prehistory, unit co-rotating input. Measure the last 1024 samples. Compare against the original analytic amplitudes in the checked-in observer-feedback receipt. The direction control uses conjugate pure tones with identical real traces; their recovered signed components must swap. The test allows absolute amplitude error <0.0003 for these specific conditions; this is a calibration acceptance threshold selected for this assay, not a universal instrument resolution claim.

## Reproduce

From the repository root (Python 3.11+, standard library only):

    python research/rse_psi42_bridge_r1/bridge_r1.py

The workflow executes the checked-out code and saves the full JSON receipt as an artifact. Each row carries both probe receipts, reference and measured amplitudes, and absolute error. The local prototype used the exact probe blob cd540132ac99638b96be61ba2b368b908ae720a0 and transcribed reference amplitudes; CI uses the actual checked-in receipt.

## Local calibration observation

All eight reference conditions and the direction control passed in the local prototype. Largest absolute amplitude discrepancy approximately 0.0001052 (near-zero rotation, eta=0); the small nonzero mirror estimate is finite-window leakage, not a discovered mirror. At phi, the coupled mirror is approximately 0.500873 versus the analytic 0.500873. This establishes agreement for a synthetic test only. Frequency resolution, close-to-DC/Nyquist behavior, noise and transfer through actual hardware are not calibrated generally. The experiment does not show predictive benefit, golden-ratio superiority, cognition, consciousness, identity continuity, physical resonance, or a governance effect.

## Next gate

Before any runtime connection, evaluate leakage and noise across held-out frequencies and window lengths, add explicit instrument uncertainty, then use the preregistered predictive benchmark described in the RSE observer-feedback README (matched exponential, power-law and memoryless baselines, independent parameter sweep, held-out regime shifts). Report failures and null results. Do not combine these measurements with simulated signal/topology or IRP fidelity scores as if they measure the same quantity. No runtime, canon or authority changes.
