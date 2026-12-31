"""Read-only diagnosis of public fixture failure. No edits to L38 or acceptance tests."""
import sys, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def child():
    import probe38 as t
    rows=[]
    for text,doc in t.cases()[:2]:
        base=t.method.prep64(doc,text)
        profiles,op=t.method.generate64(text,base,t.full)
        coordinates=t.method.decide64(profiles,op,t.full['recipe'])
        before=t.plugin.infer64(doc,text,t.model)
        assert before==coordinates
        result=t.p.verify(text,doc)
        after,events=t.ed.adjust64(doc,text,before,())
        assert after==t.coordinates(result)
        def explain(profile):
            raw=profile[1]
            g=raw[0];movement=profile[4][2][1]
            new=g+.5*movement
            active=t.method._choose(1,new,raw,profile[2],profile[3])
            return dict(g=g,gnew=new,shift=movement,keep=active,possible=raw[4],off=raw[2],on=raw[3],ae=raw[5])
        rows.append(dict(op=op,predictor=coordinates,product=after,events=events,raw=[explain(x) for x in profiles],
                      labels=[s['type'] for s in result['spans']],slices=[text[l:h+1] for l,h in after]))
    print(json.dumps(rows))
if __name__=='__main__':
    if len(sys.argv)>1:child()
    else:
        import test38 as t
        usage=t.task_limits()
        record=json.loads(t.b.read(HERE/'first/L38/selected.json'))
        area=HERE/record['path']
        assert record['sha256']==t.BUNDLES['L38'][1]
        t.exe.validate(area,record['sha256'])
        rows=t.run(next(iter(t.b.CPYTHONS.values())),area/'app',[str(Path(__file__).resolve()),'child'])
        payload=dict(program=t.b.shafile(Path(__file__)),rows=rows,job=usage())
        dest=HERE/'failure-diagnosis.json'
        t.b.write(dest,t.b.receipt(payload))
        print(t.b.shafile(dest),rows,flush=True)
