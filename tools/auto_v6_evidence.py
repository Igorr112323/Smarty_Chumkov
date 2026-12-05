"""Bounded aggregate/ciphertext transport; NEVER public plaintext annotation packets.

RSA-OAEP-SHA256 wraps AES-256-GCM (fresh key+nonce per packet). The canonical
header is AEAD associated data. Private keys live only in ignored private storage
and, if separately provisioned, an Actions secret. GitHub source metadata and
bot author are checked separately; SHA/AEAD alone do NOT authenticate CI origin.
No model, corpus metric, or private packet is opened on import.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import zlib

MARKER = '<!--v6-auto-evidence-->'
KINDS = {'fixtures', 'qc', 'ai250-inputs-encrypted', 'ai-seal', 'disagreement', 'selection', 'confirmation', 'failure'}
REPO = 'Igorr112323/Smarty_Chumkov'
WORKFLOW = '.github/workflows/v6-auto-label-qc.yml'
ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 32 * 1024 * 1024
SCHEMA = 'v6-private-packet-RSA-OAEP-SHA256-AES256GCM-v1'
HEADER_FIELDS = {'schema', 'public_key_sha256', 'wrapped_key', 'nonce', 'plaintext_bytes',
                 'plaintext_sha256', 'compressed_bytes'}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def sha(raw): return hashlib.sha256(raw).hexdigest()
def b64(raw): return base64.b64encode(raw).decode('ascii')


def un64(value):
    if not isinstance(value, str): raise ValueError('base64 text required')
    return base64.b64decode(value, validate=True)


def valid_sha(value): return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def regular(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('linked transport file or parent forbidden')
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('regular unlinked transport file required')
    return path


def strict_json(raw):
    def unique(entries):
        result = {}
        for key, value in entries:
            if key in result: raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def invalid(_): raise ValueError('nonfinite JSON constant')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def unpack(compressed, length):
    if type(length) is not int or not 0 < length <= MAX_BYTES:
        raise ValueError('bounded explicit plaintext size required')
    dec = zlib.decompressobj()
    raw = dec.decompress(compressed, length + 1)
    if len(raw) != length or not dec.eof or dec.unused_data or dec.unconsumed_tail:
        raise ValueError('packet decompression size/trailing data differs')
    return raw


def _crypto():
    # Optional for ordinary clean-runtime tests. The dedicated workflow installs
    # and tests the pinned dependency; there is no home-grown cipher fallback.
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return hashes, serialization, padding, rsa, AESGCM


def encrypt(payload, public_key):
    hashes, serialization, padding, rsa, AESGCM = _crypto()
    pem = regular(public_key).read_bytes()
    pub = serialization.load_pem_public_key(pem)
    if not isinstance(pub, rsa.RSAPublicKey) or pub.key_size < 3072:
        raise ValueError('RSA3072 or stronger registered transport public key required')
    raw = canonical(payload)
    if not 0 < len(raw) <= MAX_BYTES: raise ValueError('bounded explicit JSON payload required')
    compressed = zlib.compress(raw, 9)
    if len(compressed) > MAX_BYTES: raise ValueError('compressed packet too large')
    key, nonce = AESGCM.generate_key(bit_length=256), os.urandom(12)
    wrapped = pub.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    header = {'schema': SCHEMA, 'public_key_sha256': sha(pem), 'wrapped_key': b64(wrapped), 'nonce': b64(nonce),
              'plaintext_bytes': len(raw), 'plaintext_sha256': sha(raw), 'compressed_bytes': len(compressed)}
    return {'header': header, 'ciphertext': b64(AESGCM(key).encrypt(nonce, compressed, canonical(header)))}


def decrypt(envelope, private_key, *, expected_public_key_sha256):
    hashes, serialization, padding, rsa, AESGCM = _crypto()
    if not isinstance(envelope, dict) or set(envelope) != {'header', 'ciphertext'}:
        raise ValueError('encrypted envelope fields differ')
    header = envelope['header']
    if (not isinstance(header, dict) or set(header) != HEADER_FIELDS or header['schema'] != SCHEMA
            or not valid_sha(expected_public_key_sha256) or header['public_key_sha256'] != expected_public_key_sha256
            or not valid_sha(header['plaintext_sha256'])
            or type(header['plaintext_bytes']) is not int or not 0 < header['plaintext_bytes'] <= MAX_BYTES
            or type(header['compressed_bytes']) is not int or not 0 < header['compressed_bytes'] <= MAX_BYTES):
        raise ValueError('bounded registered encrypted packet required')
    pem = regular(private_key).read_bytes()
    priv = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(priv, rsa.RSAPrivateKey) or priv.key_size < 3072:
        raise ValueError('RSA3072 or stronger private key required')
    own_pub = priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    if sha(own_pub) != expected_public_key_sha256: raise ValueError('private key does not match registered public key')
    wrapped, nonce, cipher = un64(header['wrapped_key']), un64(header['nonce']), un64(envelope['ciphertext'])
    if len(wrapped) != priv.key_size // 8 or len(nonce) != 12 or len(cipher) != header['compressed_bytes'] + 16:
        raise ValueError('encrypted packet dimensions differ')
    key = priv.decrypt(wrapped, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    if len(key) != 32: raise ValueError('invalid wrapped AES key size')
    raw = unpack(AESGCM(key).decrypt(nonce, cipher, canonical(header)), header['plaintext_bytes'])
    if sha(raw) != header['plaintext_sha256']: raise ValueError('decrypted packet SHA differs')
    return strict_json(raw)


def no_plaintext(value):
    """Defense in depth in addition to the callers' aggregate-only construction."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {'document_text', 'model_output', 'question_text', 'rationale', 'text', 'pair_id',
                       'annotation_id', 'source_pair_id', 'before_A', 'before_B', 'after_spans'}:
                raise ValueError('private texts/identities/annotations must not be published')
            if key in {'records', 'items', 'spans', 'predictions'} and isinstance(item, (list, dict)):
                raise ValueError('private row-level payload must not be published')
            no_plaintext(item)
    elif isinstance(value, list):
        for item in value: no_plaintext(item)


