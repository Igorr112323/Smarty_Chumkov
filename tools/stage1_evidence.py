"""Authenticated aggregate-only CI transport for post-V6 reporting.

No TRAIN rows, source text, predictions, per-pair counts or learned weights are
published in issues. Full raw evidence stays in the CI artifacts. Embedded CSV
and SVG contain only aggregate curve points, never corpus strings/identities.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as j
from tools.protocol_common import write_json

MARKER = '<!--stage1-consolidation-evidence-v1-->'
BRANCH = 'arena/a09b0669-smarty-chumkov'
WORKFLOWS = {'.github/workflows/stage1-consolidation.yml', '.github/workflows/stage1-report.yml',
             '.github/workflows/stage1-modern-encoder.yml'}
PUBLIC_NAMES = {'frozen-winner-curve.csv', 'frozen-winner-curve.svg',
                'README.md', 'STATUS.md', 'artifacts/compliance.json',
                'docs/reports/stage1-technical-report.md',
                'docs/reports/stage1-evidence/experiments.json'}


def publish(report, directory=None):
    if os.environ.get('GITHUB_ACTIONS') != 'true': raise ValueError('CI publisher only')
    j.no_plaintext(report)
    files = {}
    if directory is not None:
        for name in report.get('public_files', {}):
            if name not in PUBLIC_NAMES: raise ValueError('aggregate-only embedded filename required')
            path = j.regular(Path(directory) / name)
            raw = path.read_bytes(); expected = report['public_files'][name]
            if hashlib.sha256(raw).hexdigest() != expected['sha256'] or len(raw) != expected['bytes']:
                raise ValueError('embedded aggregate differs from its measured CI manifest')
            files[name] = raw.decode('utf-8')
    payload = {'report': report, 'aggregate_public_files': files}
    raw = j.canonical(payload)
    if len(raw) > j.MAX_BYTES: raise ValueError('bounded aggregate transport required')
    encoded = j.b64(zlib.compress(raw, 9))
    parts = [encoded[i:i+24000] for i in range(0, len(encoded), 24000)]
    for i, data in enumerate(parts):
        frame = {'schema':'stage1-aggregate-frame-v1','run_id':os.environ['GITHUB_RUN_ID'],
                 'head_sha':os.environ['SPANVER_SOURCE_SHA'],'part':i+1,'parts':len(parts),
                 'bytes':len(raw),'sha256':j.sha(raw),'data':data}
        body = MARKER + '\n```json\n' + json.dumps(frame,separators=(',',':')) + '\n```'
        subprocess.run(['gh','api','--method','POST','repos/'+j.REPO+'/issues/28/comments','--input','-'],
                       input=json.dumps({'body':body}),text=True,stdout=subprocess.PIPE,check=True)
    print('Published aggregate-only stage1 evidence:', len(parts), 'SHA-framed parts',flush=True)


def fetch(run_id, out):
    run = j.gh('actions/runs/' + str(run_id))
    if (run['path'] not in WORKFLOWS or run['head_branch'] != BRANCH or run['run_attempt'] != 1
            or run['status'] != 'completed' or run['event'] not in {'push','workflow_dispatch'}):
        raise ValueError('terminal exact-source consolidation CI required')
    frames = {}; page = 1
    while True:
        comments = j.gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            body = c.get('body','')
            if c['user']['login'] != 'github-actions[bot]' or not body.startswith(MARKER): continue
            f = j.strict_json(body.split('```json\n',1)[1].split('\n```',1)[0])
            if str(f.get('run_id')) != str(run_id): continue
            if (f.get('schema') != 'stage1-aggregate-frame-v1' or f.get('head_sha') != run['head_sha']
                    or type(f.get('parts')) is not int or not 0 < f['parts'] <= 200
                    or type(f.get('part')) is not int or not 0 < f['part'] <= f['parts']
                    or type(f.get('bytes')) is not int or not 0 < f['bytes'] <= j.MAX_BYTES or not j.valid_sha(f.get('sha256'))):
                raise ValueError('invalid aggregate frame source/scope/size')
            key = (f['sha256'],f['bytes'],f['parts'])
            own = frames.setdefault(key,{})
            if f['part'] in own and own[f['part']] != f['data']: raise ValueError('conflicting frame')
            own[f['part']] = f['data']
        if len(comments) < 100: break
        page += 1
    # A numerical run also has a fixture report. Select the expected schema,
    # never combine different payloads or reinterpret a fixture as a result.
    if run['path'] == '.github/workflows/stage1-modern-encoder.yml':
        stage = run['display_title'].rsplit(' / ', 1)[-1]
        expected = {'fixtures':'stage1-modern-encoder-fixtures-v1',
                    'preflight':'stage1-modern-encoder-preflight-v1',
                    'oof':'stage1-modern-encoder-result-v1'}[stage]
    elif run['path'] == '.github/workflows/stage1-report.yml':
        stage = run['display_title'].rsplit(' / ', 1)[-1]
        expected = {'render':'stage1-report-build-v1','fixtures':'stage1-report-fixtures-v1',
                    'modern-fixture-diagnostic':'stage1-authored-diagnostic-v1'}[stage]
    else:
        expected = 'stage1-frozen-tradeoff-result-v1' if run['display_title'].endswith(' / curve') else 'stage1-tradeoff-authored-fixtures-v1'
    payloads = []
    for (sha,size,n),parts in frames.items():
        if set(parts) != set(range(1,n+1)): raise ValueError('incomplete evidence payload')
        raw = j.unpack(j.un64(''.join(parts[i] for i in range(1,n+1))),size)
        if j.sha(raw) != sha: raise ValueError('aggregate SHA differs')
        payload = j.strict_json(raw)
        if payload['report'].get('schema') == expected: payloads.append(payload)
    if len(payloads) != 1: raise ValueError('one complete schema-matched aggregate report required')
    payload = payloads[0]; report = payload['report']; j.no_plaintext(report)
    if (report['provenance']['sha'] != run['head_sha'] or str(report['provenance']['run_id']) != str(run_id)
            or report['all_pass'] is not True or run['conclusion'] != 'success'):
        raise ValueError('successful source-bound report required')
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    write_json(out/'report.json',report)
    for name, content in payload['aggregate_public_files'].items():
        if name not in PUBLIC_NAMES: raise ValueError('unexpected embedded file')
        raw = content.encode('utf-8'); contract = report['public_files'][name]
        if hashlib.sha256(raw).hexdigest() != contract['sha256'] or len(raw) != contract['bytes']:
            raise ValueError('embedded aggregate bytes differ')
        target = out/name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or any(p.is_symlink() for p in target.parents): raise ValueError('linked output forbidden')
        target.write_bytes(raw)
    artifacts = j.gh(f'actions/runs/{run_id}/artifacts?per_page=100')
    jobs = j.gh(f'actions/runs/{run_id}/jobs?per_page=100')
    if artifacts['total_count'] != len(artifacts['artifacts']) or jobs['total_count'] != len(jobs['jobs']):
        raise ValueError('complete run metadata required')
    write_json(out/'_verified-run.json',{'run':run,'artifacts':artifacts,'jobs':jobs})
    print('Authenticated aggregate report and aggregate curve files; no numerical recomputation')


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--publish');a.add_argument('--directory');a.add_argument('--fetch',type=int);a.add_argument('--out')
    args=a.parse_args()
    if args.publish:publish(j.strict_json(j.regular(args.publish).read_bytes()),args.directory)
    elif args.fetch and args.out:fetch(args.fetch,args.out)
    else:raise ValueError('explicit aggregate publish or authenticated fetch required')


if __name__=='__main__':main()
