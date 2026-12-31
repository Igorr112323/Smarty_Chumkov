"""L29-C. Apply the preregistered relocation to a reproducible L29 B payload."""
import ast,json,sys,textwrap
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build as g
from build import b,a,l,earlier,audit,exe,BRIDGE,CODE,SUMS,EDITABLE
PLAN='71ee66af97dfc4658110c1205b70920c5365db1756a5fa03fd1432d4416f4f76'
B=HERE/'one/L29/plugin/XU-4843/L29/standard'
ORIGIN='f78d12bb93acc3f95675fe0413cd42efb91b288ead691792648dbd5f6c4393f8'
ALT='plugin-both'
def relocation(product,bridge):
    s=product.decode('utf8')
    adapter=bridge.decode('utf8')
    start='        @lru_cache(maxsize=1)\n        def _xu64():\n'
    segment=a.section(s,start,'        def _select64(')
    assert segment==textwrap.indent(a.pieces(b.read(a.XU/'xu64.py').decode('utf8')),'        ')
    body=textwrap.dedent(segment[len(start):])
    args='_bindings64,_mean,_longest,_round,_logit,HEDGE,EXACT,REF,DISCOURSE,clean_document'
    stub=start+'            from .plugin64 import _xu_factory64\n            return _xu_factory64('+args+')\n\n'
    s=a.one(s,segment,stub)
    appended=('\ndef _xu_factory64('+args+'):\n'
              '    import math\n'
              '    from types import SimpleNamespace as _rt64_NS\n'+textwrap.indent(body,'    '))
    assert ast.dump(ast.Module(body=ast.parse(appended).body[0].body[2:],type_ignores=[]))==ast.dump(ast.parse(body))
    adapter+=appended
    compile(s,CODE,'exec',dont_inherit=True,optimize=0)
    compile(adapter,BRIDGE,'exec',dont_inherit=True,optimize=0)
    return s.encode(),adapter.encode()
def repackage(raw,meta):
    assert meta['l29']['placement']=='plugin'
    before,previous=l.original(raw)
    code,plugin=relocation(before[CODE],before[BRIDGE])
    files={k:v for k,v in before.items() if k!=SUMS}
    files.update({CODE:code,BRIDGE:plugin,**g.caches(code)})
    graph=g.auditlt64.audit({**files,**{k:b.read(b.SOURCE/k) for k in g.auditlt64.LT}})
    assert graph['isolated'] and graph['removed']==meta['training_graph']['removed']
    cache={b.sha(v):previous[k] for k,v in files.items() if v==before[k]}
    standard,allfiles,choices=g.standard_zip(files,cache)
    changed={n for n in allfiles if allfiles[n]!=before[n]}
    assert changed=={BRIDGE,CODE,SUMS,*audit.CACHES}
    data,streams=l.original(standard)
    targets=sorted(k for k in changed if streams[k][1]==8 and len(data[k])>=1500)
    final,delta=l.optimized(data,streams,targets,pack=g.encode)
    assert len(standard)-len(final)==delta['gain']
    finalfiles,index=audit.files_from(final)
    assert finalfiles==allfiles and len(index)==86
    compression={k:meta['compression'][k] if k not in changed else
          delta['choices'][k] if delta['choices'][k][2]==-1 else choices[k] for k in sorted(allfiles)}
    assert all(compression[k][:2]==[idx['method'],idx['packed']] for k,idx in index.items())
    signature={k:b.sha(v) for k,v in finalfiles.items() if k.endswith('.py')}
    note=dict(meta['l29'],placement=ALT,location_plan=PLAN,location_program=b.shafile(Path(__file__)),
         changed_from_B=sorted(changed),layout_B=b.sha(raw),location_trials=delta['records'],location_size=len(standard))
    rec=dict(meta,product=b.sha(code),code=b.sha(b.json_bytes(signature)),plugin={BRIDGE:b.sha(plugin)},
          zip=b.sha(final),zip_bytes=len(final),zip_pass=len(final)<=b.CAP,manifest=b.sha(finalfiles[SUMS]),
          expanded=sum(map(len,finalfiles.values())),training_graph=graph,compression=compression,
          attempts=meta['attempts']+[dict(meta['attempts'][-1],bytes=len(final))],l29=note)
    assert 'identical_rebuild' not in rec
    return final,rec
def once():
    assert b.shafile(HERE/'plan-c.md')==PLAN
    assert b.shafile(HERE/'build.py')=='3108440c944c57e3c75f33f404a17df3c47b692d84b329900228e81cbfa0f023'
    raw,meta=g.once('L29','plugin')
    assert b.sha(raw)==ORIGIN and raw==b.read(B/b.PACKED)
    assert json.loads(b.receipt(dict(meta,identical_rebuild=True)))==exe.validate(B,ORIGIN)
    return repackage(raw,meta)
def main():
    usage=g.task_limits()
    assert len(sys.argv)==2 and sys.argv[1].isalnum()
    out=HERE/sys.argv[1]/'L29'
    assert not out.exists()
    raw,meta=once()
    other,proof=once()
    assert raw==other and meta==proof
    meta['identical_rebuild']=True
    folder=out/ALT/'XU-4843/L29/standard'
    index=earlier.emit(folder,raw,meta)
    info=dict(path=folder.relative_to(HERE).as_posix(),sha256=meta['zip'],bytes=len(raw),
         headroom=b.CAP-len(raw),overrun=max(0,len(raw)-b.CAP),mode='L29',placement=ALT,placement_origin='plan-c.md',
         product=meta['product'],plugin=meta['plugin'][BRIDGE],model=meta['model_json'],packed=meta['model_packed'],
         theta=meta['theta'],count=len(index),changed=meta['l29']['changed'],manifest=meta['manifest'],
         receipt=b.shafile(folder/'receipt.json'),checked=True,deterministic=True,exe_preflight=True)
    b.write(out/ALT/'size.json',b.receipt(info))
    print('L29',ALT,len(raw),info['headroom'],meta['zip'],flush=True)
    if meta['zip_pass']:
        outcome=audit.windows(folder,meta['zip'],out/ALT,'L29')
        assert outcome['success'] and outcome['files_ok']==86
        info['shell']=outcome
        b.write(out/'selected.json',b.receipt(info))
    assert g.recover('L29',out/'recovered')==g.SOURCE['L29'][1]
    print('verified',meta['zip_pass'],usage(),flush=True)
if __name__=='__main__':main()
