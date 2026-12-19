"""Ordinary source-bound CI JSON evidence, no encrypted packet layer.

Raw TRAIN files/matrices live in ordinary CI artifacts; these bounded issue
frames expose aggregate receipts where artifact redirect hosts are unavailable.
No corpus or model work occurs here.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as j
from tools.protocol_common import write_json

WORKFLOW = '.github/workflows/v6-qc-plaintext.yml'
BRANCH = 'arena/a09b0669-smarty-chumkov'
MARKER = '<!--v6-QC-plaintext-evidence-v1-->'
KINDS = {'fixtures', 'rebuild', 'failure'}


def publish(kind, value):
    if kind not in KINDS or os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('registered plaintext aggregate kinds in CI only')
    j.no_plaintext(value)  # Raw rows belong to the separately uploaded ordinary files.
    raw = j.canonical(value)
    if not 0 < len(raw) <= j.MAX_BYTES: raise ValueError('bounded aggregate required')
    encoded = j.b64(zlib.compress(raw, 9)); parts = [encoded[i:i + 24000] for i in range(0, len(encoded), 24000)]
    if len(parts) > 200: raise ValueError('bounded frame count required')
    for i, data in enumerate(parts):
        frame = {'schema': 'v6-QC-plaintext-public-frame-v1', 'kind': kind,
                 'run_id': os.environ['GITHUB_RUN_ID'], 'head_sha': os.environ['SPANVER_SOURCE_SHA'],
                 'part': i + 1, 'parts': len(parts), 'bytes': len(raw), 'sha256': j.sha(raw), 'data': data}
        body = MARKER + '\n```json\n' + json.dumps(frame, separators=(',', ':')) + '\n```'
        subprocess.run(['gh', 'api', '--method', 'POST', 'repos/' + j.REPO + '/issues/28/comments', '--input', '-'],
                       input=json.dumps({'body': body}), text=True, stdout=subprocess.PIPE, check=True)


def fetch(run_id, out):
    run = j.gh('actions/runs/' + str(run_id))
    if (run['path'] != WORKFLOW or run['run_attempt'] != 1 or run['head_branch'] != BRANCH
            or run['status'] != 'completed' or run['event'] not in {'push', 'workflow_dispatch'}
            or run['repository']['full_name'] != j.REPO or not re.fullmatch('[0-9a-f]{40}', run['head_sha'])
            or run['conclusion'] not in {'success', 'failure'}):
        raise ValueError('exact completed first-attempt plaintext workflow required, FAIL preserved')
    stage = run['display_title'].removeprefix('V6 QC plaintext / ')
    if stage not in {'fixtures', 'rebuild'} or (run['event'] == 'push' and stage != 'fixtures'):
        raise ValueError('exact authored or TRAIN replay stage required')
    artifacts = j.gh('actions/runs/' + str(run_id) + '/artifacts')
    expected = 'v6-QC-plaintext-' + ('authored-fixtures' if stage == 'fixtures' else 'rebuild-public-receipt')
    if (not artifacts['artifacts'] or artifacts['total_count'] != len(artifacts['artifacts'])
            or sum(a['name'] == expected for a in artifacts['artifacts']) != 1):
        raise ValueError('one source-bound plaintext public artifact required')
    for a in artifacts['artifacts']:
        if (a['expired'] or a['workflow_run']['id'] != run_id or a['workflow_run']['head_sha'] != run['head_sha']
                or not re.fullmatch('sha256:[0-9a-f]{64}', a.get('digest', ''))):
            raise ValueError('exact current run/head artifact metadata required')
    jobs = j.gh('actions/runs/' + str(run_id) + '/jobs?per_page=100')
    job_name = 'authored-exact-bytes-and-provenance' if stage == 'fixtures' else 'exact-four-TRAIN-payloads'
    active = [x for x in jobs['jobs'] if x['name'] == job_name]
    if len(active) != 1 or active[0]['conclusion'] != run['conclusion']:
        raise ValueError('exact concluded stage job required, no failed-run promotion')
    collected, page = {}, 1
    while True:
        comments = j.gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            body = c.get('body', '')
            if c['user']['login'] != 'github-actions[bot]' or not body.startswith(MARKER): continue
            f = j.strict_json(body.split('```json\n', 1)[1].split('\n```', 1)[0])
            if str(f.get('run_id')) != str(run_id): continue
            if (f.get('schema') != 'v6-QC-plaintext-public-frame-v1' or f.get('head_sha') != run['head_sha']
                    or f.get('kind') not in KINDS or type(f.get('parts')) is not int or not 0 < f['parts'] <= 200
                    or type(f.get('part')) is not int or not 0 < f['part'] <= f['parts']
                    or type(f.get('bytes')) is not int or not 0 < f['bytes'] <= j.MAX_BYTES or not j.valid_sha(f.get('sha256'))):
                raise ValueError('plaintext evidence source/scope/size invalid')
            key = (f['kind'], f['sha256'], f['bytes'], f['parts']); bucket = collected.setdefault(key, {})
            if f['part'] in bucket and bucket[f['part']] != f['data']: raise ValueError('conflicting evidence frame')
            bucket[f['part']] = f['data']
        if len(comments) < 100: break
        page += 1
    directory = Path(out) / str(run_id); values = {}; kinds = set()
    for (kind, digest, length, n), parts in collected.items():
        if kind in kinds or set(parts) != set(range(1, n + 1)): raise ValueError('one complete report per kind required')
        kinds.add(kind)
        raw = j.unpack(j.un64(''.join(parts[i] for i in range(1, n + 1))), length)
        if j.sha(raw) != digest: raise ValueError('plaintext evidence SHA differs')
        value = j.strict_json(raw); j.no_plaintext(value)
        if (value['provenance']['sha'] != run['head_sha'] or str(value['provenance']['run_id']) != str(run_id)
                or kind not in {stage, 'failure'} or value.get('all_pass') is not (run['conclusion'] == 'success')):
            raise ValueError('plaintext evidence body source/status differs')
        values[kind] = raw
    if stage not in kinds: raise ValueError('no authenticated stage aggregate for run')
    directory.mkdir(parents=True, exist_ok=True)
    for kind, raw in values.items():
        path = directory / (kind + '.json')
        if path.exists() and j.regular(path).read_bytes() != raw: raise ValueError('refuse conflicting evidence overwrite')
    for kind, raw in values.items(): (directory / (kind + '.json')).write_bytes(raw)
    write_json(directory / '_verified-run.json', {'run': run, 'jobs': jobs, 'artifacts': artifacts})
    print('Fetched source-bound plaintext aggregate receipts; raw files remain ordinary CI artifacts.')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--fetch', type=int, required=True)
    p.add_argument('--out', default='out/QC-plaintext-evidence'); a = p.parse_args(argv)
    fetch(a.fetch, a.out)


if __name__ == '__main__': main()
