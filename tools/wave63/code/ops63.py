"""Paths and identities for engineering qualification. Use only frozen artifacts."""
from funcbase63 import *
import shutil
OPS='2e33756150b8e11bbd89878caf7b5d2c54e4be3d5af9f8f6d6bc95c42cd210b6'
OP=FUNCTION/'operations'
NATIVE=OP/'native'
ENTRY=ROOT/'tools/exe_entry.py'
PUBLISH=OP/'identity.json'
EXE=NATIVE/'spanver-0.4.0.exe'
ENTRY_SHA='1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37'
OLD_EXE='2920b7197417929f2560168a70ac46aa2c7c4c8811fec8a1be23c4a710eb3207'
def start_ops(name):
    proof,info,archive,folder=start_proof(name)
    assert plan('operations')==OPS
    assert sha(ENTRY)==ENTRY_SHA
    assert sha(Path(os.environ['PY10']))==read(RUN/'audit/environmentF.json')['python310_exe']
    assert sha(Path(sys.executable))==read(RUN/'audit/environmentF.json')['python312_exe']
    proof.update(operations=OPS,env=sha(RUN/'audit/environmentF.json'),job=sha(CODE/'job63.py'),
                 ops=sha(CODE/'ops63.py'),hardware=sha(RUN/'audit/hardware.json'))
    return proof,info,archive,folder
def new_marker(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:
        f.write(jbytes(obj))
        f.flush()
        os.fsync(f.fileno())
    return sha(p)
def clean_extra(base):
    env=env_clean()
    env.update(TMP=str(base),TEMP=str(base),TMPDIR=str(base),PYTHONUTF8='1',PYTHONNOUSERSITE='1',
               PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',PYTHONIOENCODING='utf-8',
               HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',USE_TF='0',USE_FLAX='0',HF_HUB_DISABLE_TELEMETRY='1',
               TOKENIZERS_PARALLELISM='false',USE_TORCH='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    for k in ('HF_HOME','XDG_CACHE_HOME','MPLCONFIGDIR','APPDATA','LOCALAPPDATA','TORCH_HOME',
              'TORCHINDUCTOR_CACHE_DIR','HF_DATASETS_CACHE','NUMBA_CACHE_DIR'):
        env[k]=os.environ.get(k,str(base/k))
        if Path(env[k]).drive.lower()!=RUN.drive.lower():env[k]=str(base/k)
    return env
def machine():
    h=read(RUN/'audit/hardware.json')
    assert h['threads']==os.cpu_count()
    return dict(hardware=h,free_at_check=shutil.disk_usage(RUN).free)
def identity(label):
    proof,info,archive,folder=start_ops(label)
    published=read(PUBLISH)
    assert published['operations']==OPS and published['runtime']==sha(RELEASE)
    assert published['model']==info['model'] and published['zip']==sha(archive)
    if published['exe']:
        assert sha(EXE)==published['exe'] and EXE.stat().st_size==published['exe_bytes']
    proof.update(native_freeze=sha(PUBLISH),binary=published['exe'])
    return proof,info,archive,folder
def deploy_optional():
    import opt363
    assert plan('optional')==opt363.CONF
    inputs=(Path(os.environ['BDEPS63'])/'runtime',Path(os.environ['BERT63']),read(opt363.REF/'runtime.json'))
    hashes=opt363.REF/'files.json'
    assert sha(hashes)==inputs[-1]['files']
    for mode,basedir in zip(('runtime','model'),inputs):
        items=read(hashes)[mode]
        assert items
        for name,(size,checksum) in items.items():
            entry=basedir/name
            assert entry.stat().st_size==size and sha(entry)==checksum
    return inputs
