"""Separate Windows-only synthetic test. Never count this as a pass for a symbolic link."""
from pathlib import Path
import os,sys,json,hashlib,datetime,contextlib,io,tempfile,_winapi
from unittest.mock import patch
r=Path(os.environ['ROOT_PROJECT']).resolve()
w=Path(os.environ['WORK63']).resolve()
sys.path[:0]=[str(r/'tests/isolation'),str(r),str(w/'audit/synthetic')]
import unit_data_guard
unit_data_guard.install()
from tools import make_calibration
def main():
    stage=Path(tempfile.mkdtemp(dir=w/'unit',prefix='junction-')).resolve()
    assert stage.parent==w/'unit' and r not in stage.parents
    root=stage/'dummy_project'
    inside=root/'artifacts'
    outside=stage/'empty_destination'
    inside.mkdir(parents=True)
    outside.mkdir()
    (root/'out').mkdir()
    a=root/'blocked'
    b=root/'out'/'alternate'
    for source,dest in [(outside,a),(inside,b)]:
        assert stage in source.resolve().parents and stage in dest.resolve().parents and not dest.exists()
        _winapi.CreateJunction(str(source),str(dest))
        assert dest.is_junction() and dest.resolve()==source.resolve()
    outcomes=[]
    with patch.object(make_calibration,'load_registry',side_effect=AssertionError('no sources may be read')) as forbidden:
        for field in ('--out','--report'):
            for alias in (a,b):
                capture=io.StringIO()
                with contextlib.redirect_stderr(capture):
                    try:make_calibration.main([field,str(alias/'dummy.jsonl')],root=root)
                    except SystemExit as e:assert e.code==2
                    else:raise AssertionError('expected error 2')
                assert 'cannot overwrite' in capture.getvalue()
                outcomes.append(dict(option=field,link=alias.name,code=2))
        forbidden.assert_not_called()
    assert not list(inside.iterdir()) and not list(outside.iterdir())
    out=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),results=outcomes,no_source_reads=True,
        targets_still_empty=True,code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),kind='junction only',
        original_symlink_test_passed=False)
    with (stage/'receipt.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=1)
    print(stage.name,out)
if __name__=='__main__':main()
