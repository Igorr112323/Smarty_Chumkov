"""Local Windows packaging of the authorized non-demo 0.4.1 artifact only."""
import argparse,io,json,importlib.util,sys,zipfile,stat
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import bundle64 as pkg

BUILDER=pkg.BASE/'work/w63/code/nativebuild63.py'
BUILDER_HASH='dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0'
ENTRY=pkg.BASE/'work/repo/tools/exe_entry.py'
ENTRY_HASH='1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37'
CAP=9_000_000

def validate(area,expected):
    """Check trust anchors, ZIP structure and metadata, without invoking the builder."""
    pkg.check()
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
    if rec.get('container') not in ('C','J'):
        raise ValueError('Universal 0.4.1 container required')
    import speed64 as u
    u.check_plan()
    if rec.get('universal_plan')!=u.codec64.PLAN:raise ValueError('Unexpected registration')
    path='spanver/model64.bin.z' if rec['container']=='C' else 'spanver/model64.json.z'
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
    model=u.codec64._unpack64(raw)
    if pkg.sha(u.codec64.exact_json(model))!=rec['model_json']:
        raise ValueError('Wrong model order or numeric values')
    if any('spanver/'+k not in files for k in ('ranker_weights.json','model_head.json','plugin64.py')):
        raise ValueError('Required module or resource missing')
    if rec['size_plan']!=u.codec64.SIZE_PLAN:raise ValueError('Unexpected size plan')
    original=u.initial(u.SOURCE)
    if rec['speed_plan']!=u.e2.PLAN:raise ValueError('Unexpected speed plan')
    source=original['spanver/entry63.py']
    if rec['link']['mode']=='V1':
        if files['spanver/entry63.py']!=source:raise ValueError('Altered E2')
    else:
        u.e2.generate.cache_clear()
        generated,meta=u.e2.generate(source)
        if generated!=files['spanver/entry63.py'] or pkg.json_bytes(meta)!=pkg.json_bytes(rec['e2_cache']):
            raise ValueError('Wrong verified E2 header')
    rebuilt=u.trim_legacy(original)
    if rec['legacy_json']!=rebuilt or any(original[key]!=files[key] for key in (*u.TRIM,'spanver/ranker_weights_v26.zlib')):
        raise ValueError('Wrong or missing resources')
    return rec

def build(area,expected,destination):
    area=Path(area).resolve(strict=True)
    destination=Path(destination).resolve()
    if destination.exists() or HOME not in destination.parents:raise ValueError('Use a new area under runtime')
    rec=validate(area,expected)
    if rec['demo'] or rec['name']=='MOCK-64':
        raise ValueError('Only a reviewed non-demo plugin may be assembled')
    spec=importlib.util.spec_from_file_location('nativebuild63',BUILDER)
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
def main():
    usage=pkg.task_limits()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive-dir',type=Path,required=True)
    p.add_argument('--sha256',required=True,help='Trusted expected SHA-256, separate from the package')
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',action='store_true',help='Read the ZIP and its receipt only')
    mode.add_argument('--build',type=Path,help='New local directory for two independent build trees')
    args=p.parse_args()
    if args.preflight:
        rec=validate(args.archive_dir.resolve(strict=True),args.sha256)
        print('Archive preflight',rec['name'],rec['zip'],rec['zip_bytes'],'demo',rec['demo'],'no EXE built',usage())
        return 0
    res=build(args.archive_dir,args.sha256,args.build)
    print(json.dumps(res,ensure_ascii=False,indent=2),usage())
    return 0 if res['identical_rebuild'] and res['zip_pass'] and res['exe_pass'] else 3
if __name__=='__main__':raise SystemExit(main())
