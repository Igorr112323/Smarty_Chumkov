"""Engineering reconstruction only. No release or archive written."""
import sys,json,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from tables66 import origin,sha
from stage66b import apply
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo

def manifest(files):
    return ''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items()) if k!='SHA256SUMS.txt').encode()
def size(files,level):
    b=BytesIO()
    with ZipFile(b,'w',compression=ZIP_DEFLATED,compresslevel=level) as z:
        for k,v in sorted(files.items()):
            z.writestr(ZipInfo(k),v,compress_type=ZIP_DEFLATED,compresslevel=level)
    return b.tell()

def main():
    source=origin()
    assert source['SHA256SUMS.txt']==manifest(source)
    original={k:v for k,v in source.items() if k.startswith('spanver/')}
    result=apply(original)
    assert result is not original and all(source[k]==v for k,v in original.items())
    assert result.keys()==original.keys()
    final={**source,**result}
    final['SHA256SUMS.txt']=manifest(final)
    delta={k:[sha(v),sha(final[k])]for k,v in source.items()if final[k]!=v}
    assert not any(k in delta for k in ['spanver/'+v+'.py' for v in ('web','api','cli','module','__init__','__main__','locate','types','product','rule53')])
    report={'changed':delta,'sizes':{str(level):[size(source,level),size(final,level)]for level in (6,9)}}
    print(report['sizes'])
    assert max(new-old for old,new in report['sizes'].values())<=14100
    dst=HERE/'candidate'
    dst.mkdir()
    for k,v in final.items():
        d=dst/k
        d.parent.mkdir(parents=True,exist_ok=True)
        with d.open('xb')as fp:fp.write(v)
    with (HERE/'build.json').open('x',encoding='utf8')as fp:json.dump(report,fp,indent=2)

if __name__=='__main__':main()