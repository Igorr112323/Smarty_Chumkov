"""Strict negative checks on in-memory aggregate copies. Never write or re-score any source."""
import csv
from io import StringIO
import json
from pathlib import Path
import platform
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit65 as a

PIN = 'c3905f42bf4db41111873973b57c2647655e252f7d52ef50c9b88b5390fcc2b3'
FAKE = '0'*64


def denied(code, fn, *args):
    try:
        fn(*args)
    except a.Failure as exc:
        if str(exc)!=code:
            raise AssertionError((code,str(exc))) from exc
        return 1
    raise AssertionError('unexpected acceptance '+code)


def mutate_json(blob, kind):
    d = a.parse(blob.data)
    if kind=='choice_time':
        d['utc']='2000-01-01T00:00:00+00:00'
    elif kind=='choice_index':
        d['nested']['gkf'][3]=-1
    elif kind=='choice_scope':
        d['no_T_used']=False
    elif kind=='start_chain':
        d['begin']=FAKE
    elif kind=='aliased_id':
        d['fixed']=True
    elif kind=='missing_prior':
        d['source']=FAKE
    elif kind=='bad_reference':
        d['selection']=FAKE
    elif kind=='changed_plan':
        d['plan']=FAKE
    elif kind=='wrong_file':
        d['files']['type.csv']=FAKE
    elif kind=='methods':
        del d['methods']['rule53-pair-nested']
    elif kind=='check_count':
        d['checks']['v7']['rows']+=1
    else:
        x = d['methods']['rule53']['v7.C']
        if kind=='detail_vector':
            x['folds'][0][4]+=1
        elif kind=='acceptance':
            x['accept']['pass_D']=not x['accept']['pass_D']
        elif kind=='accepted_folds':
            x['passed_folds']+=1
        elif kind=='type_target':
            x['details'][0]['type_denominator']+=1
        elif kind=='zero_tn':
            x['total'][7]=1
        elif kind=='bool_counter':
            x['total'][10]=False
        else:
            raise AssertionError('unknown mutation')
    return a.Blob(a.canonical(d),blob.mtime)


def mutate_csv(blob, kind):
    rows = list(csv.reader(StringIO(blob.data.decode('utf-8-sig'),newline='')))
    names = rows[0]
    if kind=='duplicate':
        rows.append(rows[1])
    elif kind=='drop':
        rows.pop()
    elif kind=='header':
        rows[0][4]='invalid'
    elif kind=='micro':
        # Keep type accuracy arithmetically correct while invalidating only the five-fold sum.
        r = next(r for r in rows[1:] if r[3]=='micro' and int(r[4])>0)
        r[4]=str(int(r[4])-1)
        r[6]=str(a.Fraction(int(r[4]),int(r[5])))
    else:
        rows[1][names.index(kind)]='invalid'
    s = StringIO()
    csv.writer(s,lineterminator='\n').writerows(rows)
    return a.Blob(s.getvalue().encode('utf-8-sig'),blob.mtime)