def publish(report, kind):
    if kind not in KINDS or os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('registered aggregate/ciphertext kinds in CI only')
    no_plaintext(report)
    raw = canonical(report)
    if not 0 < len(raw) <= MAX_BYTES: raise ValueError('bounded public evidence required')
    encoded = b64(zlib.compress(raw, 9)); size = 24000
    chunks = [encoded[i:i+size] for i in range(0, len(encoded), size)]
    if len(chunks) > 200: raise ValueError('too many evidence frames')
    for i, chunk in enumerate(chunks):
        frame = {'schema': 'v6-auto-public-frame-v1', 'run_id': os.environ['GITHUB_RUN_ID'],
                 'head_sha': os.environ['SPANVER_SOURCE_SHA'], 'kind': kind, 'part': i+1, 'parts': len(chunks),
                 'bytes': len(raw), 'sha256': sha(raw), 'encoding': 'zlib-base64', 'data': chunk}
        body = MARKER + '\n```json\n' + json.dumps(frame, separators=(',', ':')) + '\n```'
        subprocess.run(['gh', 'api', '--method', 'POST', f'repos/{REPO}/issues/28/comments', '--input', '-'],
                       input=json.dumps({'body': body}), text=True, stdout=subprocess.PIPE, check=True)
    print(f'Published {kind}: {len(chunks)} SHA-framed aggregate/ciphertext parts; no plaintext inputs.')


def gh(path): return strict_json(subprocess.check_output(['gh', 'api', f'repos/{REPO}/' + path]))


