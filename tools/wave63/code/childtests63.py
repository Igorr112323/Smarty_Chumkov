"""Normalize only CPython Windows subprocess audit arguments. Keep the guard and its checks."""
import sys,os,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import units63
from units63 import GUARD,ROOT,W
sys.path[:0]=[str(GUARD),str(ROOT/'tools/wave62')]
import regress62,unit_data_guard
old=unit_data_guard._check_python_child
def normalize(executable,arguments,cwd,env):
    if isinstance(arguments,str):
        command=regress62.windows_argv(arguments)
        if executable is not None and Path(os.fsdecode(executable)).resolve()!=Path(command[0]).resolve():
            raise PermissionError('command mismatch')
        executable=command[0]
        arguments=command
    return old(executable,arguments,cwd,env)
def verify():
    assert os.name=='nt' and __debug__ and sys.argv[1:]==['children']
    assert not unit_data_guard._INSTALLED
    # Both conftest.py and the wave62 win32 adapter use the same unmodified
    # open restriction. In the conftest.py hook Popen has (None, str) on
    # Windows. Convert to argv under exactly the same round-trip checks.
    unit_data_guard._check_python_child=normalize
    unit_data_guard.install()
    env={'PYTHONPATH':str(GUARD)+os.pathsep+str(ROOT)}
    flags=['-I','-E','-S','-X']
    for flag in flags:
        try:normalize(None,subprocess.list2cmdline([sys.executable,flag,'-c','pass']),ROOT,env)
        except PermissionError:pass
        else:raise AssertionError('unexpected acceptance of '+flag)
    for target in (ROOT/'artifacts/index',ROOT/'Dataset/example',ROOT/'out/check.jsonl'):
        assert unit_data_guard.forbidden_path(target)
    try:normalize(None,subprocess.list2cmdline([sys.executable,'-m','spanver']),ROOT,{})
    except PermissionError:pass
    else:raise AssertionError('missing guard not rejected')
    normalize(None,subprocess.list2cmdline([sys.executable,'-m','spanver']),ROOT,env)
    print('Windows argv normalization checked on four denied options, unguarded child and three blocked paths.',
          units63.sha(Path(__file__)),flush=True)
    return units63.main()
if __name__=='__main__':raise SystemExit(verify())
