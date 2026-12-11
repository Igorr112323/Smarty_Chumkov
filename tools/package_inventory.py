"""Explain ZIP size by actual entries/methods; no model execution or corpus IO."""
import argparse
import ast
from collections import Counter
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json

REQUIRED = {
    'CLI': ('spanver/cli.py', 'main'),
    'local_web_HTTP_API': ('spanver/api.py', 'serve'),
    'model_features': ('spanver/model_features.py', 'token_attention'),
    'model_score': ('spanver/model_score.py', 'verify_model'),
    'calibration': ('spanver/module.py', 'calibrate_share'),
}


def inventory(path):
    with zipfile.ZipFile(path) as archive:
        entries = [{'name': info.filename, 'bytes': info.file_size, 'compressed_bytes': info.compress_size,
                    'method': {0: 'STORED', 8: 'DEFLATE'}.get(info.compress_type, str(info.compress_type)),
                    'sha256': hashlib.sha256(archive.read(info)).hexdigest()} for info in archive.infolist()]
        names = Counter(row['name'] for row in entries)
        modules = {}
        for label, (name, symbol) in REQUIRED.items():
            tree = ast.parse(archive.read(name).decode('utf-8')) if name in names else None
            modules[label] = bool(tree and any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == symbol for node in tree.body))
        feature_names = None
        if 'spanver/model_features.py' in names:
            tree = ast.parse(archive.read('spanver/model_features.py').decode('utf-8'))
            for node in tree.body:
                if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'ATTENTION_FEATURES' for target in node.targets):
                    feature_names = list(ast.literal_eval(node.value))
        modules['five_model_feature_names'] = feature_names == ['doc_attention_share', 'attention_entropy', 'cos_proximity', 'doc_overlap', 'uncertainty']
        return {'bytes': Path(path).stat().st_size, 'sha256': sha256(path), 'entries': entries,
                'duplicate_entries': {name: count for name, count in names.items() if count > 1},
                'required_modules': modules, 'model_feature_names': feature_names,
                'all_required_modules_present': all(modules.values())}


def compare(package, baseline):
    current, old = inventory(package), inventory(baseline)
    new_names, old_names = {row['name'] for row in current['entries']}, {row['name'] for row in old['entries']}
    return {'provenance': provenance(), 'current': current, 'baseline': old,
            'removed_entries': sorted(old_names - new_names), 'added_entries': sorted(new_names - old_names),
            'all_pass': current['all_required_modules_present'] and not current['duplicate_entries'],
            'explanation': 'Original ZIP_STORED vs current deterministic DEFLATE compression. See exact entry/byte/method lists; presence is not M9 semantics or model-head/calibration quality acceptance.',
            'model_weights_external': True, 'accepted_head_available': False, 'M9_quality_accepted': False}


def markdown(report):
    current, old = report['current'], report['baseline']
    text = ['# ZIP composition', '', f"CI source: `{report['provenance'].get('sha')}` · {report['provenance'].get('run_url')}", '',
            f"Baseline: {old['bytes']} bytes. Current: {current['bytes']} bytes; SHA `{current['sha256']}`.", '', report['explanation'], '',
            f"Removed entries: {report['removed_entries'] or 'none'}. Added entries: {report['added_entries'] or 'none'}.", '',
            f"Required modules: {current['required_modules']}. Five model feature names: {current['model_feature_names']}.", '',
            '**Presence only**: model modules were not removed. External weights and a trained head are separate; existing feature/calibration quality remains unaccepted.', '',
            '| Entry | Bytes | Compressed | Method | SHA-256 |', '|---|---:|---:|---|---|']
    for row in current['entries']:
        text.append(f"| `{row['name']}` | {row['bytes']} | {row['compressed_bytes']} | {row['method']} | `{row['sha256']}` |")
    return '\n'.join(text) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', required=True)
    parser.add_argument('--baseline', default='artifacts/spanver-0.2.0.zip')
    parser.add_argument('--out', default='out/package')
    args = parser.parse_args(argv)
    report = compare(args.package, args.baseline)
    write_json(Path(args.out) / 'package-inventory.json', report)
    (Path(args.out) / 'package-inventory.md').write_text(markdown(report), encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('all_pass', 'removed_entries', 'added_entries', 'explanation')}, ensure_ascii=False))
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
