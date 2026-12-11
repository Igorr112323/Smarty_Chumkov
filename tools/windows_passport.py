"""Passport for an explicitly scoped standalone lexical Windows prerelease.

This does not call/relax the complete-product M1-M20 release gate. A preview
release must disclose missing model runtime and unaccepted quality metrics.
"""
import argparse
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.protocol_common import sha256, write_json


def build(directory, tag):
    directory=Path(directory)
    if not re.fullmatch(r'windows-v[0-9]+\.[0-9]+\.[0-9]+-pr50-[a-z0-9]+',tag):
        raise ValueError('Windows preview tag must be windows-vX.Y.Z-pr50-suffix, never a complete product release tag')
    report=json.loads((directory/'exe.json').read_text())
    executable=directory/'spanver.exe'
    if not (report.get('all_pass') is True and report.get('deterministic') is True
            and report['bytes']==executable.stat().st_size<=9_000_000 and report['sha256']==sha256(executable)
            and report['platform']['windows_10_plus'] and report['returncode']==report['version_returncode']==0
            and report['standalone_cwd_outside_checkout']):
        raise ValueError('Windows artifact does not meet measured M18 delivery gates')
    p=report['provenance']
    if not p.get('run_url') or not p.get('sha'):
        raise ValueError('measured CI source identity required')
    passport={'scope':'M18 standalone lexical Windows preview ONLY; not complete product or model runtime acceptance',
              'tag':tag,'source_sha':p['sha'],'run_url':p['run_url'],'provenance':p,'exe_sha256':report['sha256'],
              'bytes':report['bytes'],'minimum_os':'Windows 10 x64','tested_os':report['platform'],
              'python_required':False,'network_required':False,'gpu_required':False,
              'model_runtime_included':False,'model_backend_verified':False,'complete_product_release':False,
              'version':report['version_stdout'].strip(),'smoke':{'exit_code':report['returncode'],'version_exit_code':report['version_returncode'],
              'outside_checkout':report['standalone_cwd_outside_checkout'],'python_paths_removed':True},'all_pass':True}
    write_json(directory/'windows-passport.json',passport)
    notes=f'''# SpanVer Windows preview — M18 only

**This is a scoped prerelease, NOT the complete accepted M1–M20 product.** The full-product release gate is unchanged. Semantic/full-product quality and model-specific ai_share acceptance remain separate. A validated lexical synthetic source-mixture estimator is not proof of authorship, model-specific estimator acceptance or publication.

- Source: `{p['sha']}`; [measured Windows CI]({p['run_url']}).
- `spanver.exe`: **{report['bytes']} bytes** (limit9,000,000).
- SHA-256: **`{report['sha256']}`** (also SHA256SUMS).
- Version: `{passport['version']}`. Minimum OS: Windows10 x64; measured runner: `{report['platform']['system']} {report['platform']['version']}`, build{report['platform']['windows_build']}.
- Two independent builds are byte-identical. Standalone smoke outside checkout, with Python paths removed and PATH limited to Windows system directories: verify exit{report['returncode']}, version exit{report['version_returncode']}.
- No Python installation, network or GPU required for the **lexical** backend. Transformer weights/runtime are **not** bundled in this ≤9MB exe; `--backend model` is not claimed to work here.

## Run

Download spanver.exe, SHA256SUMS, windows-passport.json and exe.json. In PowerShell verify `(Get-FileHash .\\spanver.exe -Algorithm SHA256).Hash` against SHA256SUMS before launching.

```
.\\spanver.exe --version
.\\spanver.exe verify --answer answer.txt --document doc.txt
.\\spanver.exe serve --host 127.0.0.1 --port 8765
```

Inference is offline. The local web interface binds to the supplied host; do not expose it to untrusted networks. AI-share is a synthetic source-mixture diagnostic, not proof of authorship. Detailed stdout/stderr, return codes and OS facts are in exe.json.
'''
    (directory/'windows-release-notes.md').write_text(notes,encoding='utf-8')
    return passport


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--directory',required=True);p.add_argument('--tag',required=True)
    a=p.parse_args(argv);build(a.directory,a.tag);return 0


if __name__=='__main__':raise SystemExit(main())
