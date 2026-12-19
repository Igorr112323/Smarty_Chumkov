import subprocess
import sys
from types import SimpleNamespace

from spanver import __version__
from tools import exe_smoke


def test_version_command_works_without_subcommand():
    result=subprocess.run([sys.executable,'-m','spanver','--version'],capture_output=True,text=True,check=True)
    assert result.stdout.strip()=='spanver '+__version__


def test_windows_build_facts_are_measured_not_claimed(monkeypatch):
    # Populate platform.uname() before the mock replaces its native tuple on Windows.
    exe_smoke.platform.uname()
    monkeypatch.setattr(exe_smoke.sys,'getwindowsversion',lambda:SimpleNamespace(major=10,build=26100),raising=False)
    result=exe_smoke.platform_facts()
    assert result['windows_10_plus'] and result['windows_build']==26100
    monkeypatch.setattr(exe_smoke.sys,'getwindowsversion',lambda:SimpleNamespace(major=6,build=7601),raising=False)
    assert not exe_smoke.platform_facts()['windows_10_plus']


def test_release_notes_show_actual_exe_sha_when_all_acceptance_exists(tmp_path):
    import json
    from tools import release_gate
    from tools.protocol_common import sha256

    sha='a'*40
    run='https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123'
    assets=tmp_path/'inputs'
    assets.mkdir()
    for name in ('spanver-0.2.0.zip','spanver.exe','model_head.json','weights.zip','model_provenance.json'):
        (assets/name).write_bytes(('synthetic unit-test asset: '+name).encode())
    snapshot=tmp_path/'status.json'
    snapshot.write_text(json.dumps({'source_sha':sha,'all_closed':True,'metrics':[
        {'metric':f'M{i}','closed':True,'status':'PASS (unit fixture)','run_url':run}for i in range(1,21)]}))
    out=tmp_path/'release'
    assert release_gate.main(['--snapshot',str(snapshot),'--assets',str(assets),'--sha',sha,'--out',str(out)])==0
    actual=sha256(assets/'spanver.exe')
    assert actual in (out/'release-notes.md').read_text()
    assert f'{actual}  spanver.exe' in (out/'SHA256SUMS').read_text()
