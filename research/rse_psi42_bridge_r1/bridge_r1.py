"""Standalone RSE / Psi-42 signed-frequency calibration; no runtime authority."""
import cmath
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / 'LuminaOS/bootstrap/Ship_of_Ethereon_V2/runtime'
sys.path.insert(0, str(RUNTIME))
from psi42_frequency_probe_r1 import FrequencyDomainProbeR1, FrequencyProbeConfig

PHI = (1 + math.sqrt(5)) / 2
L, T, TAIL, G = 256, 2048, 1024, 0.65
TOL = 0.0003
ROTATIONS = [('phi', PHI-1), ('sqrt2', math.sqrt(2)-1), ('one_seventh', 1/7), ('near_zero', .01)]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def signed_components(samples, alpha):
    """Recover two signed components using actual real probe on I and Q."""
    f = (alpha + .5) % 1 - .5
    if not math.isfinite(f) or not 0 < abs(f) < .5:
        raise ValueError('DC and Nyquist cannot distinguish mirror tones')
    if len(samples) < 4 or not all(math.isfinite(z.real) and math.isfinite(z.imag) for z in samples):
        raise ValueError('finite complex samples required')
    # Unit sample interval: the frequency parameter numerically equals cycles/sample.
    probe = FrequencyDomainProbeR1(FrequencyProbeConfig(sample_rate_hz=1.0, harmonic_frequencies_hz=(abs(f),)))
    i_receipt = probe.analyze([z.real for z in samples])
    q_receipt = probe.analyze([z.imag for z in samples])
    def phasor(receipt):
        m = receipt['measurements'][0]
        return cmath.rect(m['amplitude'], m['phase_radians'])
    i, q = phasor(i_receipt), phasor(q_receipt)
    pos = (i + 1j*q)/2
    neg = (i.conjugate() + 1j*q.conjugate())/2
    primary, mirror = (pos, neg) if f > 0 else (neg, pos)
    return {'signed_alpha': f, 'primary': abs(primary), 'mirror': abs(mirror),
            'i_probe': i_receipt, 'q_probe': q_receipt}


def trajectory(alpha, eta):
    require(G*(1+eta) < 1, 'noncontractive parameters')
    theta = 2*math.pi*alpha
    w = [n**(-PHI) for n in range(1,L+1)]
    norm = sum(w)
    k = [v/norm * cmath.exp(1j*theta*n) for n,v in enumerate(w,1)]
    z = []
    for t in range(T):
        m = sum(k[n-1]*z[t-n] for n in range(1,min(t,L)+1))
        z.append(cmath.exp(1j*theta*t) + G*(m + eta*m.conjugate()))
    return z[-TAIL:]


def run():
    # Same real trace, opposite complex directions: the I channel alone is ambiguous.
    tone = [cmath.exp(2j*math.pi*.125*t) for t in range(TAIL)]
    forward = signed_components(tone, .125)
    reverse = signed_components([z.conjugate() for z in tone], .125)
    require(forward['i_probe'] == reverse['i_probe'], 'real-channel control differs')
    require(abs(forward['primary']-1)<TOL and forward['mirror']<TOL, 'forward control')
    require(abs(reverse['mirror']-1)<TOL and reverse['primary']<TOL, 'reverse control')
    expected = json.loads((ROOT/'research/rse_observer_feedback_r1/receipt.json').read_text())
    rows = []
    for label, alpha in ROTATIONS:
        for eta in (0,.3):
            ref = next(r for r in expected['rows'] if r['rotation']==label and r['eta']==eta)
            m = signed_components(trajectory(alpha,eta), alpha)
            error = max(abs(m[k]-ref[k]) for k in ('primary','mirror'))
            require(error<TOL, f'{label} eta={eta}: amplitude error {error}')
            require(m['mirror']<TOL if eta==0 else m['mirror']>.1, 'mirror control')
            rows.append({'rotation':label, 'eta':eta, 'expected_primary':ref['primary'],
                         'expected_mirror':ref['mirror'], 'max_amplitude_error':error, **m})
    return {'suite':'RSE / Psi-42 signed-frequency calibration R1', 'passed':True,
            'measurement_class':'synthetic complex recurrence; two real frequency probe observations',
            'frequency_units':'cycles/sample; unit sample interval convention, not physical Hz',
            'tolerance':TOL, 'L':L,'T':T,'tail':TAIL,'p':PHI,'g':G,
            'direction_controls':{'forward':forward,'reverse':reverse}, 'rows':rows,
            'authority_effect':False, 'identity_claimed':False,
            'limits':'Instrument calibration only; no cognitive, physical, predictive or governance claim.'}


if __name__=='__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