def trial():
    if not __debug__ or not sys.flags.no_site or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use -B -I -S')
    assert platform.python_version() in ('3.10.11','3.12.14')
    roots, seal = a.capture('pair','a1',PIN)

    def verify(snapshot, pin):
        return a.verify_bundle(snapshot,'pair','a1',pin,seal)

    actual = verify(roots,PIN)
    assert actual['result']=='verified_aggregates'
    assert actual['checks']['groups']==168 and actual['checks']['csv_rows']==3696
    assert actual['checks']['csv_fields']==69384 and actual['checks']['same_rule53_groups']==24
    assert actual['chain']['complete']==PIN
    assert actual['chain']['choice']=='3c37a4a0d2f621644c16a969cd8e3a293f32108b06deefc2f9dd7f19482bca11'
    assert len(actual['micro_bits'])==7
    assert all(len(by)==4 and all(len(mask)==4 and set(mask)<=set('01') for mask in by.values())
               for by in actual['micro_bits'].values())
    bad = denied('external.prototype',a.capture,'pair','a1',FAKE)
    bad += denied('external.complete',verify,roots,FAKE)
    bad += denied('json.duplicate',a.parse,b'{"x":0,"x":1}')
    bad += denied('json.nonfinite',a.parse,b'{"x":Infinity}')
    bad += denied('argument.study',a.guard,'../bad','a1',PIN)
    bad += denied('argument.study',a.guard,'pair','..',PIN)
    bad += denied('argument.complete',a.guard,'pair','a1',PIN[:-1])
    for section,kind,reason in (
        ('choice','choice_time','time.records'),('choice','choice_index','choice.nested'),
        ('choice','choice_scope','reference.scope'),('choice','start_chain','reference.start'),
        ('choice','aliased_id','choice.indices'),('complete','missing_prior','reference.baseline'),
        ('complete','bad_reference','reference.choice'),('complete','wrong_file','reference.csv'),
        ('complete','methods','choice.release'),('complete','check_count','choice.counts'),
        ('complete','detail_vector','json.details'),('complete','acceptance','json.accept'),
        ('complete','accepted_folds','micro.passed_folds'),('complete','type_target','json.counts'),
        ('complete','zero_tn','counts.interval.tn'),('complete','bool_counter','counts.integer'),
        ('registration','changed_plan','reference.plan'),
    ):
        snapshot = dict(roots)
        snapshot[section] = mutate_json(snapshot[section],kind)
        if section=='choice':
            # Give an in-memory modified record a consistent parent link to test its inner checks.
            x = a.parse(roots['complete'].data)
            x['selection'] = snapshot['choice'].digest
            snapshot['complete'] = a.Blob(a.canonical(x),roots['complete'].mtime)
        bad += denied(reason,verify,snapshot,snapshot['complete'].digest)
    for group,field,reason in (
        ('raw','duplicate','csv.duplicate.raw.csv'),('raw','TN','csv.cell.raw.csv'),
        ('raw','precision','csv.cell.raw.csv'),('raw','recall','csv.cell.raw.csv'),
        ('raw','TP','csv.cell.raw.csv'),('raw','fpr','csv.cell.raw.csv'),
        ('summary','one','csv.cell.summary.csv'),('summary','min_gap_D','csv.cell.summary.csv'),
        ('summary','pass_if_one','csv.cell.summary.csv'),('summary','pass_M1_M6','csv.cell.summary.csv'),
        ('type','outside','csv.cell.type.csv'),('type','predictions','csv.cell.type.csv'),
        ('type','correct','csv.cell.type.csv'),('type','drop','csv.cell.type.csv'),
        ('metrics','header','csv.header.metrics.csv'),
        *(( 'metrics',field,'csv.cell.metrics.csv') for field in (
            'threshold','value','passed','metric','op','numerator','denominator','gap','missing_TP','excess_FP')),
    ):
        snapshot = dict(roots)
        key = 'csv/'+group+'.csv'
        snapshot[key] = mutate_csv(snapshot[key],field)
        x = a.parse(roots['complete'].data)
        x['files'][group+'.csv'] = snapshot[key].digest
        snapshot['complete'] = a.Blob(a.canonical(x),roots['complete'].mtime)
        bad += denied(reason,verify,snapshot,snapshot['complete'].digest)
    snapshot = dict(roots)
    snapshot['base/type.csv'] = mutate_csv(snapshot['base/type.csv'],'micro')
    bad += denied('micro.sum',verify,snapshot,PIN)
    snapshot = dict(roots)
    snapshot['plan'] = a.Blob(roots['plan'].data,roots['start'].mtime+1)
    assert verify(snapshot,PIN)['result']=='review_filesystem_time'
    return dict(interpreter=platform.python_version(), result='pass', rejected=bad, clock_warnings=1,
                receipt_sha256=a.sha(a.canonical(actual)), checks=actual['checks'])


if __name__=='__main__':
    print(json.dumps(trial(),sort_keys=True,separators=(',',':')))
