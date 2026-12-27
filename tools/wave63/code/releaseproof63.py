"""Cross-version checks for engineering and binary delivery, sourced exclusively from aggregate receipts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from timecheck63 import *
def parity(ev,source,base):
    d=ev/'function'
    data=read(d/'runtime.json')
    proof=ensure(d/'engineering/equivalence.json',data['confirmed'])
    name=data['name']
    cases=ev/'engineering/checked-parity'/name
    assert filehash(source/'code/equivalence63.py')==proof['compare']
    assert filehash(source/'code/eqworker63.py')==proof['worker']
    table=[]
    for group in ('generated','train'):
        folder=cases/group
        total=([130,33058] if group=='generated' else [2755,104180])
        main=None
        for arm in ('E1','E2'):
            pin=proof['arms'][arm]['pins'][group]
            assert pin['count']==total
            h=ensure(folder/('agreement-'+arm+'.json'),pin['proof'])
            assert h['procedure']==proof['compare'] and h['program']==proof['worker']
            assert h['same']==pin['all_same'] and len(h['checks'])==4
            assert set(h['versions'])=={'base',arm}
            for v in h['versions']:
                for py in PY:
                    record=h['checks'][py+'-'+v]
                    row=ensure(folder/(v+'-'+py+'.json'),record['receipt'])
                    assert row['name']==name and row['python']==py and row['version']==v and row['kind']==group
                    assert row['archive']==proof['packages'][v]==record['archive']
                    assert len(row['arms'])==(21 if group=='train' else 1)
                    norm={k:{a:b for a,b in fields.items() if a!='ns'} for k,fields in row['arms'].items()}
                    assert [sum(block[q] for block in norm.values()) for q in ('calls','tokens')]==total
                    if main is None:main=norm
                    assert (main==norm)==record['identical']
                    if arm=='E2' and v=='base':continue
                    for k,result in norm.items():
                        table.append(dict(input=group,engine=v,python=py,scope=k,archive=row['archive'],identical=record['identical'],
                            tokens=result['tokens'],calls=result['calls'],predictions=result['spans'],model=result['model'],
                            fields=result['all_fields'],coords=result['coordinates'],token_binary=result['tokens_binary'],
                            token_json=result['tokens_json']))
    assert len(table)==132
    return table
def release(ev,source,base):
    op=ev/'function/operations'
    info=check_published(ev,source,base/'runtime')
    assert not info['auth_for_protected_evaluation'] and not info['ci_run']
    start=ensure(op/'native/start.json',info['source'])
    a=ensure(op/'native/first/receipt.json',info['first'])
    b=ensure(op/'native/second/receipt.json',info['second'])
    prior=read(op/'unpacked030.json'); rebuild=read(op/'paired030.json')
    current=read(op/'unpacked040.json')
    assert start['entry']==filehash(base/'tools/exe_entry.py')
    assert start['builder']==filehash(source/'code/nativebuild63.py')
    assert start['zip']==info['zip'] and info['exe']==a['sha256'] and info['second_sha']==b['sha256']
    assert info['identical']==(a['sha256']==b['sha256'])==current['equal']
    assert current['left']['file_sha256']==a['sha256'] and current['right']['file_sha256']==b['sha256']
    assert rebuild['equal'] and not prior['equal']
    assert all(x['program']==filehash(source/'code/inventory63.py') for x in (current,prior,rebuild))
    aux=ensure(ev/'optional/runtime.json',info['optional'])
    assert info['base_all_bytes']==info['expanded']+info['zip_bytes']+info['exe_bytes']
    assert info['plus_optional']==info['base_all_bytes']+aux['deployed_bytes']+aux['model_bytes']
    rows=[]
    for key,label,cut,status in (('zip_bytes','Python ZIP',600000,'zip_pass'),('exe_bytes','Windows EXE',9000000,'exe_pass'),
            ('base_all_bytes','ZIP + expanded + EXE',100000000,'base_pass'),('plus_optional','also runtime libraries and model',1500000000,'full_pass')):
        amount=info[key]
        assert info[status]==(amount<=cut)
        rows.append(dict(contents=label,bytes=amount,limit_bytes=cut,spare_bytes=cut-amount,passed=info[status]))
    return rows

