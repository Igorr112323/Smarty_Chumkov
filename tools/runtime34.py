"""Create a separate inference directory. Never modify the installed Python."""
from importlib import metadata
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from tools.replay34 import dump, read, REPORT


def main():
    info=read(REPORT/'encoder.json')
    root=Path('out/inference34').resolve()
    reuse='--refresh-package' in sys.argv
    if root.exists() and not reuse:
        raise FileExistsError('Specify an empty build area before staging a new runtime')
    lib=root/'libs'
    model=root/'models'/'rubert-tiny2'
    counts={}
    for name,(version,_) in info['dependencies'].items():
        installed=metadata.distribution(name)
        if installed.version!=version:
            raise ValueError((name,version,installed.version))
        counts[name]=0
        for entry in installed.files:
            if entry.is_absolute() or '..' in entry.parts or '__pycache__' in entry.parts:
                continue
            if entry.suffix.lower() in {'.lib','.a','.pyc','.pdb','.exp','.h','.hpp','.cuh','.cpp','.cu','.obj'}:
                continue
            src=installed.locate_file(entry)
            dst=lib/entry
            if src.is_file():
                if not dst.exists():
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(src,dst)
                if dst.stat().st_size!=src.stat().st_size:
                    raise ValueError(str(entry))
                counts[name]+=dst.stat().st_size
    print('libraries',sum(counts.values()),flush=True)
    model.mkdir(parents=True,exist_ok=reuse)
    for entry in info['asset_manifest']:
        dst=model/entry['name']
        shutil.copyfile(Path('models/rubert-tiny2')/entry['name'],dst)
        assert hashlib.sha256(dst.read_bytes()).hexdigest()==entry['sha256']
    base=Path('out/portable')
    archive=base/json.loads((base/'package.json').read_text('utf-8'))['package']
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)
    # The test process cannot import packages from the active virtual environment.
    env={k:v for k,v in os.environ.items() if k.upper() in
         {'SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','SYSTEMDRIVE','USERPROFILE','LOCALAPPDATA'}}
    env.update(TRANSFORMERS_OFFLINE='1',HF_HUB_OFFLINE='1',TOKENIZERS_PARALLELISM='false',
               HF_HOME=str(root/'hf-cache'),PATH=os.pathsep.join([str(Path(sys.base_prefix)),str(Path(env['SYSTEMROOT'])/'System32'),env['SYSTEMROOT']]))
    result=subprocess.run([sys.executable,'-I','-S','-B','-X','utf8','-c',
        """import sys,os,json
sys.path[:0]=[os.getcwd(),os.path.abspath('libs')]
from spanver.product import verify
print(json.dumps(verify('Рейс отправляется в 19 часов. Цена билета составляет 120 рублей.',
    'Рейс отправляется в 17 часов. Цена билета составляет 120 рублей.',
    backend='model',weights='models/rubert-tiny2')))"""],
        cwd=root,capture_output=True,env=env,timeout=150)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8','replace')[-2600:])
    response=json.loads(result.stdout)
    assert response['spans']==info['samples'][0]['result']['spans']
    total=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    print('ready',total,flush=True)
    dump('runtime.json',dict(python=sys.version,packed_size=archive.stat().st_size,
        runtime_bytes=sum(counts.values()),components=counts,total_including_weights_and_package=total,
        system_python_included=False,isolated=True,smoke=response,parity_on_example=True))


if __name__=='__main__':
    main()
