"""Clean CPU-only delivery size and synthetic inference; no datasets or fit."""
import importlib.metadata as md
import json, os, platform, sys, sysconfig
from pathlib import Path
import torch
from spanver.model_score import verify_model

assert torch.version.cuda is None, 'CUDA-enabled torch is not the requested CPU environment'
installed={d.metadata['Name'].lower():d.version for d in md.distributions() if d.metadata.get('Name')}
assert not any(n.startswith(('nvidia-', 'cupy')) for n in installed), 'GPU libraries in CPU environment'

seen=set()
def tree(root, excluded=()):
    logical=allocated=count=0
    for base,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if d not in excluded and not (Path(base)/d).is_symlink()]
        for name in files:
            p=Path(base)/name
            if p.is_symlink():continue
            st=p.stat(); key=(st.st_dev,st.st_ino)
            if key in seen:continue
            seen.add(key); logical+=st.st_size;allocated+=st.st_blocks*512;count+=1
    return {'logical_bytes':logical,'allocated_bytes':allocated,'files':count}

venv=Path(sys.prefix);site=venv/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'site-packages'
libraries=tree(site);runtime_venv_remainder=tree(venv)
stdlib=Path(sysconfig.get_path('stdlib'));python_stdlib=tree(stdlib,excluded=('site-packages','dist-packages'))
libdir=Path(sysconfig.get_config_var('LIBDIR'));soname=sysconfig.get_config_var('LDLIBRARY');library=libdir/soname
python_shared={'logical_bytes':0,'allocated_bytes':0,'files':0}
if library.exists():
    st=library.stat();key=(st.st_dev,st.st_ino)
    if key not in seen:seen.add(key);python_shared={'logical_bytes':st.st_size,'allocated_bytes':st.st_blocks*512,'files':1}
archive=Path('artifacts/spanver-0.2.0.zip');encoder=Path('/tmp/p37-encoder')
weights=encoder/'pytorch_model.bin'; config_files=[p for p in encoder.iterdir() if p.is_file() and p.name!='pytorch_model.bin']
text='Завод выпускает детали.'; result=verify_model(text,text,str(encoder));assert isinstance(result['spans'],list) and 0<=result['answer_risk']<=1
components={'libraries_including_pip':libraries,'venv_excluding_libraries':runtime_venv_remainder,'base_stdlib_excluding_site_packages':python_stdlib,'base_shared_python_library':python_shared}
subtotal=sum(x['logical_bytes'] for x in components.values())
zip_bytes=archive.stat().st_size;weight_bytes=weights.stat().st_size; config_bytes=sum(p.stat().st_size for p in config_files)
total=subtotal+zip_bytes+weight_bytes+config_bytes
out={'scope':'fresh Linux venv --copies; CPU-only torch; synthetic model verify; no VAL/held','python':platform.python_version(),'platform':platform.platform(),'torch':torch.__version__,'torch_cuda':torch.version.cuda,
     'gpu_named_packages':[], 'python_packages':installed, 'components':components,'venv_total_logical_bytes':libraries['logical_bytes']+runtime_venv_remainder['logical_bytes'],
     'zip_bytes':zip_bytes,'weights_bytes':weight_bytes,'config_tokenizer_bytes':config_bytes,'total_logical_bytes_including_python':total,
     'limit_1500000000_pass':total<=1500000000, 'library_size_vs_500MB_note':'observed CPU venv site-packages including pip/setuptools; not necessarily the only valid deployment',
     'storage_scope':'unique-inode logical file sizes; includes base stdlib excluding external site packages and one base shared libpython; excludes OS runtime libraries, filesystem overhead, caches and user documents',
     'model_smoke':{'backend':'model','synthetic':True,'valid':True,'answer_risk':result['answer_risk']},'VAL_opened':False,'held_opened':False}
Path('out/p37').mkdir(parents=True,exist_ok=True);Path('out/p37/cpu-storage.json').write_text(json.dumps(out,ensure_ascii=True,indent=2)+'\n')
print('::notice title=P37-CPU-Storage::'+json.dumps(out,ensure_ascii=True,separators=(',',':')))
