"""Synthetic reciprocal exchange sea trial; no runtime integration or cognitive claim."""
import json
import math
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'LuminaOS/bootstrap/Ship_of_Ethereon_V2/runtime'))
from psi42_frequency_probe_r1 import FrequencyDomainProbeR1, FrequencyProbeConfig

RATE, N = 4096, 128
TONES = (432.0, 528.0, 963.0)
PROBE = FrequencyDomainProbeR1(FrequencyProbeConfig(sample_rate_hz=RATE, harmonic_frequencies_hz=TONES))


def encode(frame, rng, gain=.65, noise=.12):
    tag, a, b = frame
    payload = bytes([tag]) + a.to_bytes(2, 'big') + b.to_bytes(2, 'big')
    symbols = [2] + [(byte >> bit) & 1 for byte in payload for bit in range(7, -1, -1)]
    out = []
    for symbol in symbols:
        phase = rng.uniform(-math.pi, math.pi)
        out.extend(gain * math.cos(2 * math.pi * TONES[symbol] * t / RATE + phase)
                   + rng.uniform(-noise, noise) for t in range(N))
    return out


def decode(samples):
    if len(samples) != 41 * N or not all(math.isfinite(x) for x in samples):
        return None
    symbols = []
    for start in range(0, len(samples), N):
        measurements = PROBE.analyze(samples[start:start+N])['measurements']
        amplitudes = [m['amplitude'] for m in measurements]
        order = sorted(range(3), key=lambda i: amplitudes[i], reverse=True)
        if amplitudes[order[0]] < .25 or amplitudes[order[0]] < 2 * amplitudes[order[1]]:
            return None
        symbols.append(order[0])
    if symbols[0] != 2 or 2 in symbols[1:]:
        return None
    value = 0
    for bit in symbols[1:]:
        value = (value << 1) | bit
    return (value >> 32, (value >> 16) & 65535, value & 65535)


def trial(a, b, seed, fault='none'):
    channel = random.Random(seed)
    def send(frame):
        return encode(frame, channel)
    first = send((1, a, 0))
    at_b = decode(first)
    if at_b is None or at_b[0] != 1 or at_b[2] != 0:
        return False
    received_a = at_b[1]
    reply = send((2, received_a, b))
    if fault == 'echo':
        reply = first
    elif fault == 'stale':
        reply = send((2, a ^ 1, b))
    elif fault == 'silence':
        reply = [0.0] * len(reply)
    elif fault == 'truncated':
        reply = reply[:-N]
    at_a = decode(reply)
    if at_a is None or at_a[:2] != (2, a):
        return False
    received_b = at_a[2]
    ack = send((3, received_b, a))
    if fault == 'one_way':
        ack = []
    elif fault == 'wrong_ack':
        ack = send((3, received_b ^ 1, a))
    return decode(ack) == (3, b, received_a)


def run():
    # Deterministic separate streams for reproducibility, not cryptographic secrets.
    rng_a, rng_b = random.Random(4201), random.Random(4202)
    faults = ('none', 'echo', 'stale', 'silence', 'truncated', 'one_way', 'wrong_ack')
    rows = []
    for i in range(8):
        a, b = rng_a.randrange(65536), rng_b.randrange(65536)
        for fault in faults:
            observed = trial(a, b, 4300+i, fault)
            rows.append({'trial': i, 'condition': fault, 'completed': observed,
                         'expected_completed': fault == 'none'})
    passed = all(r['completed'] == r['expected_completed'] for r in rows)
    receipt = {'schema': 'psi42-reciprocal-exchange-r1', 'passed': passed,
               'measurement_class': 'synthetic waveform transport', 'sample_rate_hz': RATE,
               'samples_per_symbol': N, 'tones_hz': TONES,
               'gain': .65, 'uniform_noise_peak': .12,
               'amplitude_floor': .25, 'winner_ratio': 2, 'rows': rows,
               'limits': ['Known symbol boundaries; no physical hardware or clock recovery',
                          'Tags and echoed challenges reject specified faults, not active forgery',
                          'No frequency advantage, semantic transfer, identity or cognition established'],
               'authority_effect': False}
    print(json.dumps(receipt, indent=2, allow_nan=False))
    return passed


if __name__ == '__main__':
    raise SystemExit(0 if run() else 1)
