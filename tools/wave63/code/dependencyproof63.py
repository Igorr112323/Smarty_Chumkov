"""Verify synthetic compact input-read events, matching them to portable results and published source."""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import filehash,read,sat,ensure,listed,csvbytes,WEB,CAL
REG='6ad962b7cd5dc7cc732b2623ceee150793d139a816c86817c10f26f6e9c83041'
DONE='91b40f21bba9f4600175b76379790df78fff2887995a86038c25ddec4af1349d'
def dependencies(ev,src,base,controls):
    d=ev/'dependencies'
    r=ensure(d/'registration.json',REG)
    end=ensure(d/'done.json',DONE)
    b=ensure(d/'begin.json',end['begin'])
    assert r['plan']==filehash(d/'plan.md')
    assert r['suite']==filehash(base/'tools/portable63.py') and r['calibration']==CAL
    assert r['reference']==filehash(ev/'audit/annotation.json') and r['versions']==filehash(ev/'audit/environmentF.json')
    assert r['controls']==filehash(base/'tables/portability.csv')
    assert end['registration']==b['registration']==REG and b['program']==filehash(src/'code/compactdeps63.py')
    expected=read(ev/'audit/environmentF.json')
    assert b['interpreters']=={'3.10.11':expected['python310_exe'],'3.12.14':expected['python312_exe']}
    assert set(end['metadata'])=={'validation','runtime'} and len(end['rows'])==4
    root=base/'source/compact'
    for label,metadata in end['metadata'].items():
        assert len(metadata)==77 and metadata['spanver/web.py']==WEB
        assert {x:y for x,y in metadata.items() if not x.endswith('.py')}=={
          'spanver/compact63.dat':r['model'],'spanver/share_calibration.json':CAL}
        for n,value in metadata.items():
            if label=='validation' and n in ('spanver/product.py','spanver/entry63.py'):n='reference/'+Path(n).name
            assert filehash(listed(root,n))==value
    rows=[]
    for group,id in sorted(end['rows'].items()):
        result=ensure(listed(d,group+'.json'),id)
        info=result['observation']
        py=info['python'];label=result['role']
        assert group==label+'-'+py and py in b['interpreters']
        path='runtime/spanver-0.4.0.zip' if label=='runtime' else 'measured/Q-18651.zip'
        old,=[x for x in controls if x['assembly']==label and x['python']==py]
        assert r['archive'][path]==filehash(base/path)==old['zip']
        assert result['same']==dict(coord=True,full=True,features=True)
        assert info['modules']==['spanver.entry63','spanver.locate','spanver.module','spanver.product','spanver.types']
        assert info['program']==b['program'] and result['begin']==end['begin']
        assert info['calls']==dict(verify=274,iter_tokens=137,_load=1)
        assert info['used']=={'spanver/compact63.dat':1,'spanver/share_calibration.json':1}
        assert not info['forbidden'] and info['pairs']==137 and info['tokens']==16347
        assert info['functions']['spanver.module.stem']==7695 and info['functions']['spanver.module.predict_type']==88
        for key in ['full','coord','features','spans','tokens']:assert str(info[key])==str(old[key])
        sat([r['utc'],b['utc'],result['utc'],end['utc']])
        rows.append(dict(archive=label,python=py,zip=old['zip'],synthetic=info['pairs'],verify_calls=274,token_calls=137,
               tokens=info['tokens'],spans=info['spans'],module_files=75,parameters=2,model_reads=1,calibration_reads=1,
               module_score_calls=info['functions'].get('spanver.module.score',0),old_weight_hits=len(info['forbidden']),
               outputs_match=True,spans_match=True,features_match=True,source='dependencies/'+group+'.json'))
    return rows
def install():
    from collect63 import w,k,ev,copy,put
    import csv,io
    rep=w.parent/'deps63-01'
    d=ev/'dependencies'
    for n in ('plan.md','registration.json'):copy(w/'publication/dependencies'/n,d/n)
    for n in ('begin.json','done.json',*(name+'.json' for name in ensure(rep/'done.json',DONE)['rows'])):copy(rep/n,d/n)
    t=list(csv.DictReader(io.StringIO((k/'tables/portability.csv').read_text('utf-8-sig'))))
    rows=dependencies(ev,w,k,t)
    put(k/'tables/compact-inputs.csv',csvbytes(rows))
    copy(w/'code/dependencyproof63.py',k/'tools/dependencyproof63.py')
    print('Synthetic active parameters',len(rows))
if __name__=='__main__':
    assert __debug__
    install()
