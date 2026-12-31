"""R52 Windows archive and engine controls. No native build from control/check."""
import argparse,io,json,importlib.util,sys,zipfile,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path.insert(0,str(HOME))
import bundle64 as pkg

PRIOR=pkg.BASE/'work/w63/code/nativebuild63.py'
BUILDER=ROOT/'nativebuild52.py'
BUILDER_HASH='a59697667b0858763c0273808862dc74acd5d3c35fc2cf4e5ec3658bda93492b'
PRIOR_HASH='dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0'
ENTRY=pkg.BASE/'work/repo/tools/exe_entry.py'
ENTRY_HASH='1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37'
CAP=9_000_000

ENTRY63='0d7592e8587bf032b47f17b1ce4da6df03067d9269f3daa6ba0c8214482d0bca'
SV26='96757aaafc24427ddf4e0bcd7f31df40f4b5423c3f0a614000acae93b6718bd0'
DECODER='dd7073cd8068576464ecd389e1a12a7a0467341d0a2b4b731473b7146c962fd8'
PLUGIN='01e84a9c4d82622ee5301c3370786421b6533d3477624d3f7640aa3d849a2e3c'
DEMO='4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5'
def require():
    assert __debug__ and pkg.shafile(ROOT/'plan.md')=='ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762'
    assert pkg.shafile(HOME/'compactexe64.py')=='522139befa7c502c24f74f29d123bacdafd792d38a73ae6a4cb38260d8af080b'
    assert pkg.shafile(PRIOR)==PRIOR_HASH and pkg.shafile(BUILDER)==BUILDER_HASH
    assert pkg.shafile(ENTRY)==ENTRY_HASH
    marker=b"'--paths','.','--collect-data','spanver'"
    inserted=marker+b",'--hidden-import','spanver.plugin64'"
    old=pkg.read(PRIOR)
    new=pkg.read(BUILDER)
    assert len(new)==len(old)+37 and old.count(marker)==new.count(inserted)==1
    assert old.replace(marker,inserted)==new and new.replace(inserted,marker)==old
    return dict(old=PRIOR_HASH,source=BUILDER_HASH,entry=ENTRY_HASH,added=['--hidden-import','spanver.plugin64'])
def current(files,rec,reference):
    mode=rec['link']['mode']
    assert mode in ('L46','L48')
    assert rec['name']==('TECH-'if rec['demo']else '')+('XGP-196'if mode=='L48'else'XGO-5')
    assert rec['entry63']==(ENTRY63 if mode=='L48'else pkg.wrapper.E2_SOURCE)
    if mode=='L46':return
    sys.path.insert(0,str(HOME/'light48'))
    for name,h in [('v26.py','88c6b6b418225f38b871f3db51aa5b6abaf686caba857f59f7d92208fa99564f'),('fit48.py','a52145a20770784f564e1f1965a77b7963bef555c866aee904409e5450a16618')]:
        assert pkg.shafile(HOME/'light48'/name)==h
    import v26,fit48
    assert Path(v26.__file__).parent==Path(fit48.__file__).parent==HOME/'light48'
    assert pkg.sha(reference[v26.FILE])==v26.PACKED=='10f20983c49bc8a6f82cda7101885c7e4ceb4f05002c49cda28c9bcb9f1180bd'
    assert pkg.sha(files[v26.FILE])==SV26 and pkg.sha(files[v26.DECODER])==DECODER
    data=v26.transfer(reference[v26.FILE])
    assert data==pkg.zlib.decompress(files[v26.FILE])
    assert v26.source(reference[v26.DECODER],data)==files[v26.DECODER]
    assert pkg.sha(files['spanver/plugin64.py'])==PLUGIN
    assert fit48.full_entry(reference['spanver/entry63.py'])==files['spanver/entry63.py']
    if rec['demo']:
        assert rec['zip']==DEMO and rec['product']=='74940eb4f00d07f28779085bfc262f5d89d7a644a8f818180d014ef3cbf7bf53'
    else:
        assert rec['release52']['engineering']==DEMO and rec['release52']['generation']=='R52'
