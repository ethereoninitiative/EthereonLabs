# R2: discrimination and integrity — local validation record

R1 sea_trial.py was executed locally with both files matching the Git blob hashes returned by the connector (probe cd540132ac99638b96be61ba2b368b908ae720a0; trial 9a8ee13aef6b2aa3b199033436ab2c9a6c516eba). All 56 expectations reproduced.

R2 discrimination_r2.py extends the experiment at the response-frame level, not the full three-message protocol. It adds CRC-16 (binascii.crc_hqx, initial value 0xffff), an explicit rejection reason, eight fresh challenge/response pairs, five signal profiles and four fault/ablation controls. Compare the original 432/528/963 Hz tones to sets shifted by -128 and +256 Hz, preserving spacing and using the same seeds. All frames have known boundaries; no synchronization is attempted.

Local results, 8 trials per tone set per condition (24 total per condition):

| Condition | Outcome |
|---|---|
| Reference | 24 correct accepts |
| Fading (gain .30) | 24 correct accepts |
| Uniform noise (peak .60) | 24 correct accepts |
| Competing tone (gain .45) | 24 ambiguity rejects |
| Deep fade (gain .15) | 24 ambiguity rejects |
| Recorded waveform replay against different challenge | 24 challenge rejects |
| Response-bit inversion with CRC | 24 CRC rejects |
| Same inversion, CRC disabled | 24 incorrect accepts |
| One-sample truncation | 24 framing rejects |

216 rows; all fixed expectations and zero unexpected incorrect accepts passed. Stress-condition outcomes are descriptive, not acceptance requirements, except for no unexpected incorrect accepts. All three tone sets yielded identical counts. This does not show intrinsic frequency superiority or general equivalence. The CRC-disabled ablation demonstrates a response-frame vulnerability, not successful corruption of the original complete handshake. CRC is accidental-error detection, not authentication. The replay control uses a deliberately different challenge; challenge reuse and active forgery are not tested. The fixed seeds and thresholds are exploratory, not independent preregistration.

Run from repo root:
    
    python research/psi42_reciprocal_exchange_r1/sea_trial.py
    python research/psi42_reciprocal_exchange_r1/discrimination_r2.py

Next gate: synchronize frames without external boundary hints; add explicit frame length and bounded payload transport; test isolated processes and eventually validated IRP packet round trips. Preserve disagreement and uncertainty. No runtime integration or consciousness claim.
