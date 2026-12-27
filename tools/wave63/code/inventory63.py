"""Inventory of known local PyInstaller builds, for byte comparison only."""
from pathlib import Path
import sys,json,datetime,os,hashlib,zipfile,io
from PyInstaller.archive.readers import CArchiveReader
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(p):return digest(p.read_bytes())
def stats(data):return [len(data),digest(data)]
def composition(p,expected):
    assert sha(p)==expected
    archive=CArchiveReader(str(p))
    names=sorted(archive.toc)
    items={}
    expanded={}
    pyz={}
    for name in names:
        buf=archive.extract(name)
        items[name]=stats(buf)
        if name.endswith('base_library.zip'):
            with zipfile.ZipFile(io.BytesIO(buf),'r') as base:
                expanded={k:stats(base.read(k)) for k in base.namelist()}
        if name.endswith('.pyz'):
            library=archive.open_embedded_archive(name)
            for k in library.toc:
                v=library.extract(k,raw=True)
                pyz[k]=stats(v or b'')
    with p.open('rb') as f:
        stub=f.read(archive._start_offset)
    return dict(file_sha256=expected,bytes=p.stat().st_size,launcher=stats(stub),
        carchive=items,base_library=expanded,pyz=pyz,options=archive.options)
def report(dst,a,ha,b,hb):
    aa=composition(a,ha)
    bb=composition(b,hb)
    eq={}
    for k in ('carchive','base_library','pyz'):
        A=aa[k]
        B=bb[k]
        eq[k]=dict(a=len(A),b=len(B),removed=sorted(A.keys()-B.keys()),added=sorted(B.keys()-A.keys()),
            different=sorted(n for n in A.keys()&B.keys() if A[n]!=B[n]))
    rec=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),program=sha(Path(__file__)),
          left=aa,right=bb,equal=ha==hb,differences=eq)
    if dst.is_file():
        existing=json.loads(dst.read_bytes())
        assert rec==dict(existing,utc=rec['utc'])
    else:
        with dst.open('x',encoding='utf8',newline='\n') as f:json.dump(rec,f,sort_keys=True,ensure_ascii=False,indent=1)
    print('binary sizes',aa['bytes'],bb['bytes'],'launcher equal',aa['launcher']==bb['launcher'],'options equal',aa['options']==bb['options'])
    for k,m in eq.items():
        print(k,m['a'],m['b'],'removed',len(m['removed']),'added',len(m['added']),'different',len(m['different']),m['different'][:14])
def prior():
    project=Path(os.environ['WORK63'])
    op=project/'function/operations'
    old=Path(os.environ['COPYFROM63'])/'outputs/spanver-0.3.0.exe'
    data=json.loads((op/'rebuild030.json').read_bytes())
    assert data['prior']=='2920b7197417929f2560168a70ac46aa2c7c4c8811fec8a1be23c4a710eb3207'
    report(op/'unpacked030.json',old,data['prior'],op/'build030-c/dist/spanver.exe',data['fresh_sha'])
if __name__=='__main__':
    if sys.argv[1:]==['prior']:prior()
    elif sys.argv[1:]==['final']:
        op=Path(os.environ['WORK63'])/'function/operations'
        data=json.loads((op/'identity.json').read_bytes())
        report(op/'unpacked040.json',op/'native/first/dist/spanver.exe',data['exe'],op/'native/second/dist/spanver.exe',data['second_sha'])
    else:raise SystemExit('Choose prior or final')
