"""Materialize the already approved synthetic controls with only the new package path and label."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import export48 as e
PINS={'probe47.py':'5014eb48fcce64143d055dd3d3c54309b4d70a6f2748f58bbf54a3589a87562c',
 'test47.py':'320128be953c83bbfa908959aa25b0b25af2756c7c9fe2c7c2fcf8c8e649f7a1',
 'edge47.py':'7ea8837737fbb82571edca6d9501f57536f5eb4a8284196702db42d1a099494f',
 'qstatic47.py':'0c72d33d6ae9ff20cbbe5d4acd2f4d6a1d291413062406d241c300628606a7f6'}
def support():
    src={n:e.pin(e.PREVIOUS/n,h).decode('utf8') for n,h in PINS.items()}
    probe=src['probe47.py']
    assert probe.count("assert PACKAGE=='L47'")==1
    probe=probe.replace("assert PACKAGE=='L47'","assert PACKAGE=='L48'")
    edge=src['edge47.py'].split('def main():')[0]
    assert 'def worker(tag,probe):'in edge and 't.b.write(tmp,'in edge
    edge+="\nif __name__=='__main__':\n    assert len(sys.argv)==2 and sys.argv[1].isalnum()\n    worker(sys.argv[1],'probe48')\n"
    test=src['test47.py']
    cli="from pathlib import Path\nimport sys,subprocess,json,hashlib\nHERE=Path(__file__).resolve().parent\nfrom budget128 import local_env\n"+test[test.index('def run('):test.index('def main():')]
    base=src['qstatic47.py']
    env="import ast,os,sys,hashlib,re,zipfile,math,json,zlib\nfrom pathlib import Path\nimport bundle64 as b\nBASE=b.BASE\n"
    env+=base[base.index('def sha('):base.index('def source_parts(')]
    modules={'probe48.py':probe,'edge48.py':edge,'cli48.py':cli,'envelope48.py':env}
    assert 'qualification/'not in env and 'qpaths'not in env
    for name,source in modules.items():
        assert '\r'not in source
        compile(source,name,'exec',dont_inherit=True)
    return {name:body.encode('utf8')for name,body in modules.items()}
if __name__=='__main__':
    for name,raw in support().items():
        e.write(name,raw)
        print(name,e.sha(raw))
