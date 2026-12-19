"""CI-only sealed new250 handback transport; NEVER annotates, fits or admits data.

Only a small reviewed transport record is versioned. Real human files arrive
as an explicitly supplied same-repository Actions artifact, not public Git
texts. No guessed artifact, automatic latest-run search or model predictions.
Pure validation/extraction helpers support authored, non-corpus fixture tests.
"""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import obj
from tools.training_registry import _regular_file

MAX_ZIP = 16 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
FIELDS = {'schema', 'repository', 'run_id', 'artifact_id', 'artifact_name', 'artifact_sha256',
          'bundle_manifest_file', 'bundle_manifest_sha256', 'purpose'}


def contained(name):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name:
        raise ValueError('canonical contained relative path required')
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or str(p) != name or not p.parts or len(p.parts) > 8:
        raise ValueError('canonical contained relative path required')
    return p


def record(value, repository):
    if (not isinstance(value, dict) or set(value) != FIELDS
            or value['schema'] != 'v6-new-human-transport-v1' or value['repository'] != repository
            or value['purpose'] != 'new250_human_handback_TRAIN_candidate_only'):
        raise ValueError('explicit same-repository new-human transport record required')
    for field in ('run_id', 'artifact_id'):
        if type(value[field]) is not int or value[field] <= 0:
            raise ValueError('actual supplied positive run/artifact IDs required')
    for field in ('artifact_sha256', 'bundle_manifest_sha256'):
        if not isinstance(value[field], str) or re.fullmatch('[0-9a-f]{64}', value[field]) is None:
            raise ValueError('actual supplied immutable archive/manifest SHA required')
    if (not isinstance(value['artifact_name'], str)
            or re.fullmatch(r'v6-new-human-handback-[a-zA-Z0-9_.-]+', value['artifact_name']) is None):
        raise ValueError('explicit new-human handback artifact name required, not preparation/model/held')
    if contained(value['bundle_manifest_file']).suffix != '.json':
        raise ValueError('contained JSON bundle manifest required')
    return value


def source_metadata(transport, run, artifact):
    if (run.get('id') != transport['run_id'] or run.get('repository', {}).get('full_name') != transport['repository']
            or run.get('status') != 'completed' or run.get('conclusion') != 'success'
            or run.get('event') != 'workflow_dispatch' or run.get('run_attempt') != 1):
        raise ValueError('actual successful first-attempt supplied handback CI required')
    if (artifact.get('id') != transport['artifact_id'] or artifact.get('name') != transport['artifact_name']
            or artifact.get('expired') is not False or artifact.get('workflow_run', {}).get('id') != transport['run_id']
            or artifact.get('digest') != 'sha256:' + transport['artifact_sha256']
            or type(artifact.get('size_in_bytes')) is not int or not 0 < artifact['size_in_bytes'] <= MAX_ZIP):
        raise ValueError('supplied artifact identity/digest/retention/size differs')


def extract_archive(path, destination, expected_sha):
    path = _regular_file(path)
    if path.stat().st_size > MAX_ZIP or sha256(path) != expected_sha:
        raise ValueError('downloaded handback archive SHA/size differs')
    target = Path(destination)
    if target.exists() or target.is_symlink() or any(p.is_symlink() for p in target.parents):
        raise ValueError('handback extraction must be fresh and non-linked')
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if not infos or len(infos) > 100 or sum(i.file_size for i in infos) > MAX_EXPANDED:
            raise ValueError('bounded handback archive required')
        seen = set()
        for info in infos:
            name = info.filename.rstrip('/') if info.is_dir() else info.filename
            contained(name)
            if name.casefold() in seen:
                raise ValueError('duplicate/case-colliding handback archive entry')
            seen.add(name.casefold())
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode) or stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR) or info.flag_bits & 1:
                raise ValueError('encrypted/linked/special handback entry forbidden')
        # Validate EVERY entry before creating a file, not just the manifest.
        target.mkdir(parents=True)
        for info in infos:
            output = target / info.filename
            if info.is_dir():
                output.mkdir(parents=True, exist_ok=True)
                continue
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, output.open('xb') as sink:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    sink.write(block)
    return target


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('actual human handback requires first-attempt manual CI, never held acceptance')
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', required=True)
    parser.add_argument('--mode', choices=('validate', 'compare', 'propose'), default='validate')
    parser.add_argument('--out', default='out/v6-new-human-import')
    args = parser.parse_args(argv)
    context()  # before a transport, source, archive or supplied annotation is read
    relative = contained(args.record)
    if not str(relative).startswith('data/reviews/v6-new/') or relative.suffix != '.json':
        raise ValueError('only reviewed small new-human transport metadata under data/reviews/v6-new/')
    metadata_path = _regular_file(ROOT / str(relative))
    if metadata_path.stat().st_size > 16384:
        raise ValueError('transport record is small metadata only, never annotation text')
    transport = record(obj(metadata_path), os.environ['GITHUB_REPOSITORY'])
    prefix = 'repos/' + transport['repository'] + '/actions/'
    def api(resource):
        return json.loads(subprocess.check_output(['gh', 'api', prefix + resource]))
    run = api('runs/' + str(transport['run_id']))
    artifact = api('artifacts/' + str(transport['artifact_id']))
    source_metadata(transport, run, artifact)
    out = Path(args.out)
    work = out / 'transport-private'
    if work.exists() or work.is_symlink() or any(p.is_symlink() for p in work.parents):
        raise ValueError('handback transport refuses overwrite/link')
    work.mkdir(parents=True)
    archive = work / 'handback.zip'
    with archive.open('xb') as sink:
        subprocess.run(['gh', 'api', prefix + 'artifacts/' + str(transport['artifact_id']) + '/zip'], stdout=sink, check=True)
    folder = extract_archive(archive, work / 'files', transport['artifact_sha256'])
    manifest = _regular_file(folder / transport['bundle_manifest_file'])
    if sha256(manifest) != transport['bundle_manifest_sha256']:
        raise ValueError('downloaded new-human bundle manifest SHA differs')
    from tools.new_human_v6 import main as import_main
    import_main(['--bundle-manifest', str(manifest), '--mode', args.mode, '--out', str(out / 'result')])
    write_json(out / 'transport-receipt.json', {'schema': 'v6-new-human-transport-receipt-v1',
        'provenance': provenance(), 'source_run_id': transport['run_id'], 'source_artifact_id': transport['artifact_id'],
        'transport_record_sha256': sha256(metadata_path), 'source_archive_sha256': transport['artifact_sha256'],
        'bundle_manifest_sha256': transport['bundle_manifest_sha256'], 'mode': args.mode,
        'candidate_only_not_admitted': True, 'model_fit_or_inference': False,
        'held_opened': False, 'runtime_promoted': False, 'all_pass': True})
    return 0


if __name__ == '__main__':
    main()
