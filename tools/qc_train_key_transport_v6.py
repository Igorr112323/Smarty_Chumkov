"""Run-bound forwarding of ONLY four sealed QC TRAIN AES keys, not source labels.

The workspace unwraps RSA-wrapped random keys, NEVER the datasets or its own
private RSA key. It immediately encrypts those keys for a verified ephemeral CI
recipient. CI alone opens the approved TRAIN packets. VAL/ledger/AI inputs are
not in this allowlist. No corpus, key, network or crypto work on import.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as t
from tools.protocol_common import provenance, sha256, write_json

MARKER = '<!--v6-QC-TRAIN-key-forward-v1-->'
WORKFLOW = '.github/workflows/v6-qc-ablation.yml'
BRANCH = 'arena/a09b0669-smarty-chumkov'
PLAN = 'data/v6_qc_ablation_plan.json'
QC = 'data/v6_auto_label_qc_receipt.json'
NAMES = ('train-qc', 'gold-qc', 'authored6000-qc', 'filtered800-qc')


def api(path):
    return t.gh(path)


def post(value):
    body = MARKER + '\n```json\n' + json.dumps(value, separators=(',', ':')) + '\n```'
    raw = subprocess.check_output(['gh', 'api', '--method', 'POST',
        'repos/' + t.REPO + '/issues/28/comments', '--input', '-'],
        input=json.dumps({'body': body}).encode())
    return t.strict_json(raw)['id']


def frame(comment):
    body = comment.get('body', '')
    if not body.startswith(MARKER) or len(body) > 60000:
        return None
    try:
        value = t.strict_json(body.split('```json\n', 1)[1].split('\n```', 1)[0])
        return value if isinstance(value, dict) else None
    except (ValueError, IndexError):
        return None


def binding(run, stage, nonce, plan_sha, expires):
    if (stage not in {'preflight', 'select'} or not t.valid_sha(plan_sha)
            or not t.valid_sha(nonce) or type(expires) is not int):
        raise ValueError('exact bounded TRAIN transport binding required')
    return {'run_id': run['id'], 'head_sha': run['head_sha'], 'run_attempt': 1,
            'stage': stage, 'plan_sha256': plan_sha, 'nonce': nonce,
            'expires_unix': expires, 'workflow': WORKFLOW}


def check_run(run, stage):
    if (run.get('path') != WORKFLOW or run.get('event') != 'workflow_dispatch'
            or run.get('run_attempt') != 1 or run.get('status') != 'in_progress'
            or run.get('head_branch') != BRANCH
            or run.get('display_title') != 'V6 QC OOF ablation / ' + stage):
        raise ValueError('first-attempt registered live QC TRAIN-only recipient required')


def checked_headers(directory, qc_receipt):
    result = {}
    for name in NAMES:
        entry = qc_receipt['registry_outputs'][name]
        rel = Path(entry['file'])
        if rel.as_posix() != 'registry/' + name + '.encrypted.json':
            raise ValueError('TRAIN-only source packet allowlist required')
        path = t.regular(Path(directory) / rel)
        if sha256(path) != entry['encrypted_file_sha256'] or path.stat().st_size != entry['bytes']:
            raise ValueError('sealed QC TRAIN ciphertext identity differs')
        envelope = t.strict_json(path.read_bytes())
        h = envelope['header']
        if (set(envelope) != {'header', 'ciphertext'} or set(h) != t.HEADER_FIELDS
                or h['schema'] != t.SCHEMA or h['plaintext_sha256'] != entry['payload_sha256']
                or h['public_key_sha256'] != sha256(ROOT / 'data/v6_auto_transport.pub.pem')
                or type(h['plaintext_bytes']) is not int or not 0 < h['plaintext_bytes'] <= t.MAX_BYTES
                or type(h['compressed_bytes']) is not int or not 0 < h['compressed_bytes'] <= t.MAX_BYTES):
            raise ValueError('sealed bounded QC TRAIN envelope identity differs')
        result[name] = {'header': h, 'encrypted_file_sha256': entry['encrypted_file_sha256']}
    return result


def validate_challenge(challenge, run, stage, qc_receipt, plan_sha, *, now=None):
    now = int(time.time()) if now is None else now
    if (set(challenge) != {'schema', 'kind', 'binding', 'QC_source_run', 'recipient_public_key_pem', 'TRAIN_headers'}
            or challenge['schema'] != 'v6-QC-TRAIN-forward-v1' or challenge['kind'] != 'challenge'
            or challenge['QC_source_run'] != qc_receipt['run_id'] or set(challenge['TRAIN_headers']) != set(NAMES)):
        raise ValueError('exact four TRAIN packets only; no VAL, ledger or AI payload keys')
    b = challenge['binding']
    if (b != binding(run, stage, b.get('nonce'), plan_sha, b.get('expires_unix'))
            or not now < b['expires_unix'] <= now + 1250):
        raise ValueError('fresh exact run/head/stage/plan/nonce binding required')
    for name in NAMES:
        actual, expected = challenge['TRAIN_headers'][name], qc_receipt['registry_outputs'][name]
        h = actual['header']
        if (set(actual) != {'header', 'encrypted_file_sha256'} or set(h) != t.HEADER_FIELDS
                or h['schema'] != t.SCHEMA or h['plaintext_sha256'] != expected['payload_sha256']
                or actual['encrypted_file_sha256'] != expected['encrypted_file_sha256']
                or h['public_key_sha256'] != sha256(ROOT / 'data/v6_auto_transport.pub.pem')
                or type(h['plaintext_bytes']) is not int or not 0 < h['plaintext_bytes'] <= t.MAX_BYTES
                or type(h['compressed_bytes']) is not int or not 0 < h['compressed_bytes'] <= t.MAX_BYTES):
            raise ValueError('registered QC TRAIN header differs')
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    pub = serialization.load_pem_public_key(challenge['recipient_public_key_pem'].encode())
    if not isinstance(pub, rsa.RSAPublicKey) or pub.key_size != 3072:
        raise ValueError('ephemeral RSA3072 public recipient required')
    return b


def forward_payload(challenge, private_key, *, qc_receipt):
    """Only unwrap random AES keys; never AES-decrypt source rows locally."""
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    key_path = t.regular(private_key)
    if key_path.stat().st_mode & 0o077:
        raise ValueError('private source transport key must be mode0600')
    priv = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(priv, rsa.RSAPrivateKey) or priv.key_size != 3072:
        raise ValueError('registered source RSA3072 key required')
    pub = priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    if t.sha(pub) != sha256(ROOT / 'data/v6_auto_transport.pub.pem'):
        raise ValueError('source private/public transport identity differs')
    if set(challenge['TRAIN_headers']) != set(NAMES):
        raise ValueError('cannot forward VAL/ledger/AI keys')
    keys = {}
    for name in NAMES:
        wrapped = t.un64(challenge['TRAIN_headers'][name]['header']['wrapped_key'])
        if len(wrapped) != 384:
            raise ValueError('source wrapped AES key dimensions differ')
        raw = priv.decrypt(wrapped, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        if len(raw) != 32:
            raise ValueError('random AES256 source key required')
        keys[name] = t.b64(raw)
    return {'schema': 'v6-QC-TRAIN-forward-private-v1', 'binding': challenge['binding'],
            'QC_source_run': qc_receipt['run_id'], 'headers_sha256': t.sha(t.canonical(challenge['TRAIN_headers'])),
            'TRAIN_AES256_keys': keys}


def opened_packets(directory, challenge, payload, qc_receipt):
    """CI-only caller. Four exact encrypted TRAIN datasets; no key persistence."""
    if (set(payload) != {'schema', 'binding', 'QC_source_run', 'headers_sha256', 'TRAIN_AES256_keys'}
            or payload['schema'] != 'v6-QC-TRAIN-forward-private-v1' or payload['binding'] != challenge['binding']
            or payload['QC_source_run'] != qc_receipt['run_id']
            or payload['headers_sha256'] != t.sha(t.canonical(challenge['TRAIN_headers']))
            or set(payload['TRAIN_AES256_keys']) != set(NAMES)):
        raise ValueError('forwarded TRAIN keys are not bound to this one run/source')
    if checked_headers(directory, qc_receipt) != challenge['TRAIN_headers']:
        raise ValueError('QC ciphertext changed after recipient challenge')
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    result = {}
    for name in NAMES:
        e = t.strict_json(t.regular(Path(directory) / qc_receipt['registry_outputs'][name]['file']).read_bytes())
        h = e['header']; key = t.un64(payload['TRAIN_AES256_keys'][name])
        if len(key) != 32:
            raise ValueError('forwarded AES256 key length differs')
        nonce, cipher = t.un64(h['nonce']), t.un64(e['ciphertext'])
        if len(nonce) != 12 or len(cipher) != h['compressed_bytes'] + 16:
            raise ValueError('source TRAIN ciphertext dimensions differ')
        raw = t.unpack(AESGCM(key).decrypt(nonce, cipher, t.canonical(h)), h['plaintext_bytes'])
        if t.sha(raw) != h['plaintext_sha256']:
            raise ValueError('source TRAIN plaintext SHA differs')
        d = t.strict_json(raw)
        if (set(d) != {'schema', 'dataset_name', 'items'} or d['schema'] != 'v6-auto-QC-candidate-dataset-v1'
                or d['dataset_name'] != name or not isinstance(d['items'], list)
                or len(d['items']) != qc_receipt['registry_outputs'][name]['pairs']
                or any(p.get('split') != 'train' for p in d['items'])):
            raise ValueError('only exact registered TRAIN rows may be opened')
        result[name] = d['items']
    return result


def serve(directory, stage, *, scratch):
    """Ephemeral CI recipient. Publish only routing headers; never private key."""
    run = api('actions/runs/' + os.environ['GITHUB_RUN_ID']); check_run(run, stage)
    qc = t.strict_json((ROOT / QC).read_bytes())
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    scratch = Path(scratch); scratch.mkdir(parents=True, exist_ok=False)
    priv = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    private_path = scratch / 'ephemeral-recipient.pem'
    with private_path.open('xb') as f:
        os.chmod(private_path, 0o600)
        f.write(priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    public = priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    challenge = {'schema': 'v6-QC-TRAIN-forward-v1', 'kind': 'challenge',
        'binding': binding(run, stage, secrets.token_hex(32), sha256(ROOT / PLAN), int(time.time()) + 1200),
        'QC_source_run': qc['run_id'], 'recipient_public_key_pem': public.decode(),
        'TRAIN_headers': checked_headers(directory, qc)}
    validate_challenge(challenge, run, stage, qc, sha256(ROOT / PLAN))
    comment_id = post(challenge)
    print('QC TRAIN-only recipient challenge comment', comment_id, 'for run', run['id'], flush=True)
    try:
        while time.time() < challenge['binding']['expires_unix']:
            page = 1
            while True:
                comments = api(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
                for comment in comments:
                    if comment['id'] <= comment_id or comment['user']['login'] != run['actor']['login']:
                        continue
                    value = frame(comment)
                    if not value or value.get('kind') != 'response' or value.get('binding') != challenge['binding']:
                        continue
                    if set(value) != {'schema', 'kind', 'binding', 'encrypted_keys'} or value['schema'] != challenge['schema']:
                        raise ValueError('response schema differs')
                    payload = t.decrypt(value['encrypted_keys'], private_path, expected_public_key_sha256=t.sha(public))
                    opened = opened_packets(directory, challenge, payload, qc)
                    return opened, {'challenge_comment_id': comment_id, 'response_comment_id': comment['id'],
                        'run_bound_four_TRAIN_keys_only': True, 'source_private_key_transferred': False,
                        'workspace_source_plaintext_decrypted': False, 'VAL_packet_opened': False}
                if len(comments) < 100:
                    break
                page += 1
            time.sleep(10)
        raise ValueError('one-use TRAIN-key forwarding expired; no implicit retry')
    finally:
        private_path.unlink(missing_ok=True)


def forward(run_id, comment_id, stage, *, private_key, scratch):
    run = api('actions/runs/' + str(run_id)); check_run(run, stage)
    comment = api('issues/comments/' + str(comment_id))
    challenge = frame(comment)
    if comment['user']['login'] != 'github-actions[bot]' or not isinstance(challenge, dict):
        raise ValueError('authenticated CI-bot challenge required')
    qc = t.strict_json((ROOT / QC).read_bytes())
    validate_challenge(challenge, run, stage, qc, sha256(ROOT / PLAN))
    actor = api('user')['login']
    if actor != run['actor']['login']:
        raise ValueError('only the authenticated dispatch actor may forward TRAIN keys')
    scratch = Path(scratch); scratch.mkdir(parents=True, exist_ok=False)
    public_path = scratch / 'ephemeral-recipient.pub.pem'
    with public_path.open('xb') as f:
        f.write(challenge['recipient_public_key_pem'].encode())
    payload = forward_payload(challenge, private_key, qc_receipt=qc)
    response = {'schema': challenge['schema'], 'kind': 'response', 'binding': challenge['binding'],
                'encrypted_keys': t.encrypt(payload, public_path)}
    result = post(response)
    print('Forwarded ONLY four random TRAIN AES keys as run-bound ciphertext; response comment', result)
    return result



def publish_aggregates(directory):
    """Public aggregates only, framed via api.github.com, never source packets."""
    import zlib
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('publish QC aggregates only from CI')
    for path in sorted(Path(directory).glob('v6-qc-*.json')):
        if path.name not in {'v6-qc-fixtures.json', 'v6-qc-preflight.json', 'v6-qc-select.json', 'v6-qc-failure.json'}:
            raise ValueError('allowlisted QC aggregate filename required')
        raw = path.read_bytes(); value = t.strict_json(raw); t.no_plaintext(value)
        if len(raw) > t.MAX_BYTES: raise ValueError('bounded QC aggregate required')
        encoded = t.b64(zlib.compress(raw, 9)); parts = [encoded[i:i+24000] for i in range(0, len(encoded), 24000)]
        if not parts or len(parts) > 200: raise ValueError('bounded QC frame count required')
        for i, data in enumerate(parts):
            post({'schema': 'v6-QC-public-aggregate-frame-v1', 'kind': 'aggregate', 'name': path.name,
                  'run_id': os.environ['GITHUB_RUN_ID'], 'head_sha': os.environ['SPANVER_SOURCE_SHA'],
                  'part': i+1, 'parts': len(parts), 'bytes': len(raw), 'sha256': t.sha(raw), 'data': data})
        print('Published source-bound public QC aggregate', path.name, len(parts), 'parts; no plaintext corpus.')


def fetch_aggregates(run_id, directory):
    run = api('actions/runs/' + str(run_id))
    if run.get('path') != WORKFLOW or run.get('run_attempt') != 1:
        raise ValueError('registered first-attempt QC run required')
    found = {}; page = 1
    while True:
        comments = api(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            if c['user']['login'] != 'github-actions[bot]': continue
            d = frame(c)
            if not d or d.get('kind') != 'aggregate' or str(d.get('run_id')) != str(run_id): continue
            if (d.get('schema') != 'v6-QC-public-aggregate-frame-v1' or d.get('head_sha') != run['head_sha']
                    or d.get('name') not in {'v6-qc-fixtures.json', 'v6-qc-preflight.json', 'v6-qc-select.json', 'v6-qc-failure.json'}
                    or type(d.get('bytes')) is not int or not 0 < d['bytes'] <= t.MAX_BYTES
                    or type(d.get('parts')) is not int or not 0 < d['parts'] <= 200
                    or type(d.get('part')) is not int or not 0 < d['part'] <= d['parts']
                    or not t.valid_sha(d.get('sha256'))):
                raise ValueError('aggregate source/frame identity differs')
            key = (d['name'], d['sha256'], d['bytes'], d['parts']); bucket = found.setdefault(key, {})
            if d['part'] in bucket and bucket[d['part']] != d['data']:
                raise ValueError('conflicting aggregate frames')
            bucket[d['part']] = d['data']
        if len(comments) < 100: break
        page += 1
    out = Path(directory) / str(run_id); out.mkdir(parents=True, exist_ok=True); names = set()
    for (name, digest, length, parts), chunks in found.items():
        if name in names or set(chunks) != set(range(1, parts+1)):
            raise ValueError('ambiguous/incomplete public QC report')
        names.add(name)
        raw = t.unpack(t.un64(''.join(chunks[i] for i in range(1, parts+1))), length)
        if t.sha(raw) != digest: raise ValueError('aggregate SHA differs')
        d = t.strict_json(raw); t.no_plaintext(d)
        if d.get('provenance', {}).get('sha') != run['head_sha'] or str(d['provenance']['run_id']) != str(run_id):
            raise ValueError('aggregate body provenance differs')
        path = out / name
        if path.exists() and t.regular(path).read_bytes() != raw: raise ValueError('refuse evidence overwrite')
        path.write_bytes(raw)
    jobs = api('actions/runs/' + str(run_id) + '/jobs?per_page=100')
    artifacts = api('actions/runs/' + str(run_id) + '/artifacts')
    write_json(out / '_verified-run.json', {'run': run, 'jobs': jobs, 'artifacts': artifacts})
    print('Fetched', len(names), 'source-verified public QC aggregates only; no private artifact ZIP.')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=int); p.add_argument('--challenge-comment', type=int)
    p.add_argument('--stage', choices=('preflight', 'select'))
    p.add_argument('--private-key', default='.private/v6-auto/transport-private.pem')
    p.add_argument('--scratch'); p.add_argument('--publish'); p.add_argument('--fetch', type=int)
    p.add_argument('--out', default='out/v6-qc-evidence')
    args = p.parse_args(argv)
    if args.publish: publish_aggregates(args.publish)
    elif args.fetch is not None: fetch_aggregates(args.fetch, args.out)
    elif args.run and args.challenge_comment and args.stage and args.scratch:
        forward(args.run, args.challenge_comment, args.stage, private_key=args.private_key, scratch=args.scratch)
    else: p.error('explicit --publish, --fetch or fully bound --run/--challenge-comment/--stage/--scratch required')


if __name__ == '__main__':
    main()
