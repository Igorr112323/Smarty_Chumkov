"""Diagnostic copies for inspection only, never executed or supplied to any product builder."""
import sys,os,hashlib,marshal,types,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PLAN='c4f36add241a77a4efe3e0054e39537c60c86957557e40f1cf63284346cc557a'
def child():
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    points=[]
    def stable(x):
        if type(x)is types.CodeType:return x.replace(co_consts=stable(x.co_consts))
        if type(x)is frozenset:
            points.append(len(x))
            return ('frozenset',tuple(sorted((stable(r)for r in x),key=lambda v:marshal.dumps(v,2))))
        if type(x)is tuple:return tuple(map(stable,x))
        return x
    def stamp(x):return hashlib.sha256(marshal.dumps(x,2)).hexdigest()
    def analyze(blob):
        points.clear()
        code=compile(blob,'spanver/product.py','exec',dont_inherit=True,optimize=0)
        original=stamp(code)
        diagnostic=stamp(stable(code))
        return dict(original=original,canonical=diagnostic,sets=len(points),elements=sum(points))
    a,b=sys.stdin.buffer.read().split(b'\0')
    left,right=analyze(a),analyze(b)
    assert left==right and left['sets']>0
    print(json.dumps([left,right]))
def run(tag):
    sys.path.insert(0,str(HERE))
    import build48 as q
    s,b,e=q.s,q.b,q.e
    usage=s.task_limits()
    assert tag.isalnum()
    e.pin(HERE/'plan-e.md',PLAN)
    e.pin(HERE/'first-build-failure.txt','7c734e421cf3ac9e2373437c453722839bc32965cb5c77430fc250568ab0c035')
    expected=q.check()
    folder='diagnose/'+tag+'/'
    try:
        initial=s.baseline()
        orig=q.integrate48.linked(initial)
        compact,lex=q.fit.adapt(orig,'spaces')
        assert {**lex,'compiled':expected['lexical']['compiled']}==expected['lexical']
        payload=orig[s.CODE]+b'\0'+compact[s.CODE]
        out={}
        for ver,py in b.CPYTHONS.items():
            flags=['-X','no_debug_ranges']if ver=='3.12.14'else []
            args=[str(py),'-I','-B','-S','-X','utf8',*flags,__file__,'child']
            samples=[json.loads(s.worker(args,payload))for _ in range(2)]
            row=dict(pairs=samples,initial=lex['compiled'][ver])
            equal=len({item['canonical']for pair in samples for item in pair})==1
            row.update(canonical_equal=equal,raw_equal=samples[0]==samples[1])
            e.write(folder+ver+'.json',b.receipt(row))
            assert equal
            print(ver,'canonical',equal,'raw',row['raw_equal'],'sets',samples[0][0]['sets'])
            out[ver]=row
        e.write(folder+'complete.json',b.receipt(dict(status=out,plan=PLAN,program=b.shafile(Path(__file__)),usage=usage())))
        print('Complete SHA',b.shafile(HERE/folder/'complete.json'))
    except Exception:
        import traceback
        e.write(folder+'failure.txt',traceback.format_exc().encode('utf8'))
        raise
if __name__=='__main__':
    if sys.argv[1]=='child':child()
    else:run(sys.argv[1])
