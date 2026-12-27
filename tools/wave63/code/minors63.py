"""Independent portability check on public, pinned Windows runtimes with synthetic pairs only."""
import json,os,hashlib,sys,zipfile,stat,datetime,subprocess,shutil
from pathlib import Path
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
ROOT=Path(os.environ['WORK63']).resolve()
KIT=Path(os.environ['KIT63']).resolve()
SRC=ROOT.parents[1]/'resources/minor-python'
SET=ROOT/'publication/minors'
OP=ROOT/'function/operations'
out=ROOT.parent/'minors63-01'
REG='93cd38b6f610011de63358e5d99d522cc9978bcc1b66b8c507a9c911837fe0dd'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(json.dumps(d,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()+b'\n')
def inspect():
    assert __debug__ and sys.version_info[:3]==(3,12,14)
    assert all(a.drive.upper()=='F:' for a in (out,ROOT,KIT,SRC,Path(os.environ['TEMP'])))
    assert out.resolve().parent==ROOT.parent and sha(SET/'registration.json')==REG
    reg=read(SET/'registration.json')
    assert reg['plan']==sha(SET/'plan.md')
    assert reg['configuration']==sha(ROOT/'frozen.json')==sha(KIT/'evidence/frozen.json')
    assert reg['operations']==sha(ROOT/'plans/operations/plan.md')
    for n,h in reg['scripts'].items():assert sha(C/n)==h
    for n,h in reg['published'].items():assert sha(OP/n)==h
    for item in reg['archive']:
        n=item['python']
        f=SRC/('catalog-'+n+'.json')
        assert sha(f)==item['catalog']
        d=read(f)
        assert d['authors']=='Python Software Foundation' and d['version']==n and d['size']==item['size']
        assert d['archive']==f'https://api.nuget.org/v3-flatcontainer/python/{n}/python.{n}.nupkg'
        a=SRC/item['filename']
        assert a.stat().st_size==item['size'] and sha(a)==item['sha256']
        assert hashlib.sha512(a.read_bytes()).hexdigest()==d['sha512']==item['sha512']
    return reg
def unpack(arc,where):
    assert not where.exists()
    where.mkdir()
    files={}
    seen=set()
    with zipfile.ZipFile(arc) as z:
        assert not z.testzip() and '.signature.p7s' in z.namelist()
        assert sum(i.file_size for i in z.infolist())<90_000_000
        for record in z.infolist():
            key=record.filename
            if not key.startswith('tools/') or record.is_dir():continue
            name=where/key
            assert where in name.resolve().parents and not name.exists()
            assert not stat.S_ISLNK(record.external_attr>>16)
            assert not any(k in key for k in ('\\',':','\0'))
            assert not any(k in key.split('/') for k in ('','.','..'))
            assert key.casefold() not in seen
            seen.add(key.casefold())
            z.extract(record,where)
            files[key]=sha(name)
    return files
def stage():
    reg=inspect()
    assert not out.exists()
    out.mkdir()
    use={}
    for item in reg['archive']:
        n=item['python']
        area=out/n
        files=unpack(SRC/item['filename'],area)
        binary=area/'tools/python.exe'
        assert files['tools/python.exe']==sha(binary)
        probe="import sys,struct;print(sys.version.split()[0],struct.calcsize('P')*8,sys.flags.no_site,sys.flags.isolated,sys.dont_write_bytecode)"
        args=[str(binary),'-I','-B','-S','-X','utf8','-c',probe]
        status=subprocess.run(args,cwd=area,capture_output=True,timeout=50,creationflags=subprocess.CREATE_NO_WINDOW)
        result=status.stdout.decode('utf8','replace').strip()
        assert status.returncode==0 and result==n+' 64 1 1 True',(n,status.returncode,result,status.stderr[:150])
        write(area/'runtime-files.json',files)
        use[n]=dict(archive=sha(SRC/item['filename']),cli=files['tools/python.exe'],files=len(files),
            checksums=sha(area/'runtime-files.json'),binary_size=binary.stat().st_size,output=result)
        print('Prepared',n,len(files),result,flush=True)
    write(out/'prepared.json',dict(utc=now(),registration=REG,versions=use,script=sha(Path(__file__))))
def finish(name,basedir,record):
    path=basedir/(name+'.json')
    assert not path.exists()
    write(path,dict(record,utc=now(),began=sha(basedir/(name+'-begin.json'))))
    return sha(path)
def run():
    reg=inspect()
    prepared=read(out/'prepared.json')
    assert prepared['registration']==REG and prepared['script']==sha(Path(__file__))
    from service63 import try_one,command,clean_extra,stamp
    from portable63 import checkzip
    info=read(OP/'identity.json')
    files=[('validation',KIT/'measured/Q-18651.zip',info['original']),('runtime',KIT/'runtime/spanver-0.4.0.zip',info['zip'])]
    entered={}
    for item in reg['archive']:
        n=item['python']
        area=out/n
        control=prepared['versions'][n]
        assert sha(area/'runtime-files.json')==control['checksums']
        for key,value in read(area/'runtime-files.json').items():assert sha(area/key)==value
        py=area/'tools/python.exe'
        assert sha(py)==control['cli']
        zresults={}
        for a,archive,h in files:
            assert sha(archive)==h
            marker=dict(utc=now(),python=n,exe=sha(py),zip=h,driver=sha(Path(__file__)),registration=REG,mode=a)
            write(area/(a+'-begin.json'),marker)
            cmd=[str(py),'-I','-B','-S','-X','utf8',str(C/'portable63.py'),str(archive),h,str(area/a)]
            try:
                proc=subprocess.run(cmd,env=clean_extra(area),cwd=area,capture_output=True,timeout=300,
                          creationflags=subprocess.CREATE_NO_WINDOW)
                if proc.returncode:
                    write(area/(a+'-error.json'),dict(code=proc.returncode,tail=proc.stderr.decode('utf8','replace')[-600:]))
                    raise RuntimeError('portable '+str(proc.returncode))
                checks=json.loads(proc.stdout)
                assert checks['python']==n and checks['zip']==h
                prior=read(OP/'portability'/a/'done.json')['versions'][0]
                cmp={k:v==prior[k] for k,v in checks.items() if k!='python'}
                answer=dict(success=True,test=checks,equal=cmp)
            except Exception as e:
                answer=dict(success=False,reason=type(e).__name__,description=str(e)[:180])
            zresults[a]=finish(a,area,answer)
            print(n,a,answer['success'],[k for k,v in answer.get('equal',{}).items() if not v],now(),flush=True)
        assert (a,h)==('runtime',info['zip'])
        write(area/'service-begin.json',dict(utc=now(),python=n,exe=sha(py),zip=h,driver=sha(Path(__file__)),
             registration=REG,mode='service'))
        try:
            folder=area/'local'
            folder.mkdir()
            checkzip(archive,h,folder)
            stamp(folder)
            entry=command(folder,'zip310')
            entry[0]=str(py)
            outcome=try_one(entry,area/'http-cli','0.4.0','Q-18651',True)
            orig=read(OP/'service/zip310.json')
            equals={unit:{k:v==orig[unit][k] for k,v in outcome[unit].items() if k not in ('calls','memory')} for unit in ('cli','http')}
            record=dict(success=True,results=outcome,equal=equals)
        except Exception as e:
            record=dict(success=False,reason=type(e).__name__,description=str(e)[:200])
        zresults['service']=finish('service',area,record)
        print(n,'CLI/HTTP',record['success'],record.get('reason',''),now(),flush=True)
        entered[n]=zresults
    write(out/'complete.json',dict(utc=now(),script=sha(Path(__file__)),prepared=sha(out/'prepared.json'),
          results=entered,version='0.4.0',data='synthetic',quality_evaluation=False))
    print('Recorded',sha(out/'complete.json'),flush=True)
if __name__=='__main__':
    for cmd in sys.argv[1:]:{'prepare':stage,'run':run}[cmd]()
