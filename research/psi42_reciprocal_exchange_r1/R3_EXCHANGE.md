# R3 — Interresident waveform exchange

Opt-in research harness, no runtime/governance/authority changes. Uses the existing classical Psi-42 frequency probe and existing IRP-R1 validation and preservation witness. No external model or provider is contacted.

Two spawned Python processes receive only their local validated IRP bundles. A sends its declarations and fresh nonce; B returns its own declarations, the offer digest and both nonces; A returns the combined exchange digest and both nonces. B verifies the acknowledgement. Peer traffic is PCM16 bytes on a duplex local pipe, never JSON objects or pickle. The parent receives separate audit reports after the exchange; those reports do not drive peer decisions. This is ordinary process separation, not an adversarial sandbox or authenticated identity.

The bounded transport uses the 432/528 Hz symbols and 963 Hz marker of R1, an eight-symbol preamble, explicit compressed length, CRC32 and bounded canonical UTF-8 JSON. The receiver searches for an onset within one symbol period; sample rate and symbol clock remain fixed. Leading and trailing low-amplitude samples and additive noise are synthetic. Maximum JSON 64 KiB, compressed data 8 KiB, PCM size bounded; decompression and JSON validation fail closed. CRC detects accidental corruption; nonces bind this exchange but do not prevent active forgery. Nothing in received packets is executed.

The demonstration uses the repository's three declared synthetic fixtures: A holds the first two (thermal drift); B holds the minority position (sensor noise). Both endpoints must independently recover the complete exchange. The existing witness must confirm complete packets, uncertainty, distinct declared authorship and minority disagreement in both views. Parent compares against the original declarations, not hidden cognitive state.

Additional controls: four short frames with unknown onset; CRC corruption, truncation and silence; and a direct preservation-witness test of a resealed minority rewrite (not sent over the channel). These are targeted prototype controls, not a general reliability or physical-frequency superiority study.

Run from the repository root:

    python research/psi42_reciprocal_exchange_r1/irp_exchange_r3.py

Output is a JSON receipt. Nonzero exit on failed checks. GitHub Actions runs against checked-out modules. The connector authored the branch; local full execution is not claimed.

The reusable exchange(left, right, scope) function accepts two independently valid IRP bundles in the same scope, subject to transport caps and combined validation. This is a research API, not a deployed resident transport or live model integration. Next gate: standalone authorized resident adapters with actual model-generated packets, repeated held-out exchange tests, and independent timing/physical-channel calibration. Preserve disagreement as successful communication; do not infer consciousness or metaphysical identity from transport success.
