"""L48 static trust anchors. Adapted from compactexe64.validate. No executable entry point."""
import io,sys,json,stat,zipfile,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fit48 as fit,integrate48,packed48,v26
from fit48 import e,b as pkg,s
from compactexe64 import BUILDER,BUILDER_HASH,ENTRY,ENTRY_HASH
PRODUCT='74940eb4f00d07f28779085bfc262f5d89d7a644a8f818180d014ef3cbf7bf53'
SIZE='5f542edd1075e7eba7844186923e3eb368ccd9ca573c61fd6fec49832c7e3c1e'
def validate(area,expected):
    """Check trust anchors, ZIP structure and metadata, without invoking the builder."""
    pkg.check()
    if pkg.shafile(BUILDER)!=BUILDER_HASH or pkg.shafile(ENTRY)!=ENTRY_HASH:
        raise ValueError('Unexpected builder or entry point')
    e.pin(e.HOME/'compactexe64.py','522139befa7c502c24f74f29d123bacdafd792d38a73ae6a4cb38260d8af080b')
    trust=json.loads(e.pin(HERE/'v26-results/first/complete.json',packed48.CHECK))['control']
    _,before,_,prior=s.baseline()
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
    for name in u.RESOURCES:
        ref='spanver/'+name
        if ref==v26.FILE:
            if original[ref]!=before[ref]:raise ValueError('Wrong source SV26 bytes')
            if pkg.sha(files[ref])!=trust['output']:raise ValueError('Wrong encoded SV26 bytes')
            if v26.transfer(original[ref])!=zlib.decompress(files[ref]):raise ValueError('SV26 serialization')
            if pkg.sha(zlib.decompress(original[ref]))!=v26.RAW:raise ValueError('SV26 source SHA')
            if zlib.compress(zlib.decompress(original[ref]),9)!=original[ref]:raise ValueError('SV26 origin')
            if files[v26.DECODER]!=v26.source(original[v26.DECODER],zlib.decompress(files[ref])):raise ValueError('SV26 decoder')
        elif files.get(ref)!=original[ref]:raise ValueError('Legacy resource changed')
    if rec.get('training_graph'):
        if set(rec['training_graph']['removed'])!=set(u.auditlt64.LT):raise ValueError('Unexpected omissions')
        if any(k in files for k in u.auditlt64.LT):raise ValueError('Incomplete audit')
        combined=dict(files)
        combined.update({k:original[k] for k in u.auditlt64.LT})
        if rec['training_graph']!=u.auditlt64.audit(combined):raise ValueError('Dependency audit changed')
    assert rec['name']==prior['name']=='TECH-XGP-196'
    assert rec['zip_pass'] and rec['demo'] is prior['demo'] is True and len(src)==594584
    full,index=s.audit.files_from(src)
    assert len(full)==len(before)==86 and full.keys()==before.keys()
    assert set(rec['l48']['changed'])==fit.MUTABLE=={k for k in full if full[k]!=before[k]}
    assert len(full)-len(fit.MUTABLE)==78
    assert full[fit.ENTRY]==fit.full_entry(original[fit.ENTRY])
    assert pkg.sha(original[fit.ENTRY])==pkg.wrapper.E2_SOURCE==prior['entry63']
    assert pkg.sha(full[fit.ENTRY])==fit.SHARE
    assert pkg.sha(full[s.CODE])==PRODUCT
    assert pkg.sha(full[s.BRIDGE])==fit.PLUGIN
    assert pkg.sha(full[v26.DECODER])==trust['decoder']
    projection={k:pkg.sha(x)for k,x in full.items()if k.endswith('.py')}
    assert rec['code']==pkg.sha(pkg.json_bytes(projection))
    assert {k:row['method']for k,row in index.items()}=={k:row[0]for k,row in rec['compression'].items()}
    assert all(index[k]['packed']==row[1]for k,row in rec['compression'].items())
    report=json.loads(e.pin(HERE/'estimates/combined/spaces.json',SIZE))
    assert report['total']==len(src)
    for k,v in report['files'].items():
        assert v['source']==index[k]['sha256']and v['bytes']==index[k]['bytes']and v['packed']==index[k]['packed']
    restored=e.original()
    linked,bridge=integrate48.transform(restored['product.py'],restored['plugin64.py'])
    assert fit.spaces48.recover(full[s.CODE],report['lexical'])==linked and full[s.BRIDGE]==bridge
    assert rec['l48']['lexical']=={s.CODE:report['lexical']}
    assert pkg.sha(linked)==fit.RAW_PRODUCT
    uncompressed=restored['product.py'].decode().split(fit.spaces48.PREFIX,1)[1]
    assert full[s.CODE].decode().split(fit.spaces48.PREFIX,1)[1].startswith(uncompressed)
    assert s.caches(full[s.CODE])=={k:full[k]for k in s.audit.CACHES}
    return rec
