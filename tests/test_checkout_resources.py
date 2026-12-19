"""Byte-bound CI artifacts must survive a Windows-style Git checkout unchanged."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not shutil.which('git') or not (ROOT / '.git').exists(), reason='requires a Git checkout')
def test_windows_git_checkout_preserves_sha_bound_runtime_resources(tmp_path):
    names = ('spanver/ranker_weights.json', 'spanver/precision_config.json',
             'spanver/multispan_config.json', 'spanver/model_head.json',
             'spanver/multispan.py', 'spanver/model_runtime.py')
    # checkout-index writes only to the temporary prefix, never switches the
    # branch/index and exercises Git's real Windows autocrlf conversion.
    subprocess.run(['git', '-c', 'core.autocrlf=true', '-c', 'core.eol=crlf',
                    'checkout-index', '--prefix=' + tmp_path.as_posix() + '/', '--', *names],
                   cwd=ROOT, check=True, capture_output=True)
    for name in names:
        committed = subprocess.check_output(['git', 'show', ':' + name], cwd=ROOT)
        actual = (tmp_path / name).read_bytes()
        assert actual == committed, name + ' changed bytes under Windows autocrlf'
        assert b'\r\n' not in actual, name
    config = json.loads((tmp_path / 'spanver/multispan_config.json').read_text(encoding='utf-8'))
    for name, field in (('ranker_weights.json', 'ranker_sha256'),
                        ('precision_config.json', 'precision_sha256')):
        assert hashlib.sha256((tmp_path / 'spanver' / name).read_bytes()).hexdigest() == config[field]
