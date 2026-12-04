import json
import pytest
from tools.windows_passport import build
from tools.protocol_common import sha256


def artifact(tmp_path):
    (tmp_path/'spanver.exe').write_bytes(b'synthetic PE bytes, no OS claim outside fixture')
    row={'all_pass':True,'deterministic':True,'bytes':(tmp_path/'spanver.exe').stat().st_size,
         'sha256':sha256(tmp_path/'spanver.exe'),'platform':{'windows_10_plus':True,'system':'Windows','version':'10.0.26100','windows_build':26100},
         'returncode':0,'version_returncode':0,'standalone_cwd_outside_checkout':True,'version_stdout':'spanver 0.2.0\n',
         'provenance':{'sha':'a'*40,'run_url':'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123'}}
    (tmp_path/'exe.json').write_text(json.dumps(row))
    return row


def test_passport_is_explicitly_not_complete_product_or_model_runtime(tmp_path):
    artifact(tmp_path)
    p=build(tmp_path,'windows-v0.2.0-pr50-unit')
    assert p['all_pass'] and not p['model_runtime_included'] and not p['complete_product_release']
    assert not p['python_required'] and p['minimum_os']=='Windows 10 x64'
    notes=(tmp_path/'windows-release-notes.md').read_text()
    assert 'NOT the complete accepted' in notes and p['exe_sha256'] in notes
    assert 'not proof of authorship' in notes and 'or publication' in notes
    with pytest.raises(ValueError,match='never a complete'):
        build(tmp_path,'v0.2.0')


def test_tampering_or_smoke_failure_prevents_preview_publication(tmp_path):
    row=artifact(tmp_path);row['returncode']=1
    (tmp_path/'exe.json').write_text(json.dumps(row))
    with pytest.raises(ValueError,match='measured M18'):
        build(tmp_path,'windows-v0.2.0-pr50-unit')


def test_build_retains_passport_without_enabling_release_publication():
    from pathlib import Path
    workflow = (Path(__file__).resolve().parent.parent / '.github/workflows/exe.yml').read_text()
    build_job, publish_job = workflow.split('  publish-windows-preview:', 1)
    assert 'python tools/windows_passport.py --directory out/exe ' in build_job
    assert 'retention-days: 90' in build_job
    assert 'gh release' not in build_job and 'gh api' not in build_job
    assert "github.event_name == 'workflow_dispatch' && inputs.windows_preview_tag != ''" in publish_job