def fetch(run_id, out):
    run = gh(f'actions/runs/{run_id}')
    if (run.get('path') != WORKFLOW or run.get('run_attempt') != 1
            or run.get('event') not in {'push', 'workflow_dispatch'}):
        raise ValueError('registered first-attempt automatic campaign workflow required')
    collected, page = {}, 1
    while True:
        comments = gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            if c.get('user', {}).get('login') != 'github-actions[bot]': continue
            body = c.get('body', '')
            if not body.startswith(MARKER): continue
            try: frame = strict_json(body.split('```json\n', 1)[1].split('\n```', 1)[0])
            except (ValueError, IndexError): continue
            if str(frame.get('run_id')) != str(run_id): continue
            if (frame.get('schema') != 'v6-auto-public-frame-v1' or frame.get('head_sha') != run['head_sha']
                    or frame.get('kind') not in KINDS or frame.get('encoding') != 'zlib-base64'
                    or type(frame.get('bytes')) is not int or not 0 < frame['bytes'] <= MAX_BYTES
                    or type(frame.get('parts')) is not int or not 0 < frame['parts'] <= 200
                    or type(frame.get('part')) is not int or not 0 < frame['part'] <= frame['parts']
                    or not valid_sha(frame.get('sha256'))):
                raise ValueError('public frame source/scope invalid')
            key = (frame['kind'], frame['sha256'], frame['bytes'], frame['parts'])
            bucket = collected.setdefault(key, {})
            if frame['part'] in bucket and bucket[frame['part']] != frame['data']:
                raise ValueError('conflicting public evidence frame')
            bucket[frame['part']] = frame['data']
        if len(comments) < 100: break
        page += 1
    directory = Path(out) / str(run_id); directory.mkdir(parents=True, exist_ok=True)
    kinds = set()
    for (kind, digest, length, n), parts in collected.items():
        if kind in kinds: raise ValueError('multiple different public reports for one run/kind')
        kinds.add(kind)
        if set(parts) != set(range(1, n+1)): raise ValueError('incomplete public report frames')
        raw = unpack(un64(''.join(parts[i] for i in range(1, n+1))), length)
        if sha(raw) != digest: raise ValueError('public report SHA differs')
        report = strict_json(raw); no_plaintext(report)
        path = directory / (kind + '.json')
        if path.exists() and regular(path).read_bytes() != raw: raise ValueError('refuse conflicting evidence overwrite')
        path.write_bytes(raw)
    (directory / 'run-metadata.json').write_text(json.dumps({k: run[k] for k in
        ('id', 'head_sha', 'run_attempt', 'event', 'status', 'conclusion', 'html_url')}, indent=2) + '\n')
    print(f'Read {len(collected)} aggregate/encrypted reports for run {run_id}; no private artifact ZIP downloaded.')


def blind_payload(payload, *, cohort_sha256, guide_sha256):
    """No source lineage, old labels, proposed stratum or model predictions."""
    from tools.new_human_v6 import ITEM_FIELDS, input_sha
    from tools.review_gold_v6 import digest
    if (not isinstance(payload, dict) or set(payload) != {'schema', 'cohort_sha256', 'guide_sha256', 'items'}
            or payload['schema'] != 'v6-ai250-blind-inputs-v1' or payload['cohort_sha256'] != cohort_sha256
            or payload['guide_sha256'] != guide_sha256 or not isinstance(payload['items'], list)
            or len(payload['items']) != 250):
        raise ValueError('exact registered prediction-free250 annotation payload required')
    items = payload['items']
    if any(not isinstance(r, dict) or set(r) != ITEM_FIELDS or not all(isinstance(v, str) for v in r.values())
           or not r['annotation_id'] or not r['document_text'] or not r['model_output'] or r['input_sha256'] != input_sha(r) for r in items):
        raise ValueError('blind input fields or identity changed')
    records = sorted([{'annotation_id': r['annotation_id'], 'input_sha256': r['input_sha256']} for r in items], key=lambda r: r['annotation_id'])
    if len({r['annotation_id'] for r in items}) != 250 or digest(records) != cohort_sha256:
        raise ValueError('blind cohort identity differs')
    return payload


def private_output(path):
    path = Path(path).absolute()
    if ('..' in path.parts or not path.is_relative_to(ROOT / '.private/v6-auto')
            or any(p.is_symlink() for p in (path, *path.parents))):
        raise ValueError('annotation plaintext must stay in the ignored private campaign directory')
    if path.exists(): raise ValueError('refuse overwrite of private annotation packet')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fetch', type=int); p.add_argument('--out', default='out/v6-auto-evidence')
    p.add_argument('--decrypt'); p.add_argument('--private-key'); p.add_argument('--public-key')
    args = p.parse_args(argv)
    if args.fetch is not None: fetch(args.fetch, args.out)
    elif args.decrypt and args.private_key and args.public_key:
        report = strict_json(regular(args.decrypt).read_bytes())
        payload = decrypt(report['encrypted_packet'], args.private_key,
                          expected_public_key_sha256=sha(regular(args.public_key).read_bytes()))
        approval = strict_json((ROOT / 'data/v6_next_preparation_approval.json').read_bytes())
        blind_payload(payload, cohort_sha256=approval['cohort_sha256'], guide_sha256=approval['guide_sha256'])
        target = private_output(args.out)
        with target.open('xb') as f:
            os.chmod(target, 0o600); f.write(canonical(payload) + b'\n')
        print('Opened exactly250 prediction-free inputs in the private workspace; no model evaluation.')
    else: p.error('explicit --fetch or scoped blind-packet --decrypt required')


if __name__ == '__main__': main()