def validate(area,expected):
    """Check trust anchors, ZIP structure and metadata, without invoking the builder."""
    pkg.check()
    require()
    if pkg.shafile(BUILDER)!=BUILDER_HASH or pkg.shafile(ENTRY)!=ENTRY_HASH:
        raise ValueError('Unexpected builder or entry point')
    src=pkg.read(area/pkg.PACKED)
    rec=json.loads(pkg.read(area/'receipt.json'))
    if pkg.sha(src)!=expected or rec['zip']!=expected or len(src)!=rec['zip_bytes']:
        raise ValueError('Mismatch with trusted SHA-256')
    if rec['version']!=pkg.VERSION or rec['plans']!=pkg.PINS or not rec['identical_rebuild']:
        raise ValueError('Unverified archive version or build')
    with zipfile.ZipFile(io.BytesIO(src)) as z:
        if (z.testzip() is not None or len(z.namelist())!=rec['count'] or
                len({x.casefold() for x in z.namelist()})!=rec['count']):
            raise ValueError('CRC error or duplicate names')
        files={}
        for member in z.infolist():
            name=member.filename
            if (not name.isascii() or '\\' in name or '..' in name or ':' in name
                or stat.S_ISLNK(member.external_attr>>16) or
                (not name.startswith('spanver/') and name not in ('README.txt','SHA256SUMS.txt'))):
                raise ValueError('Unexpected member')
            files[name]=z.read(name)
    manifest=files.pop('SHA256SUMS.txt')
    if pkg.listing(files)!=manifest or pkg.sha(manifest)!=rec['manifest']:
        raise ValueError('Internal manifest mismatch')
    if rec.get('container') not in ('I','J'):
        raise ValueError('Universal 0.4.1 container required')
    import compact64 as u
    u.check_plan()
    if rec.get('universal_plan')!=u.codec64.PLAN:raise ValueError('Unexpected registration')
    path='spanver/model64.int.z' if rec['container']=='I' else 'spanver/model64.json.z'
    expected_files={'spanver/product.py':rec['product'],path:rec['model_packed'],
                    'spanver/entry63.py':rec['entry63'],'spanver/web.py':rec['web'],
                    'spanver/share_calibration.json':rec['calibration'],**rec['plugin']}
    if any(pkg.sha(files[k])!=d for k,d in expected_files.items()):
        raise ValueError('Product identity mismatch')
    if 'spanver/splits.json' in files or 'spanver/compact63.dat' in files:
        raise ValueError('Excluded resource found')
    raw=pkg.zlib.decompress(files[path])
    if pkg.sha(raw)!=rec['content_sha']:
        raise ValueError('Wrong numerical envelope')
    model=u.forest64._forest64(raw,True)
    if pkg.sha(u.codec64.exact_json(model))!=rec['model_json']:
        raise ValueError('Wrong model order or numeric values')
    if any('spanver/'+k not in files for k in ('ranker_weights.json','model_head.json','plugin64.py')):
        raise ValueError('Required module or resource missing')
    if rec.get('compact_plan')!=u.forest64.PLAN:raise ValueError('Unknown build procedure')
    original=u.initial(u.SOURCE)
    current(files,rec,original)
    for name in u.RESOURCES:
        k='spanver/'+name
        if rec['link']['mode']=='L48' and name=='ranker_weights_v26.zlib':
            if pkg.sha(files[k])!=SV26:raise ValueError('Wrong SV26 v2 carrier')
        elif files.get(k)!=original[k]:raise ValueError('Legacy resource changed')
    if rec.get('training_graph'):
        if set(rec['training_graph']['removed'])!=set(u.auditlt64.LT):raise ValueError('Unexpected omissions')
        if any(k in files for k in u.auditlt64.LT):raise ValueError('Incomplete audit')
        combined=dict(files)
        combined.update({k:original[k] for k in u.auditlt64.LT})
        if rec['training_graph']!=u.auditlt64.audit(combined):raise ValueError('Dependency audit changed')
    return rec

def build(area,expected,destination):
    area=Path(area).resolve(strict=True)
    destination=Path(destination).resolve()
    if destination.exists() or ROOT not in destination.parents or ROOT not in area.parents:raise ValueError('Use a new area under runtime')
    rec=validate(area,expected)
    if rec['demo'] or rec['name']=='MOCK-64':
        raise ValueError('Only a reviewed non-demo plugin may be assembled')
    spec=importlib.util.spec_from_file_location('nativebuild52',BUILDER)
    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    if old.ENTRY_SHA!=ENTRY_HASH:raise ValueError('Unexpected entry point')
    destination.mkdir(parents=True,exist_ok=False)
    pkg.write(destination/'registered.json',pkg.receipt(dict(zip=expected,zip_receipt=pkg.shafile(area/'receipt.json'),
              builder=BUILDER_HASH,entry=ENTRY_HASH,wrapper=pkg.shafile(Path(__file__).resolve()),plans=pkg.PINS)))
    results=[]
    for phase in ('build-1','build-2'):
        exe,proof=old.one(pkg.CP310,area/pkg.PACKED,expected,ENTRY,destination/phase)
        assert pkg.shafile(exe)==proof['sha256'] and proof['zip']==expected and proof['manifest']==rec['manifest']
        results.append(proof)
    p,q=results
    size=p['bytes']
    result=dict(zip=expected,name=rec['name'],version=rec['version'],exe=p['sha256'],exe_bytes=size,exe_limit=CAP,
             second=q['sha256'],second_bytes=q['bytes'],exe_pass=size<=CAP and q['bytes']<=CAP,zip_pass=rec['zip_pass'],
             identical_rebuild=p['sha256']==q['sha256'],python=pkg.shafile(pkg.CP310),versions=p['versions'],
             total_bytes=rec['zip_bytes']+rec['expanded']+size,builds=[
               pkg.shafile(destination/key/'receipt.json') for key in ('build-1','build-2')],
             verified_execution=False)
    if result['identical_rebuild']:
        pkg.write(destination/'spanver-0.4.1.exe',pkg.read(destination/'build-1/dist/spanver.exe'))
    pkg.write(destination/'result.json',pkg.receipt(result))
    return result
