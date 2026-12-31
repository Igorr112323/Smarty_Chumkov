"""Reconstruct aggregate rows and audit a sealed W65 study. Standard library only."""
from __future__ import annotations

import argparse
import ast
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path, PureWindowsPath
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REGISTRATION = '1c9a9069b41904593c34dec0b17a5b5cb1f1f7eeaeb1cdc9fe77f14b1fd67d56'
SOURCES = ('work/w65/plan.md', 'work/w65/rollup65.py',
           'work/w65/tables/audit65.py', 'work/w65/tables/report65.py')
SCHEMES = ('v7', 'gkf')
SCOPES = tuple(s+'.'+p for s,p in product(SCHEMES, 'CT'))
FOLDS = ('0', '1', '2', '3', '4', 'micro')
LEVELS = ('coverage', 'one', 'iou', 'tokens', 'answers', 'audit')
GOLD = (213, 7498, 13338, 195, 356, 412, 5342)
KEY = ('method','scheme','part','fold')
FLAGS = ('pass_D','pass_if_one','pass_if_iou','pass_M1_M6','min_gap_D','min_gap_M')
TP4 = ('TP','FP','FN','TN')
COLUMNS = {
    'raw.csv': KEY + ('level',) + TP4 + ('outside','precision','recall','f1','fpr') + FLAGS,
    'summary.csv': KEY + LEVELS[:5] + ('tokens_fpr','answers_fpr','audit_fpr') + FLAGS,
    'type.csv': KEY + ('correct','strict_tp','accuracy','predictions','outside'),
    'metrics.csv': KEY + ('rule','metric','op','threshold') + TP4 +
        ('numerator','denominator','value','gap','passed','missing_TP','excess_FP'),
}
# The first five are F1; the last three are FPR. Variants replace D1 alone.
TESTS = ('D1','D1.1','D1.IoU','D2','D3','D4','D5','D6','M1','M2','M3','M4','M5','M6')
SLOTS = (0,1,2,3,4,3,4,5,2,3,4,3,4,5)
BOUNDS = tuple(map(Fraction, ('1/2',)*5 + ('2/5',)*3 + ('11/20','29/50','13/20','7/20','3/10','1/5')))
BASELINE = 'outputs/wave65/baseline/'


class Failure(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Failure(reason)


def sha(data):
    return sha256(data).hexdigest()


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(',',':'))+'\n').encode('utf-8')


def parse(data):
    def unique(items):
        out = dict(items)
        require(len(items)==len(out), 'json.duplicate')
        return out

    def bad(_):
        raise Failure('json.nonfinite')

    obj = json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique, parse_constant=bad)
    require(type(obj) is dict, 'json.schema')
    return obj


def nat(x):
    return type(x) is int and x>=0


def uint(text):
    require(isinstance(text,str) and re.fullmatch(r'0|[1-9][0-9]*',text), 'csv.integer')
    return int(text)


def valid_hash(value):
    return type(value) is str and re.fullmatch(r'[0-9a-f]{64}',value) is not None


def moment(value):
    require(isinstance(value,str), 'utc.string')
    dt = datetime.fromisoformat(value.removesuffix('Z') + ('+00:00' if value.endswith('Z') else ''))
    require(dt.utcoffset()==timedelta(0), 'utc.offset')
    return dt


def guard(family, run, complete):
    for part in (family,run):
        require(type(part) is str and re.fullmatch('[a-z0-9]{1,48}',part) and
                not PureWindowsPath(part).is_reserved() and
                part not in {'val','validation','held','heldout','test','m7','train','splits','baseline','data'},
                'argument.study')
    require(valid_hash(complete), 'argument.complete')


@dataclass(frozen=True)
class Blob:
    data: bytes
    mtime: int

    @property
    def digest(self):
        return sha(self.data)


def read(path):
    require(path.is_absolute() and path.resolve(strict=True)==path and path.is_file() and
            not path.is_symlink(), 'input.path')
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    require(before.st_mtime_ns==after.st_mtime_ns and before.st_size==len(data)==after.st_size,
            'input.unstable')
    return Blob(data, after.st_mtime_ns)


