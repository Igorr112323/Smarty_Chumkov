"""Recompute public micro counters from saved responses. Never invoke a predictor.
Same evaluator, two independent counts, aggregate output. Windows 3.12.14 study environment."""
import os,sys,math,json,hashlib,time
from pathlib import Path
from common63 import *
from continuity63 import source
from review63 import checkrows,bytime,REVIEW
import recount63,validation63,slate63,singlefixed63,historical63
def guard(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.remove','os.rename','os.rmdir','os.mkdir'):
        raise RuntimeError('read-only offline audit')
    if event=='open':
        path,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
            raise RuntimeError('writes disabled')
def main(kind):
    assert __debug__ and kind in ('folds','events')
    g,v,t,splits,groups,receipt=source()
    sys.addaudithook(guard)
    traces=[]
    if kind=='folds':
        refs=[recount63.evidence(ex) for ex in g]
        def test(name,scope,coords,expected):
            scheme,which=scope.split('.')
            assignment=[(j-(which=='C'))%5 for j in splits[scheme]]
            via_project=slim(test_set(g,coords,assignment))
            independent=checkrows(refs,coords,assignment)
            assert jbytes(via_project)==jbytes(independent)==jbytes(expected)
            traces.append([name,scope,digest(via_project),len(g)])
        selected=read(REVIEW/'nested_lock.json')
        alternate={scheme+'.'+part:[None]*551 for scheme in SCHEMES for part in ('C','T')}
        for s in bytime():
            raw=RUN/s/'coords.z'
            h=read(REVIEW/'counts'/(s+'.json'))
            assert sha(raw)==h['checksums']['coords.z'] and sha(RUN/s/'results.json')==h['checksums']['results.json']
            results=read(RUN/s/'results.json')['metrics']
            coords=unpack(raw)
            assert set(coords)==set(results)==set(alternate)
            for scope,batch in results.items():
                assert set(batch)==set(coords[scope])
                for option,expected in batch.items():test(s+'-'+option,scope,coords[scope][option],expected)
                scheme,which=scope.split('.')
                for i,j in enumerate(splits[scheme]):
                    selected_s=selected['winners'][scheme][(j-(which=='C'))%5]['stage']
                    if selected_s==s:
                        assert alternate[scope][i] is None
                        alternate[scope][i]=coords[scope]['nested'][i]
            print('checked',s,len(traces),now(),flush=True)
        nested=read(REVIEW/'nested.json')
        for scope,coords in alternate.items():
            assert all(v is not None for v in coords)
            test('cross-family',scope,coords,nested['metrics'][scope])
        older=unpack(RUN/'oldrun/D/P_coords.z')
        controls=read(REVIEW/'controls.json')['metrics']
        for scheme in SCHEMES:
            previous=unpack(RUN/'audit'/(scheme+'_control.z'))
            for label in ('T','C'):
                scope=scheme+'.'+label
                arrays={**previous[scope],'D-P-25858':older[scope]['25858']}
                assert set(arrays)==set(controls[scope])
                for key,pts in arrays.items():test(key,scope,pts,controls[scope][key])
        assert len(traces)==4*(253+39+1+4)
        assert sum(n for _,_,_,n in traces)==654588
    if kind=='events':
        slate=slate63.ensure()
        report=read(validation63.COMPLETE)
        assert report['slate']==sha(slate63.SLATE)
        for it in slate['candidates']:
            name=it['name']
            saved=validation63.location(it)/'verified.json'
            assert sha(saved)==report['receipts'][name]
            ref=read(saved)
            events,times,errors=validation63.records(it)
            assert validation63.groups(events)==ref['measurements']
            pts=[event['spans'] for event in events]
            project=evaluate(v,pts)
            assert jbytes(project)==jbytes(ref['metrics'])
            totals=total25(project)
            spans=list(map(recount63.tos,pts))
            integer=recount63.matrix(v,spans)
            assert totals==recount63.total(integer)==tuple(ref['total'])
            assert digest(integer)==ref['matrix'] and digest(spans)==ref['coords']
            assert ref['features_max']==list(map(max,zip(*errors))) and ref['mean_ns']==[sum(times),len(times)]
            assert recount63.type_correct(v,pts)==(project['type_correct'],totals[8])
            traces.append([name,'val',digest(project),len(v)])
            if len(traces)%50==0:print('verified event groups',len(traces),now(),flush=True)
        assert sha(singlefixed63.REFERENCE)==singlefixed63.BACKUP
        old=unpack(singlefixed63.REFERENCE)
        for name,ref in read(REVIEW/'open150_previous.json')['metrics'].items():
            coords=old[name];m=evaluate(v,[mockup(p) for p in coords])
            assert total25(m)==recount63.total(recount63.matrix(v,coords))==tuple(ref['total'])
            assert digest(coords)==ref['coords']
            traces.append([name,'val',digest(ref),len(v)])
        assert len(traces)==256 and sum(t[-1] for t in traces)==38400
    print(json.dumps(dict(response_groups=len(traces),public_pair_evaluations=sum(t[-1] for t in traces),
          protocol_version='1.0.0',groups_hash=digest(traces),mode=kind,utc=now(),script=sha(Path(__file__)),
          formula=sha(ROOT/'tools/rule39.py'),independent=sha(CODE/'recount63.py'),predictor_calls=0,
          elapsed_note='Serial recomputation from saved open events and coordinates'),sort_keys=True),flush=True)
if __name__=='__main__':main(sys.argv[1])

