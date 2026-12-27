"""Bounded, opt-in IRP exchange over synthetic PCM between spawned processes."""
from array import array
from copy import deepcopy
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
import random
import secrets
import sys
import time
import zlib

from sea_trial import RATE, N, TONES, PROBE
from interresident_resonance_r1 import (
    canonical, digest, strict_json, validate_exchange, seal_packet, ResonanceError,
)
from interresident_resonance_demo_r1 import SCOPE, demo_packets
from psi42_irp_preservation_bridge_r1 import witness

PREAMBLE = (2, 0, 2, 1, 2, 1, 2, 0)
MAX_JSON = 65536
MAX_COMPRESSED = 8192
MAX_WIRE = 2 * N * (len(PREAMBLE) + 8 * (2 + MAX_COMPRESSED + 4) + 4)
TIMEOUT = 120


class TransportError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise TransportError(message)


def bits(data):
    return [(byte >> bit) & 1 for byte in data for bit in range(7, -1, -1)]


def encode(message, seed, flip=False):
    raw = canonical(message).encode('utf-8')
    require(len(raw) <= MAX_JSON, 'JSON limit')
    data = zlib.compress(raw)
    require(0 < len(data) <= MAX_COMPRESSED, 'compressed limit')
    body = len(data).to_bytes(2, 'big') + data
    checksum = zlib.crc32(body).to_bytes(4, 'big')
    symbols = list(PREAMBLE) + bits(body + checksum)
    if flip:
        symbols[len(PREAMBLE) + 16] ^= 1  # payload bit, unchanged checksum
    rng = random.Random(seed)
    offset = rng.randrange(N)
    samples = array('h', (round(32767*rng.uniform(-.04,.04)) for _ in range(offset)))
    for s in symbols:
        phase = rng.uniform(-math.pi, math.pi)
        samples.extend(round(32767*(.65*math.cos(2*math.pi*TONES[s]*t/RATE+phase)
                                     + rng.uniform(-.12,.12))) for t in range(N))
    samples.extend(round(32767*rng.uniform(-.04,.04)) for _ in range(N+rng.randrange(N)))
    if sys.byteorder != 'little':
        samples.byteswap()
    return samples.tobytes()


def symbol(samples, offset):
    require(0 <= offset and offset + N <= len(samples), 'truncated symbol')
    amp = [m['amplitude'] for m in PROBE.analyze(
        [v/32767 for v in samples[offset:offset+N]])['measurements']]
    ranked = sorted(range(3), key=lambda i: amp[i], reverse=True)
    top, second = ranked[:2]
    require(amp[top] >= .25 and amp[top] >= 2*amp[second], 'ambiguous symbol')
    return top, amp[top]-amp[second]


def synchronize(samples):
    # Search a bounded unknown onset (one symbol period); fixed sample clock.
    candidates = []
    for offset in range(N):
        try:
            observed = [symbol(samples, offset+i*N) for i in range(len(PREAMBLE))]
            if tuple(s for s,_ in observed) == PREAMBLE:
                candidates.append((sum(score for _,score in observed), offset))
        except TransportError:
            continue
    require(bool(candidates), 'no preamble lock')
    return max(candidates)[1] + len(PREAMBLE)*N


def read_bytes(samples, cursor, count):
    out = bytearray()
    for _ in range(count):
        value = 0
        for _ in range(8):
            bit, _ = symbol(samples, cursor)
            require(bit in (0,1), 'unexpected marker in payload')
            value = (value << 1) | bit
            cursor += N
        out.append(value)
    return bytes(out), cursor


def decode(wire):
    require(0 < len(wire) <= MAX_WIRE and len(wire)%2 == 0, 'PCM size')
    samples = array('h')
    samples.frombytes(wire)
    if sys.byteorder != 'little':
        samples.byteswap()
    cursor = synchronize(samples)
    header, cursor = read_bytes(samples, cursor, 2)
    length = int.from_bytes(header, 'big')
    require(0 < length <= MAX_COMPRESSED, 'invalid frame length')
    require(cursor + 8*N*(length+4) <= len(samples), 'truncated frame')
    body, cursor = read_bytes(samples, cursor, length+4)
    require(0 <= len(samples)-cursor <= 3*N, 'unexpected trailing samples')
    data, crc = body[:-4], body[-4:]
    require(zlib.crc32(header+data) == int.from_bytes(crc,'big'), 'CRC mismatch')
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(data, MAX_JSON+1)
        require(len(raw) <= MAX_JSON and decoder.eof and not decoder.unused_data
                and not decoder.unconsumed_tail, 'compressed payload bounds')
        message = strict_json(raw)
        require(canonical(message).encode('utf-8') == raw, 'noncanonical payload')
        return message
    except (zlib.error, ResonanceError, UnicodeError) as exc:
        raise TransportError('invalid payload') from exc


def send(conn, message, seed):
    wire = encode(message, seed)
    conn.send_bytes(wire)
    return len(wire)


def receive(conn):
    require(conn.poll(TIMEOUT), 'peer timed out')
    return decode(conn.recv_bytes(MAX_WIRE))


def fields(message, expected, kind):
    require(type(message) is dict and set(message) == set(expected)
            and message.get('kind') == kind, 'unexpected message')
    for name in ('nonce_a','nonce_b'):
        if name in message:
            val = message[name]
            require(type(val) is str and len(val)==32 and all(c in '0123456789abcdef' for c in val),
                    'invalid nonce')