def paths(family, run):
    folder = 'work/w65/'+family+'/'
    trial = folder+run+'/'
    return {
        'plan':folder+'plan.md', 'registration':folder+'registration.json',
        'start':trial+'start.json', 'choice':trial+'choice.json', 'complete':trial+'complete.json',
        **{'base/'+k:BASELINE+k for k in COLUMNS},
        **{'csv/'+k:f'outputs/wave65/{family}/{run}/{k}' for k in COLUMNS},
        **{src:src for src in SOURCES},
    }


def capture(family, run, complete):
    guard(family,run,complete)
    require(HERE.drive.upper()=='F:' and HERE==ROOT/'work/w65/integrity', 'installation')
    registry = read(HERE/'registration.json')
    require(registry.digest==REGISTRATION, 'registration.pin')
    local = parse(registry.data)
    require(sha(read(HERE/'plan.md').data)==local['plan'], 'local.plan')
    seal = read(HERE/'controller.json')
    meta = parse(seal.data)
    require(meta['registration']==REGISTRATION and
            meta['audit65.py']==read(HERE/'audit65.py').digest, 'controller.changed')
    names = paths(family,run)
    if family+'/'+run==local['prototype']:
        require(local['external_complete']==complete, 'external.prototype')
    first = read(ROOT/names['complete'])
    require(first.digest==complete, 'external.complete')
    bundle = {'complete':first}
    for key, path in names.items():
        if key!='complete':
            bundle[key] = read(ROOT/path)
        if key in SOURCES or key.startswith('base/') or family+'/'+run==local['prototype']:
            require(bundle[key].digest==local['pins'][path], 'input.registration.'+key)
    return bundle, seal.digest


def definitions(bundle):
    """No execution of earlier code. Pin the words, level names and threshold binding in the template."""
    plan, rollup, earlier, report = (bundle[key].data.decode('utf-8-sig') for key in SOURCES)
    require('один прогноз закрывает хотя бы половину длины эталона' in plan and
            'жадное 1:1 по половине длины и строгое жадное 1:1 по IoU ≥ 1/2' in plan,
            'definition.plan')
    require('как минимум половину его длины' in report and
            'D1.1 использует жадное сопоставление 1:1 по тому же правилу половины' in report and
            'D1.IoU и M1 используют жадное 1:1 с отношением длины пересечения к длине объединения не ниже 1/2' in report
            and "one='1:1'" in report and "iou='IoU'" in report, 'definition.template')
    require("'D1.1': ('one', 'F1', Q(1, 2))" in earlier and
            "'D1.IoU': ('iou', 'F1', Q(1, 2))" in earlier and
            "'M1': ('iou', 'F1', Q(11, 20))" in earlier, 'definition.levels')
    assigned = [node.value for node in ast.parse(rollup).body if isinstance(node,ast.Assign)
                and any(isinstance(lhs,ast.Name) and lhs.id=='PRIOR' for lhs in node.targets)]
    require(len(assigned)==1, 'definition.prior')
    prior = ast.literal_eval(assigned[0])
    require(valid_hash(prior), 'definition.hash')
    return prior


def label(family, idx):
    return f'rule53-{family}-{idx}' if idx else 'rule53'


def exact(text):
    require(isinstance(text,str) and str(Fraction(text))==text, 'record.fraction')
    return Fraction(text)


