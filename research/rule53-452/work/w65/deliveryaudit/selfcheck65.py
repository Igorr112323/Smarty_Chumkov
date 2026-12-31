"""Vessel arithmetic mock. All test records are invented in memory; no series path is opened."""
from copy import deepcopy
import csv
from fractions import Fraction as Q
from io import StringIO
import json
from math import ceil,floor
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify65 as check
a = check.a
FAKE = 'a'*64
OTHER = 'b'*64
DATE = '2014-03-05T00:00:0{}+00:00'
N = a.GOLD[3]+a.GOLD[4]  # Prescribed population dimensions, no saved predictions.
FIELDS = tuple(a.COLUMNS)
CODES = ('D1','D1.1','D1.IoU','D2','D3','D4','D5','D6','M1','M2','M3','M4','M5','M6')
LIMITS = [Q(1,2)]*5+[Q(2,5)]*3+[Q(11,20),Q(29,50),Q(13,20),Q(7,20),Q(3,10),Q(1,5)]


def forbid_io(event,args):
    if event=='open' or event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.exec','os.spawn'):
        raise AssertionError('unexpected external activity')


def invented(scheme,part,k,slot):
    # Construct five different gate patterns from scratch. Only class sizes come from the schema.
    position=(k+int(part=='C'))%5
    g,t,p,u,w,y,z=(x//5+int(position<x%5) for x in a.GOLD)
    tier=(slot+k+int(scheme=='v7')+int(part=='T'))%5
    overlaps=[g*v//10 for v in ((3,2,1),(7,4,3),(7,6,4),(7,6,5),(9,8,7))[tier]]
    if tier==3:
        overlaps[-1]=(g+1)//2
    counts=[]
    for q in overlaps:
        counts.extend([q,g-q,g-q,0])
    for pos,neg in ((t,p),(u,w)):
        tp=pos*(4 if tier else 1)//5
        fp=neg//(10 if tier else 3)
        counts.extend([tp,fp,pos-tp,neg-fp])
    counts.extend([5,7,y-5,z-7,g-12])
    return counts,overlaps[2]*3//4


def record(key,values,right,rows):
    levels=[]
    for i in range(6):
        tp,fp,fn,tn=values[4*i:4*i+4]
        levels.append((tp,fp,fn,tn if i>=3 else '',values[24] if i==5 else '',
                       Q(tp,tp+fp),Q(tp,tp+fn),Q(2*tp,2*tp+fp+fn),Q(fp,fp+tn) if i>=3 else ''))
    f1=[row[-2] for row in levels[:5]]
    fpr=[row[-1] for row in levels[3:]]
    scores=f1+fpr+f1[2:]+fpr
    margins=[]
    for i,(code,bound,rate,level) in enumerate(zip(CODES,LIMITS,scores,(0,1,2,3,4,3,4,5,2,3,4,3,4,5),strict=True)):
        rate_upper=code[1] in '456'
        tp,fp,fn,tn=levels[level][:4]
        num,den=(fp,fp+tn) if rate_upper else (2*tp,2*tp+fp+fn)
        delta=bound-rate if rate_upper else rate-bound
        margins.append(delta)
        target=a.LEVELS[level]+('_FPR' if rate_upper else '_F1')
        lack=max(0,fp-floor(den*bound)) if rate_upper else max(0,ceil(den*bound/2)-tp)
        rows['metrics.csv'].append([*key,code,target,'<=' if rate_upper else '>=',bound,tp,fp,fn,tn,
                                    num,den,rate,delta,delta>=0,'' if rate_upper else lack,lack if rate_upper else ''])
    gaps=[min(margins[j],*margins[3:8]) for j in range(3)]+[min(margins[8:])]
    flags=[g>=0 for g in gaps]+[str(gaps[0]),str(gaps[-1])]
    for name,row in zip(a.LEVELS,levels,strict=True):
        rows['raw.csv'].append([*key,name,*row,*flags])
    rows['summary.csv'].append([*key,*scores[:8],*flags])
    predicted=values[8]+values[9]
    rows['type.csv'].append([*key,right,values[8],Q(right,values[8]),predicted,values[24]])
    return dict(total=values,type_correct=right,type_denominator=values[8],predicted=predicted,
                accept=dict(zip(a.FLAGS,flags,strict=True)),pairs=sum(values[16:20]),
                coords=FAKE,observations=OTHER)


def fixture(common=False):
    ids={'v7':[7,3,12,3,7],'gkf':[6,12,7,1,6]}
    before={'v7':[1,7,8,7,1],'gkf':[9,8,1,10,9]}
    nested={'v7':[2,3,4,3,2],'gkf':[5,4,2,6,5]}
    if common:
        ids={s:[7]*5 for s in a.SCHEMES}
        before={s:[1]*5 for s in a.SCHEMES}
        nested={s:[2]*5 for s in a.SCHEMES}
    params=[[-1,0,99,1],[0,7,8],[1,7,8]]
    if not common:
        params.extend([f,x,x+1,x+2] for f in (1,0) for x in (3,12,6,1))
    lock=dict(family='invented',core_fixed=7,core_nested=ids,core_choice=FAKE)
    start=dict(utc=DATE.format(1),protocol_version='1.0.0',stage='vessel',tag='a1',script=FAKE,
               use_train_only=True,schemes=list(a.SCHEMES),baseline=OTHER,registration=FAKE,options=len(params))
    talk=dict(utc=DATE.format(2),fixed=2,before=before,nested=nested)
    choice=dict(utc=DATE.format(3),name='vessel',script=FAKE,source=OTHER,fixed=2,params=list(params[2]),
                nested=deepcopy(nested),before=deepcopy(before),inspected=[0,1,2],no_T_used=True)
    tables={name:[list(header)] for name,header in a.COLUMNS.items()}
    methods={}
    flags=set()
    for i,method in enumerate(check.NAMES):
        by=methods[method]={}
        for scope in a.SCOPES:
            s,p=scope.split('.')
            details=[]
            for k in range(5):
                slot=i if i<3 else (before if i==3 else nested)[s][k]
                values,right=invented(s,p,k,slot)
                detail=record([method,s,p,k],values,right,tables)
                details.append(detail)
                flags.add(tuple(list(detail['accept'].values())[:4]))
            v=[sum(x['total'][j] for x in details) for j in range(25)]
            micro=record([method,s,p,'micro'],v,sum(x['type_correct'] for x in details),tables)
            micro.update(details=details,folds=[list(x['total']) for x in details],
                         passed_folds=sum(x['accept']['pass_D'] for x in details))
            by[scope]=micro
    assert len(flags)==5
    controls={s:dict(rows=N,logical_calls=5*N,unique_evaluations=2*N) for s in a.SCHEMES}
    done=dict(utc=DATE.format(4),method='vessel',label='a1',registered=FAKE,script=FAKE,
              source=OTHER,train_only=True,checks=controls,methods=methods)
    return (lock,start,dict(parameters=params),talk,choice,done,tables)


def materialize(source):
    lock,start,menu,talk,choice,done,tables=source
    files={}
    def put(name,obj):
        files[name]=a.Blob(a.canonical(obj),0)
        return files[name].digest
    talk['lock']=choice['lock']=put('lock',lock)
    talk['menu']=start['menu']=put('menu',menu)
    done['start']=choice['begin']=talk['begin']=put('start',start)
    choice['order']=put('schedule',talk)
    done['selection']=put('choice',choice)
    done['files']={}
    for name,rows in tables.items():
        stream=StringIO()
        csv.writer(stream,lineterminator='\n').writerows(rows)
        files['csv/'+name]=a.Blob(stream.getvalue().encode('utf-8-sig'),0)
        done['files'][name]=files['csv/'+name].digest
    put('complete',done)
    return files


def denied(reason,fn,*args):
    try:
        fn(*args)
    except a.Failure as e:
        if str(e)!=reason:
            raise AssertionError((reason,str(e))) from e
        return 1
    raise AssertionError('invalid mock accepted')


def run():
    seal=check.installation()
    assert 'ok'.encode('utf-8-sig').decode('utf-8-sig')=='ok'
    sys.addaudithook(forbid_io)
    def verify(files):
        return check.audit(files,files['complete'].digest,files['lock'].digest,seal)
    files=materialize(fixture())
    one=verify(files)
    assert one['matching_reused_folds']==12 and one['extra_cores']==4 and one['menu_length']==11
    second=verify(materialize(fixture(True)))
    assert second['matching_reused_folds']==40 and second['extra_cores']==0 and second['menu_length']==3
    bad=denied('external.complete',check.audit,files,FAKE,None,seal)
    bad+=denied('external.lock',check.audit,files,files['complete'].digest,OTHER,seal)
    for node,cause in (('menu','menu'),('schedule','schedule'),('start','start'),('choice','choice'),
                       ('lock','lock'),('csv/metrics.csv','csv')):
        trial=dict(files)
        trial[node]=a.Blob(files[node].data+b' ',0)
        bad+=denied(cause,verify,trial)
    for cause,patch in (
        ('chronology',lambda d:d[3].update(utc=DATE.format(0))),
        ('selection',lambda d:d[4].update(rank=[])),
        ('scope',lambda d:d[4].update(no_T_used=False)),
        ('parameters',lambda d:d[4].update(params=[1,7,0])),
        ('pair',lambda d:d[2]['parameters'][7].__setitem__(2,999)),
        ('core.indices',lambda d:d[0]['core_nested']['v7'].pop()),
        ('map.before',lambda d:d[3]['before']['v7'].__setitem__(0,7)),
        ('map.nested',lambda d:d[4]['nested']['gkf'].__setitem__(1,1)),
        ('methods',lambda d:d[5]['methods'].pop(check.NAMES[-1])),
        ('calls',lambda d:d[5]['checks']['gkf'].update(unique_evaluations=5*N+1)),
        ('json.accept',lambda d:d[5]['methods']['rule53']['v7.C']['accept'].update(min_gap_M='0/2')),
        ('json.details',lambda d:d[5]['methods']['rule53']['v7.C']['folds'][0].__setitem__(1,0)),
        ('csv.cell.metrics.csv',lambda d:d[6]['metrics.csv'][1].__setitem__(13,99999)),
        ('csv.cell.raw.csv',lambda d:d[6]['raw.csv'][1].__setitem__(11,'99/1')),
        ('csv.cell.summary.csv',lambda d:d[6]['summary.csv'][1].__setitem__(15,'untrue')),
        ('csv.cell.type.csv',lambda d:d[6]['type.csv'][1].__setitem__(6,'9/9')),
        ('reused.fold',lambda d:d[5]['methods'][check.NAMES[-1]]['v7.C']['details'][0].update(coords=OTHER)),
    ):
        source=fixture()
        patch(source)
        bad+=denied(cause,verify,materialize(source))
    return dict(result='pass',source='memory mocks only',python=sys.version.split()[0],
                groups_per_fixture=one['groups'],fields_per_fixture=one['fields'],checks_blocked=bad,
                fixture_digest=a.sha(a.canonical([one,second])),real_files=0,controller=seal)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,separators=(',',':')))
