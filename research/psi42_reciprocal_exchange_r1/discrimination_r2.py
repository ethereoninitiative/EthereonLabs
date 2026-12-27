"""Held-out synthetic frame discrimination; not a runtime or cognitive experiment."""
import binascii
import json
import math
import random
from sea_trial import RATE, N, TONES, FrequencyDomainProbeR1, FrequencyProbeConfig

SETS = {'psi42': TONES, 'shift_minus_128': tuple(f-128 for f in TONES),
        'shift_plus_256': tuple(f+256 for f in TONES)}
PROFILES = {'reference': (.65, .12, 0), 'fading': (.30, .12, 0),
            'noise': (.65, .60, 0), 'competing_tone': (.65, .12, .45),
            'deep_fade': (.15, .12, 0)}


def packet(challenge, response):
    payload = bytes([2]) + challenge.to_bytes(2, 'big') + response.to_bytes(2, 'big')
    return payload + binascii.crc_hqx(payload, 0xffff).to_bytes(2, 'big')


def waveform(data, tones, seed, profile, flip=None):
    gain, noise, interference = profile
    rng = random.Random(seed)
    symbols = [2] + [(v >> i) & 1 for v in data for i in range(7, -1, -1)]
    if flip is not None:
        symbols[flip] ^= 1
    out = []
    for s in symbols:
        phase, other_phase = (rng.uniform(-math.pi, math.pi) for _ in range(2))
        other = (s+1) % 3
        out.extend(gain*math.cos(2*math.pi*tones[s]*t/RATE+phase)
                   + interference*math.cos(2*math.pi*tones[other]*t/RATE+other_phase)
                   + rng.uniform(-noise, noise) for t in range(N))
    return out


def receive(samples, tones, expected, check_crc=True):
    if len(samples) != 57*N or not all(math.isfinite(x) for x in samples):
        return 'framing', None
    probe = FrequencyDomainProbeR1(FrequencyProbeConfig(sample_rate_hz=RATE, harmonic_frequencies_hz=tones))
    symbols = []
    for start in range(0, len(samples), N):
        amplitudes = [m['amplitude'] for m in probe.analyze(samples[start:start+N])['measurements']]
        order = sorted(range(3), key=lambda i: amplitudes[i], reverse=True)
        if amplitudes[order[0]] < .25 or amplitudes[order[0]] < 2*amplitudes[order[1]]:
            return 'ambiguous', None
        symbols.append(order[0])
    if symbols[0] != 2 or 2 in symbols[1:]:
        return 'framing', None
    v = 0
    for bit in symbols[1:]:
        v = (v << 1) | bit
    data = v.to_bytes(7, 'big')
    if check_crc and binascii.crc_hqx(data[:5], 0xffff) != int.from_bytes(data[5:], 'big'):
        return 'crc', None
    if data[0] != 2 or int.from_bytes(data[1:3], 'big') != expected:
        return 'challenge', None
    return 'accepted', int.from_bytes(data[3:5], 'big')


def run():
    rng = random.Random(52642)
    rows = []
    for i in range(8):
        a, b = rng.randrange(65536), rng.randrange(65536)
        for name, tones in SETS.items():
            for label, profile in PROFILES.items():
                samples = waveform(packet(a,b), tones, 8400+i, profile)
                result, value = receive(samples, tones, a)
                rows.append(dict(trial=i, tones=name, condition=label, result=result,
                                 correct=result=='accepted' and value==b,
                                 incorrect=result=='accepted' and value!=b))
            original = waveform(packet(a,b), tones, 8400+i, PROFILES['reference'])
            corrupted = waveform(packet(a,b), tones, 8400+i, PROFILES['reference'], flip=25)
            for label, samples, expected, crc in (
                ('recorded_replay', original, a^1, True),
                ('bit_flip_crc', corrupted, a, True),
                ('bit_flip_no_crc', corrupted, a, False),
                ('one_sample_truncated', original[:-1], a, True)):
                result, value = receive(samples, tones, expected, crc)
                rows.append(dict(trial=i, tones=name, condition=label, result=result,
                                 correct=result=='accepted' and value==b,
                                 incorrect=result=='accepted' and value!=b))
    expectations = {'reference':'accepted', 'recorded_replay':'challenge',
                    'bit_flip_crc':'crc', 'bit_flip_no_crc':'accepted',
                    'one_sample_truncated':'framing'}
    passed = all(r['result']==expectations[r['condition']] for r in rows if r['condition'] in expectations)
    passed &= all(r['correct'] for r in rows if r['condition']=='reference')
    passed &= all(r['incorrect'] for r in rows if r['condition']=='bit_flip_no_crc')
    passed &= not any(r['incorrect'] for r in rows if r['condition']!='bit_flip_no_crc')
    print(json.dumps(dict(schema='psi42-discrimination-r2', passed=passed, rows=rows,
                          profiles=PROFILES, tones=SETS, authority_effect=False), indent=2))
    return passed


if __name__ == '__main__':
    raise SystemExit(0 if run() else 1)