def records(bundle, family, run, complete, prior):
    require(bundle['complete'].digest==complete, 'external.complete')
    reg, start, chosen, done = [parse(bundle[k].data) for k in ('registration','start','choice','complete')]
    require(reg['base']==bundle[SOURCES[0]].digest and reg['plan']==start['plan']==bundle['plan'].digest,
            'reference.plan')
    require(start['registration']==done['registered']==bundle['registration'].digest, 'reference.registration')
    require(chosen['begin']==done['start']==bundle['start'].digest, 'reference.start')
    require(done['selection']==bundle['choice'].digest, 'reference.choice')
    require(start['baseline']==chosen['source']==done['source']==prior, 'reference.baseline')
    require(start['stage']==chosen['name']==done['method']==family and start['tag']==done['label']==run,
            'reference.name')
    require(start['protocol_version']=='1.0.0' and start['schemes']==list(SCHEMES), 'reference.protocol')
    require(all(v is True for v in (reg['train_only'],start['use_train_only'],chosen['no_T_used'],
                                    done['train_only'])), 'reference.scope')
    script = start['script']
    require(valid_hash(script) and chosen['script']==done['script']==script and
            ('runner' not in reg or reg['runner']==script), 'reference.runner')
    require(('entry' not in start or valid_hash(start['entry'])) and
            all(valid_hash(x) for x in (reg['registration'],start['menu'],chosen['order'])) and
            set(chosen['files'])==set(SCHEMES) and all(map(valid_hash,chosen['files'].values())),
            'reference.declared')
    require(done['files']=={k:bundle['csv/'+k].digest for k in COLUMNS}, 'reference.csv')
    stamps = [moment(x['utc']) for x in (reg,start,chosen,done)]
    require(all(a<b for a,b in zip(stamps,stamps[1:])), 'time.records')
    mt = [bundle[k].mtime for k in ('plan','registration','start','choice','complete')]
    # File clocks are corroboration only. A copy can change them.
    file_order = all(a<b for a,b in zip(mt,mt[1:]))
    epoch = datetime(1970,1,1,tzinfo=timezone.utc)
    plan_dt = epoch+timedelta(microseconds=mt[0]//1000)
    count = start['options']
    fixed, inspected = chosen['fixed'],chosen['inspected']
    require(nat(count) and count>0 and type(inspected) is list and
            all(nat(i) and i<count for i in [fixed,*inspected]) and len(set(inspected))==len(inspected)
            and {0,fixed}<=set(inspected), 'choice.indices')
    require(set(chosen['nested'])==set(SCHEMES), 'choice.schemes')
    for vec in chosen['nested'].values():
        require(type(vec) is list and len(vec)==5 and all(nat(i) and i<count for i in vec),
                'choice.nested')
    rank = chosen['rank']
    require('params' in chosen and type(rank) is list and len(rank)==3 and type(rank[2]) is int and rank[2]==-fixed,
            'choice.index')
    for seq in rank[:2]:
        require(type(seq) is list and seq, 'choice.rank')
        for value in seq:
            exact(value)
    nested = f'rule53-{family}-nested'
    names = {label(family,i) for i in inspected} | {nested}
    require(set(done['methods'])==names, 'choice.release')
    require(set(done['checks'])==set(SCHEMES), 'choice.checks')
    for test in done['checks'].values():
        require(test['rows']==551 and test['logical_calls']==551*count and
                nat(test['unique_evaluations']) and 0<test['unique_evaluations']<=551*count, 'choice.counts')
    times = dict(plan_file_utc=plan_dt.isoformat(), registered=reg['utc'], start=start['utc'],
                 choice=chosen['utc'], finish=done['utc'], recorded_order=True,
                 filesystem_order=file_order, plan_file_before_start=plan_dt<stamps[1])
    return done, chosen, times, count


def projection(numbers):
    return (numbers[0]+numbers[2],) + tuple(numbers[i]+numbers[i+2] for i in (12,13,16,17,20,21))


def encode(values):
    return tuple('' if x is None else str(x) for x in values)


def read_csv(data, name):
    rows = csv.reader(StringIO(data.decode('utf-8-sig'),newline=''), strict=True)
    columns = COLUMNS[name]
    require(tuple(next(rows,()))==columns, 'csv.header.'+name)
    key_length = 5 if name in ('raw.csv','metrics.csv') else 4
    indexed = {}
    for fields in rows:
        require(len(fields)==len(columns), 'csv.width.'+name)
        key = tuple(fields[:key_length])
        require(key not in indexed, 'csv.duplicate.'+name)
        indexed[key] = tuple(fields[key_length:])
    return indexed


def expect(table, name, key, values):
    expected = encode(values)
    actual = table[name].pop(key,None)
    require(actual==expected, 'csv.cell.'+name)


def ratio(a,b):
    require(b>0, 'undefined.rate')
    return Fraction(a,b)


@dataclass(frozen=True)
class Snapshot:
    vector: tuple
    correct: int
    flags: tuple

    def population(self):
        return projection(self.vector)


def reconstruct(tables, key, numbers, good):
    """Rebuild every CSV column independently, starting only from the 25 integer counters."""
    require(len(numbers)==25 and all(nat(x) for x in numbers) and nat(good), 'counts.integer')
    require(numbers[3]==numbers[7]==numbers[11]==0, 'counts.interval.tn')
    gold = projection(numbers)
    require(numbers[4]+numbers[6]==numbers[8]+numbers[10]==gold[0], 'counts.reference')
    predicted = numbers[4]+numbers[5]
    require(predicted==numbers[8]+numbers[9] and numbers[24]<=predicted and good<=numbers[8],
            'counts.predicted')
    require(numbers[0]>=max(numbers[4],numbers[8]) and numbers[1]<=min(numbers[5],numbers[9]),
            'counts.coverage')
    levels = []
    for i,lev in enumerate(LEVELS):
        tp,fp,fn,tn = numbers[i*4:i*4+4]
        counts = (tp,fp,fn,tn if i>=3 else None)
        p,r = ratio(tp,tp+fp),ratio(tp,tp+fn)
        f1 = ratio(2*tp,2*tp+fp+fn)
        if tp:
            require(f1==2*p*r/(p+r), 'counts.harmonic')
        fpr = ratio(fp,fp+tn) if i>=3 else None
        levels.append((*counts,numbers[24] if i==5 else None,p,r,f1,fpr))
    gaps, scores = [], []
    for i, (code,slot,bound) in enumerate(zip(TESTS,SLOTS,BOUNDS,strict=True)):
        block = levels[slot]
        a,b,c,d = block[:4]
        low = i in (5,6,7,11,12,13)
        top, bot = (b,b+d) if low else (2*a,2*a+b+c)
        value = ratio(top,bot)
        require(value==block[8 if low else 7], 'counts.metric')
        margin = bound-value if low else value-bound
        if low:
            needed = max(0, b-(bound.numerator*bot)//bound.denominator)
        else:
            needed = max(0,-(-(bound.numerator*bot)//(2*bound.denominator))-a)
        require((needed==0)==(margin>=0), 'counts.deficit')
        gaps.append(margin)
        scores.append(value)
        fields = (LEVELS[slot]+('_FPR' if low else '_F1'),'<=' if low else '>=',bound,*block[:4],top,bot,
                  value,margin,margin>=0,None if low else needed,needed if low else None)
        expect(tables,'metrics.csv',key+(code,),fields)
    common = min(gaps[3:8])
    statuses = tuple(min(gaps[j],common)>=0 for j in range(3))
    margins = (min(gaps[0],common), min(gaps[8:]))
    acceptance = (*statuses,margins[1]>=0,*map(str,margins))
    for lev,row in zip(LEVELS,levels,strict=True):
        expect(tables,'raw.csv',key+(lev,),(*row,*acceptance))
    expect(tables,'summary.csv',key,(*scores[:8],*acceptance))
    expect(tables,'type.csv',key,(good,numbers[8],Fraction(good,numbers[8]) if numbers[8] else None,
                                  predicted,numbers[24]))
    return Snapshot(tuple(numbers),good,acceptance)


def extract_baseline(tables,key):
    # Free interval TN is undefined and must be empty on disk. Its vector slot is the technical zero.
    numbers = []
    for i,lev in enumerate(LEVELS):
        fields = tables['raw.csv'][key+(lev,)]
        numbers.extend(uint(v) for v in fields[:3])
        numbers.append(0 if i<3 else uint(fields[3]))
    numbers.append(uint(tables['raw.csv'][key+('audit',)][4]))
    return numbers,uint(tables['type.csv'][key][0])


def check_record(cell, obj):
    v = cell.vector
    require(type(obj['accept']) is dict and
            canonical(obj['accept'])==canonical(dict(zip(FLAGS,cell.flags,strict=True))), 'json.accept')
    require(all(nat(obj[k]) for k in ('pairs','type_correct','type_denominator','predicted')) and
            obj['pairs']==sum(v[16:20]) and obj['type_denominator']==v[8] and obj['predicted']==v[8]+v[9],
            'json.counts')
    require(valid_hash(obj['coords']) and valid_hash(obj['observations']), 'json.aggregate_hash')


def measure_group(bundle, prefix, methods):
    tables = {file:read_csv(bundle[prefix+file].data,file) for file in COLUMNS}
    rows = sum(len(records) for records in tables.values())
    cells = sum(len(COLUMNS[name])*len(records) for name,records in tables.items())
    keys = ('ref61-raw','ref61-rule53') if methods is None else sorted(methods)
    result = {}
    for tag in keys:
        series = result[tag] = {}
        if methods is not None:
            require(set(methods[tag])==set(SCOPES), 'json.scopes')
        for scope in SCOPES:
            scheme,part = scope.split('.')
            micro = None if methods is None else methods[tag][scope]
            if micro is not None:
                require(len(micro['details'])==len(micro['folds'])==5, 'json.folds')
            slices = []
            for idx,fold in enumerate(FOLDS):
                key = (tag,scheme,part,fold)
                if methods is None:
                    numbers,good = extract_baseline(tables,key)
                else:
                    obj = micro if idx==5 else micro['details'][idx]
                    numbers, good = obj['total'],obj['type_correct']
                    require(type(numbers) is list, 'json.vector')
                    if idx<5:
                        require(canonical(micro['folds'][idx])==canonical(numbers), 'json.details')
                value = reconstruct(tables,key,numbers,good)
                if methods is not None:
                    check_record(value,obj)
                slices.append(value)
            target = slices[-1]
            combined = tuple(map(sum,zip(*(row.vector for row in slices[:5]),strict=True)))
            require(combined==target.vector and sum(row.correct for row in slices[:5])==target.correct,
                    'micro.sum')
            require(target.population()==GOLD, 'micro.population')
            if micro is not None:
                require(nat(micro['passed_folds']) and
                        micro['passed_folds']==sum(s.flags[0] for s in slices[:5]), 'micro.passed_folds')
            series[scope] = tuple(slices)
    require(not any(tables.values()), 'csv.unexpected')
    for series in result.values():
        for s in SCHEMES:
            for k in range(5):
                require(series[s+'.C'][k].population()==series[s+'.T'][(k+1)%5].population(), 'fold.rotation')
    return result,rows,cells


def verify_bundle(bundle, family, run, complete, seal):
    """Every calculation uses bytes captured once. No filesystem reads in this function."""
    guard(family,run,complete)
    prior = definitions(bundle)
    done,chosen,stamps,count = records(bundle,family,run,complete,prior)
    ref,r0,c0 = measure_group(bundle,'base/',None)
    study,r1,c1 = measure_group(bundle,'csv/',done['methods'])
    anchor = ref['ref61-rule53']
    require(study['rule53']==anchor, 'baseline.reference')
    for series in list(ref.values())+list(study.values()):
        for scope in SCOPES:
            for left,right in zip(series[scope],anchor[scope],strict=True):
                require(left.population()==right.population(), 'baseline.population')
    nested = f'rule53-{family}-nested'
    matched = 0
    for scope in SCOPES:
        for k,j in enumerate(chosen['nested'][scope.split('.')[0]]):
            other = label(family,j)
            if other in study:
                require(study[nested][scope][k]==study[other][scope][k], 'choice.published_fold')
                require(canonical(done['methods'][nested][scope]['details'][k])==
                        canonical(done['methods'][other][scope]['details'][k]), 'choice.published_details')
                matched += 1
    # Preserve scope labels; do not calculate a ranking or sum populations across parts.
    flags = {}
    for tag,series in (*ref.items(),*study.items()):
        flags[tag] = {scope:''.join('1' if v else '0' for v in series[scope][-1].flags[:4]) for scope in SCOPES}
    checks = dict(groups=24*(len(study)+len(ref)), csv_rows=r0+r1, csv_fields=c0+c1,
                  series_method_count=len(study), baseline_methods=len(ref), same_rule53_groups=24,
                  nested_recheck_if_published=matched, thresholds_per_group=14,
                  complete_vectors=24*len(study), baseline_vectors=24*len(ref))
    fs_ok = stamps['filesystem_order'] and stamps['plan_file_before_start']
    return dict(
        schema='integrity65-v1', family=family, run=run,
        result='verified_aggregates' if fs_ok else 'review_filesystem_time',
        contractual_acceptance=None, independent_holdout=False,
        controller_sha256=seal, registration_sha256=REGISTRATION,
        chain={k:bundle[k].digest for k in ('plan','registration','start','choice','complete')},
        declared_baseline=prior, baseline_csv={k:bundle['base/'+k].digest for k in COLUMNS},
        series_csv=done['files'], utc=stamps, checks=checks,
        selected=dict(fixed=label(family,chosen['fixed']),nested=nested,options=count),
        micro_bit_order=['D','D_with_one','D_with_IoU','M1_M6'],micro_bits=flags,
        one_to_one='План и шаблон совпадают. D1.1 проверяет F1 уровня one при пороге 1/2. '
                   'Для IoU используются D1.IoU и M1 с порогами F1 соответственно 1/2 и 11/20.',
        limits=[
            'Сверены числовые агрегаты, ссылки и записанные времена. Внешней метки доверенного времени нет.',
            'Ссылка PRIOR сопоставлена по идентификатору. Первичный JSON baseline не открывался.',
            'Не проверены источники обучения, координаты, алгоритм сопоставления на текстах и происхождение прогнозов.',
            'Декларация выбора по C проверена структурно. Матрицы, параметры, рейтинг и исключение T не воспроизводились.',
            'Контрольная сумма не является электронной подписью или подтверждением договора.',
        ])


def audit(family,run,complete):
    bundle,seal = capture(family,run,complete)
    return verify_bundle(bundle,family,run,complete,seal)


def emit(name, payload):
    require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,117}\.json',name) and
            not PureWindowsPath(name).is_reserved(), 'output.name')
    path = HERE/name
    require(not path.is_symlink() and path.resolve()==path, 'output.path')
    if path.exists():
        require(read(path).data==payload, 'output.occupied')
    else:
        with path.open('xb') as f:
            require(f.write(payload)==len(payload), 'output.write')
        require(read(path).data==payload, 'output.readback')
    return sha(payload)


def main():
    parser = argparse.ArgumentParser(description='Check one externally pinned complete W65 aggregate release.')
    parser.add_argument('--family',required=True)
    parser.add_argument('--run',required=True)
    parser.add_argument('--complete',required=True,help='Independent SHA-256 of complete.json')
    parser.add_argument('--out',help='Optional new JSON basename under the controller folder')
    args = parser.parse_args()
    pin = args.complete.lower()
    report = audit(args.family,args.run,pin)
    target = args.out or f'{args.family}-{args.run}-{pin[:12]}.json'
    signed_bytes = canonical(report)
    checksum = emit(target, signed_bytes)
    print(checksum,target,sep='  ')
    print(report['result'])
    return 0 if report['result']=='verified_aggregates' else 3


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        message = str(exc) if isinstance(exc, Failure) else type(exc).__name__
        print('integrity65 blocked',message,file=sys.stderr)
        raise SystemExit(2)
