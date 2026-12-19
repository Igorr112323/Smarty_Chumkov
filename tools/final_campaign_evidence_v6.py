"""Authenticated aggregate receipts for the final V6 continuation, not raw data.

Ordinary TRAIN inputs/annotations are branch files or CI artifacts under the
curator's permanent transport cancellation. No encryption or key dependency.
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

BRANCH = 'arena/a09b0669-smarty-chumkov'
WORKFLOW = '.github/workflows/v6-final-campaign.yml'
MARKER = '<!--v6-final-campaign-evidence-v1-->'
STAGES = {'fixtures', 'export', 'seal-A', 'seal-B', 'arbitrate', 'numerical-fixtures',
          'silver-preflight', 'silver', 'stack', 'freeze', 'val'}


def publish(stage, value):
    if stage not in STAGES or os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('registered final-campaign aggregate stage in CI required')
    j.no_plaintext(value)
    raw = j.canonical(value)
    if not 0 < len(raw) <= j.MAX_BYTES: raise ValueError('bounded aggregate required')
    encoded = j.b64(zlib.compress(raw, 9))
    parts = [encoded[i:i + 24000] for i in range(0, len(encoded), 24000)]
    if len(parts) > 200: raise ValueError('bounded aggregate frame count required')
    for i, data in enumerate(parts):
        frame = {'schema': 'v6-final-campaign-public-frame-v1', 'stage': stage,
            'run_id': os.environ['GITHUB_RUN_ID'], 'head_sha': os.environ['SPANVER_SOURCE_SHA'],
            'part': i + 1, 'parts': len(parts), 'bytes': len(raw), 'sha256': j.sha(raw), 'data': data}
        body = MARKER + '\n```json\n' + json.dumps(frame, separators=(',', ':')) + '\n```'
        subprocess.run(['gh', 'api', '--method', 'POST', 'repos/' + j.REPO + '/issues/28/comments', '--input', '-'],
            input=json.dumps({'body': body}), text=True, stdout=subprocess.PIPE, check=True)


def fetch(run_id, directory):
    run = j.gh('actions/runs/' + str(run_id))
    stage = run['display_title'].removeprefix('V6 final / ')
    if (run['id'] != run_id or run['path'] != WORKFLOW or stage not in STAGES or run['run_attempt'] != 1
            or run['head_branch'] != BRANCH or run['status'] != 'completed'
            or run['conclusion'] not in {'success', 'failure'} or run['repository']['full_name'] != j.REPO
            or run['event'] not in ({'push', 'workflow_dispatch'} if stage == 'fixtures' else {'workflow_dispatch'})
            or not re.fullmatch('[0-9a-f]{40}', run['head_sha'])):
        raise ValueError('completed exact-source first-attempt final-campaign workflow required')
    artifacts = j.gh(f'actions/runs/{run_id}/artifacts?per_page=100')
    expected = 'v6-final-' + stage + '-public'
    if artifacts['total_count'] != len(artifacts['artifacts']) or sum(a['name'] == expected for a in artifacts['artifacts']) != 1:
        raise ValueError('one exact source-bound public artifact required')
    for a in artifacts['artifacts']:
        if (a['expired'] or a['workflow_run']['id'] != run_id or a['workflow_run']['head_sha'] != run['head_sha']
                or not re.fullmatch('sha256:[0-9a-f]{64}', a.get('digest', ''))):
            raise ValueError('artifact run/head/digest differs')
    jobs = j.gh(f'actions/runs/{run_id}/jobs?per_page=100')
    own = [x for x in jobs['jobs'] if x['name'] == 'final-' + stage and x['conclusion'] != 'skipped']
    if len(own) != 1 or own[0]['conclusion'] != run['conclusion']:
        raise ValueError('exact terminal stage job required')
    collected, page = {}, 1
    while True:
        comments = j.gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            body = c.get('body', '')
            if c['user']['login'] != 'github-actions[bot]' or not body.startswith(MARKER): continue
            f = j.strict_json(body.split('```json\n', 1)[1].split('\n```', 1)[0])
            if str(f.get('run_id')) != str(run_id): continue
            if (f.get('schema') != 'v6-final-campaign-public-frame-v1' or f.get('stage') != stage
                    or f.get('head_sha') != run['head_sha'] or type(f.get('parts')) is not int or not 0 < f['parts'] <= 200
                    or type(f.get('part')) is not int or not 0 < f['part'] <= f['parts']
                    or type(f.get('bytes')) is not int or not 0 < f['bytes'] <= j.MAX_BYTES or not j.valid_sha(f.get('sha256'))):
                raise ValueError('invalid source/scope/size of final evidence frame')
            key = (f['sha256'], f['bytes'], f['parts']); bucket = collected.setdefault(key, {})
            if f['part'] in bucket and bucket[f['part']] != f['data']: raise ValueError('conflicting frame')
            bucket[f['part']] = f['data']
        if len(comments) < 100: break
        page += 1
    if len(collected) != 1: raise ValueError('one complete authenticated stage report required')
    (digest, size, n), parts = next(iter(collected.items()))
    if set(parts) != set(range(1, n + 1)): raise ValueError('missing evidence frame')
    raw = j.unpack(j.un64(''.join(parts[k] for k in range(1, n + 1))), size)
    if j.sha(raw) != digest: raise ValueError('aggregate SHA differs')
    r = j.strict_json(raw); j.no_plaintext(r)
    if (r['stage'] != stage or r['provenance']['sha'] != run['head_sha']
            or str(r['provenance']['run_id']) != str(run_id) or r['all_pass'] is not (run['conclusion'] == 'success')):
        raise ValueError('body source/status differs')
    out = Path(directory) / str(run_id); out.mkdir(parents=True, exist_ok=True)
    path = out / (stage + '.json')
    if path.exists() and j.regular(path).read_bytes() != raw: raise ValueError('refuse conflicting report overwrite')
    path.write_bytes(raw)
    write_json(out / '_verified-run.json', {'run': run, 'jobs': jobs, 'artifacts': artifacts})
    print('Authenticated final-campaign', stage, run['conclusion'], '; no raw inputs or numerical operations here.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--fetch', type=int, required=True)
    p.add_argument('--out', default='out/v6-final-evidence'); a = p.parse_args(); fetch(a.fetch, a.out)
