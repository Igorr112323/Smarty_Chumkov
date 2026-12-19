"""Windows authored ZIP CLI probe, two-CPU affinity, bounded registry/service diff.

Never publishes registry values: only hashes, status and counts. Snapshot is
not a filesystem/registry sandbox; ambient runner activity can change results.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

assert sys.platform == 'win32'
ROOT = Path(__file__).resolve().parent.parent

def registry():
    result = {}
    for key in (r'HKCU\Software', r'HKLM\SOFTWARE', r'HKLM\SYSTEM\CurrentControlSet\Services'):
        try:
            p = subprocess.run(['reg','query',key,'/s'],capture_output=True,timeout=120)
            result[key] = {'returncode':p.returncode,'stdout_bytes':len(p.stdout),'sha256':hashlib.sha256(p.stdout).hexdigest()}
        except subprocess.TimeoutExpired:
            result[key] = {'returncode':None,'error':'timeout'}
    return result

def services():
    p = subprocess.run(['sc.exe','query','state=','all'],capture_output=True,text=True,timeout=60,errors='replace')
    names=sorted(line.split(':',1)[1].strip() for line in p.stdout.splitlines() if line.strip().startswith('SERVICE_NAME:'))
    return {'returncode':p.returncode,'service_count':len(names),'names_sha256':hashlib.sha256('\n'.join(names).encode()).hexdigest()}

def set_two_cpu():
    k=ctypes.windll.kernel32
    k.GetCurrentProcess.restype=ctypes.c_void_p
    k.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    handle=k.GetCurrentProcess();mask=ctypes.c_size_t();system=ctypes.c_size_t()
    if not k.GetProcessAffinityMask(handle,ctypes.byref(mask),ctypes.byref(system)): raise OSError('GetProcessAffinityMask failed')
    bits=[1<<i for i in range(ctypes.sizeof(ctypes.c_size_t)*8) if mask.value & (1<<i)]
    if len(bits)<2: raise RuntimeError('runner has fewer than two allowed CPUs')
    if not k.SetProcessAffinityMask(handle,bits[0]|bits[1]): raise OSError('SetProcessAffinityMask failed')
    return mask.value

# Build from this checkout. A historical archive can belong to an earlier pin.
sys.path.insert(0, str(ROOT))
from tools.build_package import build

expected = (ROOT/'package.sha256').read_text(encoding='utf-8').split()[0]
with tempfile.TemporaryDirectory() as staging, tempfile.TemporaryDirectory() as folder:
    archive = build(staging)
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if sha != expected:
        raise ValueError('Newly built package differs from the committed SHA-256')
    before_registry=registry()
    before_services=services()
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError('Package CRC check failed')
        z.extractall(folder)
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')};env['PYTHONDONTWRITEBYTECODE']='1'
    previous_mask=set_two_cpu()
    try:
        sample='Завод выпускает детали.'
        p=subprocess.run([sys.executable,'-B','-m','spanver','verify','--answer',sample,'--document',sample],cwd=folder,env=env,capture_output=True,text=True,encoding='utf-8',timeout=45)
    finally:
        assert ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(),previous_mask)
    try:
        output=json.loads(p.stdout); valid=isinstance(output['spans'],list) and 0<=output['answer_risk']<=1
    except (ValueError,KeyError,TypeError):valid=False
    result={'returncode':p.returncode,'valid':valid,'cpu_affinity_count':2}
after_registry=registry();after_services=services()
reg={key:{'before':before_registry[key], 'after':after_registry[key], 'identical':before_registry[key]==after_registry[key] and before_registry[key]['returncode']==0} for key in before_registry}
service={'before':before_services,'after':after_services,'identical':before_services==after_services and before_services['returncode']==0}
report={'platform':platform.platform(),'python':platform.python_version(),'scope':'extracted ZIP lexical synthetic CLI; two CPU affinity; hashes only for three complete queried registry subtrees, and names-only service snapshot','zip_sha256':sha,'cli':result,'registry':reg,'services':service,'no_changed_hash_in_checked_scope':all(v['identical'] for v in reg.values()) and service['identical'],'notes':'reg query success does not prove accessible subkeys were exhaustive; no process isolation/Windows 10 fixed version; simultaneous runner changes may affect differences; no model, browser, 2M or RAM-limit checks.'}
Path('out/p36-windows').mkdir(parents=True,exist_ok=True)
Path('out/p36-windows/windows-probe.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
if not result['valid'] or result['returncode']!=0: raise SystemExit(1)
