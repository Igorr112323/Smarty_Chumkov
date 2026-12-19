"""Read an exact CI feature artifact, bound to approved data and extraction code."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import subprocess

from tools.protocol_common import ROOT, sha256


def load(directory, data, encoder_sha):
    def unique(name):
        paths = list(Path(directory).rglob(name))
        if len(paths) != 1:
            raise ValueError('requires exactly one CI cache file: ' + name)
        return paths[0]
    report = json.loads(unique('model-head-training.json').read_text())
    if report['training_data_sha256'] != data['training_data_sha256'] or report['encoder_sha256'] != encoder_sha:
        raise ValueError('cache registry/encoder identity differs')
    for name in ('spanver/model_features.py', 'spanver/fresh_ranker.py', 'spanver/claims.py'):
        if report['feature_source_sha256'][name] != sha256(ROOT / name):
            raise ValueError('cached extractor changed: ' + name)
    source_sha = report['provenance']['sha']
    response = json.loads(subprocess.check_output(['gh', 'api', f'repos/Igorr112323/Smarty_Chumkov/contents/spanver/ensemble.py?ref={source_sha}']))
    source = base64.b64decode(response['content'])
    if hashlib.sha256(source).hexdigest() != report['feature_source_sha256']['spanver/ensemble.py']:
        raise ValueError('original extraction code SHA differs')
    def functions(text):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(text).body
                if isinstance(n, ast.FunctionDef) and n.name in ('feature_table', 'token_summary')}
    if functions(source) != functions((ROOT / 'spanver/ensemble.py').read_bytes()):
        raise ValueError('cached extraction AST changed')
    cache = unique('features.jsonl')
    if sha256(cache) != report['feature_cache_sha256']:
        raise ValueError('cached feature SHA differs')
    tables = {'train': {}, 'val': {}}
    for line in cache.read_text().splitlines():
        row = json.loads(line)
        tables[row['split']][row['pair_id']] = row['table']
    return tables, report
