"""Recompute the three fixed baselines under the validated W65 lineage."""
from control66 import *
REF=R/'reference'
BP='cccbaca227830817a6c285ef428f5910c37129d3e0a3ae5bb7931783d751abed'
Q='bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc'
P='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
Z='3131295fa5c6034e96efaf914e623746ed5bc348f0e72ce0474c479e47ebf402'
V='105659d8960a7f6e33adfa5ea40ffdebe25a89294b2cc9cdc194f2af737ee004'
pin(REF/'plan.md',BP);pin(U/'schedule65.py',Z);pin(U/'vessel/entry.json',V)
import schedule65 as m
assert Path(m.__file__)==U/'schedule65.py'
SC=m.SCHEMES
CODE=['ref61-raw','ref61-rule53','rule53-vessel-2']
def check():
    expected=read(U/'vessel/a1/complete.json',Q)['methods']
    old=read(U/'refplay/complete.json',P)['methods']
    assert expected['rule53']==old['ref61-rule53']
    return {**old,CODE[2]:expected[CODE[2]]}
def proof():
    spec,sign,lib,menu,info=m.read_item('vessel')
    assert sign==V and m.PROOF==P and info['methods']==read(U/'refplay/complete.json',P)['methods']
    assert list(menu[2])==[1,451,2,0,0,.6,0.]
    return lib,menu[2]
def snapshot(part,freeze):
    assert part in ('C','T')
    if part=='T':
        assert re.fullmatch('[a-f0-9]{64}',freeze)
        lock=read(R/'learn/decision.json',freeze)
        assert lock['no_T_used'] and len(lock['schemes'])==2 and lock['fixed']is not None
    else:assert freeze=='C'
    return dict(part=part,program=sha(Path(__file__)),plan=BP,source=P,prior=Q,controller=sha(R/'control66.py'),
                origin=BASESHA,freeze=freeze,ordered=CODE,protocol_version='1.0.0')
def restore(part,freeze,proof_hash,g,folds,s,verify=True):
    report=read(REF/part/'complete.json',proof_hash)
    assert snapshot(part,freeze)==report['setup']and s in SC
    rows=read(REF/part/(s+'.json'),report['cache'][s])
    raw=m.raw_inputs(g,folds,s,part)
    assert set(rows)==set(CODE[1:]) and all(len(rows[k])==551 for k in rows)
    series={CODE[0]:[m.minimal(y['spans'])for y in raw],**rows}
    if verify:
        known=check()
        for key,items in series.items():
            assert m.block(g,items,folds,s,part)==known[key][s+'.'+part]
    return series
def run(part,freeze='C'):
    setup=snapshot(part,freeze)
    path=REF/part
    assert not(path/'complete.json').exists()
    if not(path/'input.json').exists():seal(path/'input.json',dict(utc=now(),setup=setup))
    assert read(path/'input.json')['setup']==setup
    lib,parm=proof();known=check()
    g,allrows,folds,groups,registration=source()
    cache={};result={}
    for s in SC:
        key=s+'.'+part
        print('Rebuilding',key,now(),flush=True)
        raw=m.raw_inputs(g,folds,s,part)
        signed=path/(s+'.json')
        if not signed.exists():
            fast=m.validated_fast(s,folds)
            outputs={code:[]for code in CODE[1:]}
            for i,(pair,inp)in enumerate(zip(g,raw,strict=True)):
                a,d=pair['model_output'],pair['document_text']
                k=(folds[s][i]-int(part=='C'))%5
                spans=inp['spans']
                with m.lexical_session():
                    original=m.stable(m.rule53.transform(spans,a,d),a)
                    prior=m.stable(lib.restore(spans,a,d,parm,fast=fast[k]),a)
                for key1,pred in zip(CODE[1:],[original,prior]):
                    outputs[key1].append(m.minimal(pred))
                if (i+1)%200==0:print('Replayed',key,i+1,now(),flush=True)
            seal(signed,outputs)
        cache[s]=sha(signed)
        full={CODE[0]:[m.minimal(y['spans'])for y in raw],**read(signed,cache[s])}
        result[s]={}
        for code,items in full.items():
            got=m.block(g,items,folds,s,part)
            assert got==known[code][key],(s,part,code)
            result[s][code]=H(encode(got))
        print('Verified three baselines',key,now(),flush=True)
    print('Complete',part,seal(path/'complete.json',dict(utc=now(),begin=sha(path/'input.json'),setup=setup,
       cache=cache,verified=result,pairs=len(g),groups=len(groups),training=registration['training'])))
if __name__=='__main__':run(*sys.argv[1:])