def endpoint(role, local, scope, conn, audit):
    """Only local packets are supplied to each spawned process."""
    try:
        validate_exchange(local, **scope)
        count = 0
        if role == 'A':
            nonce_a = secrets.token_hex(16)
            count += send(conn, dict(kind='offer', nonce_a=nonce_a, packets=local), 42031)
            reply = receive(conn)
            fields(reply, ('kind','nonce_a','nonce_b','offer_digest','packets'), 'reply')
            require(reply['nonce_a']==nonce_a and reply['offer_digest']==digest(local), 'offer not acknowledged')
            view = local + reply['packets']
            validate_exchange(view, **scope)
            count += send(conn, dict(kind='ack', nonce_a=nonce_a, nonce_b=reply['nonce_b'],
                                    exchange_digest=digest(view)), 42033)
        else:
            offer = receive(conn)
            fields(offer, ('kind','nonce_a','packets'), 'offer')
            validate_exchange(offer['packets'], **scope)
            view = offer['packets'] + local
            validate_exchange(view, **scope)
            nonce_b = secrets.token_hex(16)
            count += send(conn, dict(kind='reply', nonce_a=offer['nonce_a'], nonce_b=nonce_b,
                                    offer_digest=digest(offer['packets']), packets=local), 42032)
            ack = receive(conn)
            fields(ack, ('kind','nonce_a','nonce_b','exchange_digest'), 'ack')
            require(ack['nonce_a']==offer['nonce_a'] and ack['nonce_b']==nonce_b
                    and ack['exchange_digest']==digest(view), 'exchange not acknowledged')
        # Audit channel is separate and never feeds the peer's transport decisions.
        audit.send_bytes(canonical(dict(role=role, ok=True, packets=view,
                                        sent_pcm_bytes=count)).encode('utf-8'))
    except Exception as exc:
        audit.send_bytes(canonical(dict(role=role, ok=False, error=type(exc).__name__+': '+str(exc))).encode('utf-8'))
    finally:
        conn.close()
        audit.close()


def exchange(left, right, scope):
    require(bool(left) and bool(right), 'two nonempty local bundles required')
    validate_exchange(left, **scope)
    validate_exchange(right, **scope)
    original = left + right
    validate_exchange(original, **scope)
    ctx = mp.get_context('spawn')
    a, b = ctx.Pipe(duplex=True)
    read_a, write_a = ctx.Pipe(duplex=False)
    read_b, write_b = ctx.Pipe(duplex=False)
    processes = [ctx.Process(target=endpoint, args=('A',left,scope,a,write_a)),
                 ctx.Process(target=endpoint, args=('B',right,scope,b,write_b))]
    deadline = time.monotonic() + TIMEOUT
    results = []
    try:
        for process in processes:
            process.start()
        for handle in (a,b,write_a,write_b):
            handle.close()
        for reader in (read_a,read_b):
            require(reader.poll(max(0, deadline-time.monotonic())), 'audit timed out')
            results.append(strict_json(reader.recv_bytes(MAX_JSON*3)))
        for process in processes:
            process.join(max(0, deadline-time.monotonic()))
        require(all(p.exitcode==0 for p in processes), 'endpoint did not complete')
        require(all(r['ok'] for r in results), 'endpoint rejected: '+str([r.get('error') for r in results]))
        reports = [witness(original,r['packets'],**scope) for r in results]
        require(all(r['successful_transmission'] and r['complete_packets_preserved']
                    and r['disagreement']['disagreement_preserved'] for r in reports),
                'structural preservation failure')
        return dict(endpoint_count=2, process_start='spawn', wire='little-endian signed PCM16',
                    sent_pcm_bytes=[r['sent_pcm_bytes'] for r in results],
                    exchange_sha256=digest(original), witnesses=reports, authority_effect=False)
    finally:
        for process in processes:
            if process.pid is not None:
                if process.is_alive():
                    process.terminate()
                process.join(5)
                if process.is_alive():
                    process.kill()
                    process.join(5)
        for handle in (a,b,read_a,write_a,read_b,write_b):
            handle.close()


def run():
    roots = demo_packets()[:3]
    report = exchange(roots[:2], roots[2:], SCOPE)
    require(all(w['disagreement']['minority_applicable'] and w['disagreement']['minority_preserved']
                and w['uncertainty_preserved'] and w['distinct_authorship_preserved']
                for w in report['witnesses']), 'fixture minority/uncertainty lost')
    checks = {'reciprocal_fixture': True}
    for i in range(4):
        message = dict(kind='test', content='signal-'+str(i))
        raw = encode(message, 42040+i)
        require(decode(raw)==message, 'frame roundtrip failed')
        checks['unknown_onset_'+str(i)] = True
    for label, raw in [('crc',encode({'test':'payload'}, 42050, flip=True)),
                       ('truncated',encode({'test':'payload'}, 42051)[:-4*N]),
                       ('silence',bytes(16*N))]:
        try:
            decode(raw)
        except TransportError as exc:
            if label=='crc':
                require(str(exc)=='CRC mismatch','CRC control failed at wrong layer')
            checks[label+'_rejected'] = True
        else:
            raise TransportError(label+' was accepted')
    changed = deepcopy(roots)
    changed[2]['interpretations'][0]['value'] = 'thermal-drift'
    changed[2] = seal_packet(changed[2])
    negative = witness(roots,changed,**SCOPE)
    require(not negative['successful_transmission'] and not negative['disagreement']['minority_preserved'],
            'resealed minority rewrite not detected')
    checks['minority_rewrite_witness_rejected'] = True
    print(json.dumps(dict(schema='psi42-irp-exchange-r3', passed=True, checks=checks,
                          exchange=report, limits=['synthetic fixtures, no model called',
                          'fixed clock, bounded onset, no physical channel',
                          'CRC and nonces do not authenticate identities',
                          'audit compares declarations, not internal meaning or consciousness']), indent=2))


if __name__ == '__main__':
    run()
