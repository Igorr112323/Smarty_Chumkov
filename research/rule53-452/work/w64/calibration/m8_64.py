"""M8 inside an already authorized single evaluation. No registry reads, fits or network.

The owner process provides existing training and open-validation lists, the exact
archive, and a host release lock. The isolated child only sees the two necessary
text fields for each mechanical mixture. The sealed directory is write-once.
"""
from __future__ import annotations
from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path, PurePosixPath, PureWindowsPath
import hashlib
import io
import json
import math
import os
import re
import stat
import subprocess
import sys
import time
import unicodedata
import zipfile
import zlib
if __package__:
    from . import imaginary64
else:
    import imaginary64

HERE = Path(__file__).resolve().parent
W = HERE.parent
BASE = W.parent.parent
ROOT = BASE/'work/repo'
PRIOR = BASE/'outputs/wave63/runtime/spanver-0.4.0.zip'
WORKER = HERE/'m8worker.py'
REG = 'c342ee98c75fe7192d44809b191bca0711422b060d346c3ad9707f3ec0e370d9'
CAL = '865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
MIX = '3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4'
EVIDENCE = '4dffbd4840e2cf213ad515ba2aa5b001b27c76aeac8b0855beca488e400f428a'
HISTORY = '062f190d6e94dc41aaa50b47049a1382ed01aafd886740625de122e46452b220'
QUALITY = '6f96c3638f2ff38091cd6ea9e7af95788f6aba29b995811582b3504013007d45'
BOUND = F(3,20)
GRID = tuple(F(i,4) for i in range(5))
NAMES = ('validation','leave_one_mixture_out','leave_one_source_group_out')
CODE = ('m8_64.py','m8worker.py','imaginary64.py','tests64.py')


class AuditError(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise AuditError(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def blob(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(Path(path).read_bytes())


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path,x):
    require(HERE in path.resolve().parents and path==path.resolve(), 'unsafe_output')
    with path.open('xb') as f:
        f.write(blob(x)+b'\n')
        f.flush()
        os.fsync(f.fileno())
    return digest(path)


def exact(q):
    return F(str(q))


def valid_path(p):
    p=Path(p).absolute()
    require(p==p.resolve(strict=True) and BASE in p.parents and p.is_file() and not p.is_symlink(), 'unsafe_input')
    return p


def identity(x,y):
    """The published curve is the identity. Prove it is still the unique LOO optimum."""
    require(len(x)==len(y) and len(x)>=3,'observation_count')
    ss=len(x)*sum(u*u for u in x)-sum(x)**2
    residuals=[a-b for a,b in zip(x,y,strict=True)]
    sse=sum(v*v for v in residuals)
    eq0=sum(residuals)
    eq1=sum(a*b for a,b in zip(x,residuals,strict=True))
    require(ss>0, 'zero_signal_variance')
    require(sse==0 and eq0==0 and eq1==0, 'nonidentity_leaveout')
    return dict(n=len(x),determinant=str(ss),SSE=str(sse),sum_residuals=str(eq0),sum_x_residuals=str(eq1))


def leaveouts(rows):
    require(len(rows)==60 and len({r['group'] for r in rows})==12, 'loo_structure')
    pairs=[(r['group'],r['raw'],r['target']) for r in rows]
    def proof(seq,n):
        require(len(seq)==n, 'loo_size')
        return identity([p for _,p,_ in seq],[t for _,_,t in seq])
    all_points=proof(pairs,60)
    single=[proof(pairs[:j]+pairs[j+1:],59) for j in range(len(pairs))]
    by_group=[proof([z for z in pairs if z[0]!=a],55) for a in sorted({r[0] for r in pairs})]
    return dict(complete=all_points,single=single,groups=by_group,distinct_subsets=1+len(single)+len(by_group),
                excluded_observations=60,excluded_group_observations=60,local_fit=False)


def units(text):
    return [re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
            for s in re.findall(r'[^.!?\n]+[.!?]?',text) if s.strip()]


def observe(label, i, target, text, doc, calibration):
    src=set(units(doc))
    response=units(text)
    require(response and src,'empty_mixture')
    count=sum(x not in src for x in response)
    signal=F(count,len(response))
    ref,meta=calibration.estimate(text,doc)
    require(meta['ai_share_raw']==float(signal) and meta['ai_share_validation_accepted'] and
            meta['ai_share_calibrated'] and meta['ai_share_estimator']=='lexical' and
            ref==round(float(signal),4), 'reference_signal')
    return dict(role=label,group=i,target=target,raw=signal,answer=text,document=doc,total=len(response),
                new=count,expect=ref,components=response)


def repetitions(rows):
    """Count recurrence of normalized sentence values. Do not expose any values or passage IDs."""
    g={k:Counter(s for r in rows if r['group']==k for s in r['components']) for k in {r['group'] for r in rows}}
    c=Counter(s for r in rows for s in r['components'])
    same,within,other=0,0,0
    for r in rows:
        local=Counter(r['components'])
        for s in r['components']:
            same += c[s]>local[s]
            within += g[r['group']][s]>local[s]
            other += c[s]>g[r['group']][s]
    return dict(units=sum(c.values()),distinct_normalized=len(c),also_in_another_mixture=same,
                also_in_other_mixture_same_group=within,also_outside_group=other)


def separation(roles,quality):
    docs,pairs,ids=[],[],[]
    for role,rows in roles.items():
        require(all(r.get('split')==role for r in rows),'source_split')
        docs.append(set().union(*(quality.document_keys(r) for r in rows)))
        pairs.append({quality.pair_key(r) for r in rows})
        ids.append({r['pair_id'] for r in rows})
        require(len(rows)==len(ids[-1]),'duplicate_source_id')
    result=dict(common_doc_keys=len(set.intersection(*docs)),common_pair_keys=len(set.intersection(*pairs)),
                common_pair_ids=len(set.intersection(*ids)))
    require(not any(result.values()),'overlapping_sources')
    return result


def check_files():
    require(__debug__ and sys.version.split()[0]=='3.12.14','host_python')
    require(HERE==Path('F:/Smarty_Chumkov_work/work/w64/calibration'),'path')
    require(digest(HERE/'registration.json')==REG,'registration')
    r=read(HERE/'registration.json')
    for p,k in [(HERE/'plan.md','plan'),(W/'plan.md','base'),(W/'review/plan.md','review'),
                (W/'registration.json','registration'),(BASE/'outputs/wave63/REQUIREMENTS.md','requirements'),
                (Path(sys.executable),'python312'),(Path(os.environ['PY10']),'python310'),
                (BASE/'work/w63/code/checkmix63.py','former')]:
        require(digest(p)==r[k], 'input_'+k)
    for name,value in r['inputs'].items():
        require(digest(ROOT/name)==value, 'input_'+Path(name).name)
    require(digest(ROOT/'tools/data_quality.py')==QUALITY,'quality_source')
    require(digest(ROOT/'data/share_calibration_evidence.json')==EVIDENCE,'ci_receipt')
    require(digest(ROOT/'spanver/share_calibration.json')==CAL,'share_config')
    marker=read(HERE/'code.json')
    actual={p:digest(HERE/p) for p in CODE}
    require(marker['scripts']==actual and marker['registration']==REG,'component_integrity')
    return r,actual


def product_inputs():
    """Use original functions only, without any registry or CLI invocation."""
    old=sys.path[:]
    sys.path.insert(0,str(ROOT))
    try:
        from tools import calibrate_ai_share as oldgen, make_calibration as make, data_quality as quality
        from spanver import share_calibration as calibration
    finally:
        sys.path[:]=old
    for comp,path in [(oldgen,'tools/calibrate_ai_share.py'),(make,'tools/make_calibration.py'),
                      (quality,'tools/data_quality.py'),(calibration,'spanver/share_calibration.py')]:
        require(Path(comp.__file__).resolve()==ROOT/path,'unexpected_origin')
    require(oldgen.share_calibration is calibration and calibration.FILE.resolve()==ROOT/'spanver/share_calibration.json',
            'reference_curve_location')
    require(oldgen.GROUPS=={'train':12,'val':6} and oldgen.COUNT==40 and tuple(map(exact,oldgen.SHARES))==GRID,
            'mixture_protocol')
    return oldgen,quality,calibration


def metadata():
    cfg=read(ROOT/'spanver/share_calibration.json')
    receipt=read(ROOT/'data/share_calibration_evidence.json')
    require(receipt['config_sha256']==CAL and cfg['source_mixtures_sha256']==MIX,'calibration_lineage')
    require(cfg['training_source']['run_id']==receipt['provenance']['run_id']=='47249260028','receipt_run')
    require(cfg['training_source']['sha']==receipt['provenance']['sha'],'configuration_source')
    require(receipt['independent_repeat_exact_match'] and receipt['independent_repeat_process'],'ci_repeat')
    require(cfg['ai_origin_ground_truth'] is False and cfg['validation_accepted'] is True and
            cfg['signal_schema']=='sentence-copy-novelty-v1' and cfg['contract_backend']=='lexical' and
            cfg['accepted_backends']=={'lexical':True,'model':False},'accepted_scope')
    curve=cfg['curves']['lexical']
    require(curve=={'method':'bounded-affine-least-squares-v1','slope':1.0,'intercept':0.0,'observations':60},
            'published_curve')
    return cfg,receipt


def construct(roles, official):
    generator,quality,calibration=product_inputs()
    cfg,receipt=metadata()
    keys=separation(roles,quality)
    if official:
        require([len(v) for v in roles.values()]==[2584,150], 'source_size')
    grouped={}
    for role,rows in roles.items():
        with redirect_stdout(io.StringIO()):
            grouped[role]=generator.mixtures(rows,role)
    stream=hashlib.sha256()
    obs={}
    for role,rows in grouped.items():
        require(len(rows)==5*generator.GROUPS[role],'mixture_count')
        obs[role]=[]
        for index,r in enumerate(rows):
            # Newline serialization and key order are the original CI recipe.
            r['text']='\n'.join(c['text'] for c in r['components'])
            r['serialization']='newline preserves every sampled source unit, including punctuation-free terminals'
            r['lexical']=calibration.copy_novelty(r['text'],r['document'])
            stream.update((json.dumps(dict(r,split=role),ensure_ascii=False)+'\n').encode('utf8'))
            n=r['n_response']+r['n_document']
            target=F(r['n_response'],n)
            require(4<=n<=40 and n%4==0 and target==exact(r['share'])==GRID[index%5] and
                    r['group']==role+'-'+str(index//5) and len(r['components'])==n and
                    sum(c['source']=='response' for c in r['components'])==r['n_response'], 'mixture_shape')
            z=observe(role,index//5,target,r['text'],r['document'],calibration)
            require(z['total']==n and float(z['raw'])==r['lexical'],'serialization')
            obs[role].append(z)
    data_sha=stream.hexdigest()
    if official:
        require(data_sha==MIX, 'original_mixture_digest')
    else:
        require(data_sha!=MIX and set(v['total'] for r in obs.values() for v in r)=={12,40},'fictional_pools')
    proof=leaveouts(obs['train'])
    comparators={}
    if official:
        historical=BASE/'outputs/evidence/calibration.json'
        require(digest(historical)==HISTORY, 'historical_evidence')
        archived=read(historical)
        require(archived['source_sha']==MIX and archived['config_sha']==CAL, 'historical_files')
        for name,role,field in zip(NAMES,['val','train','train'],
                                  ['val_max_error','loo_max_error','source_group_loo_max_error'],strict=True):
            old=generator.errors(grouped[role],cfg['curves']['lexical'],'lexical')
            require(archived['details'][name]==old, 'historical_loo_values')
            errors=[x['absolute_error'] for x in old]
            maximum=max(errors)
            require(maximum==archived['summary'][name]['max_error']==receipt['backends']['lexical'][field],
                    'historical_loo_maximum')
            comparators[name]=dict(n=len(old),max_float=maximum)
    common=len({s for x in obs['train'] for s in x['components']}&{s for x in obs['val'] for s in x['components']})
    source=dict(protocol_source='original-90' if official else 'fictional-90', stream=data_sha,
                rows={s:len(rows) for s,rows in roles.items()},groups=generator.GROUPS,
                separation=keys,common_normalized_sentences=common,
                repetition={s:repetitions(rows) for s,rows in obs.items()},
                unit_distributions={s:dict(Counter(r['total'] for r in rows)) for s,rows in obs.items()},
                curve=cfg['curves']['lexical'],config_sha256=CAL,ci_receipt_sha256=EVIDENCE,
                ci_run_id=cfg['training_source']['run_id'],calibration_observations=proof,prior=comparators)
    for profile,i,k,a,d in imaginary64.fictional():
        obs.setdefault(profile,[]).append(observe(profile,i,F(k,4),a,d,calibration))
    require(list(obs)==['train','val',*imaginary64.PROFILES] and
            all(len(obs[n])==60 for n in imaginary64.PROFILES), 'fictional_count')
    return obs,source


def equal_hash(x,y):
    require(type(y) is str and re.fullmatch('[0-9a-f]{64}',y.lower()) and x==y.lower(),'digest_mismatch')


def unpack(out, path, known, name, official):
    data=valid_path(path).read_bytes()
    equal_hash(sha(data),known)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        require(1<=len(infos)<2000 and sum(f.file_size for f in infos)<128*1024**2,'zip_limits')
        files={}
        for f in infos:
            n=f.filename
            require(n.isascii() and not (f.flag_bits&1) and not stat.S_ISLNK(f.external_attr>>16)
                    and re.fullmatch(r'[a-zA-Z0-9_./-]+',n) and
                    all(p and p==p.rstrip('.') and not PureWindowsPath(p).is_reserved() for p in n.split('/'))
                    and (n.startswith('spanver/') or n in {'README.txt','SHA256SUMS.txt'}),'zip_entry')
            files[n]=z.read(f)
        require(len({n.lower() for n in files})==len(infos),'zip_duplicate')
    manifest=files['SHA256SUMS.txt']
    listed={}
    for row in manifest.decode('ascii').splitlines():
        h,n=row.split('  ',1)
        require(n not in listed,'manifest_duplicate')
        listed[n]=h
    require(listed=={n:sha(data) for n,data in files.items() if n!='SHA256SUMS.txt'},'manifest')
    require(listed['spanver/share_calibration.json']==CAL and
            listed['spanver/share_calibration.py']==digest(ROOT/'spanver/share_calibration.py'),'curve')
    paths=[n for n in files if n=='spanver/compact63.dat' or re.fullmatch(r'spanver/model64\.(bin|int|json)\.z',n)]
    require(len(paths)==1 and (paths[0]!='spanver/compact63.dat')==official,'weight_format')
    model=files[paths[0]]
    raw=zlib.decompress(model)
    if not official:
        require(sha(model)=='c4f423bdf6770f60173b84e69f80e45d4490629fa8a34c813f8b377cc5d87513'
                and len(model)==210 and name=='Q-18651','former_weights')
    app=out/'app'
    app.mkdir()
    for n,b in files.items():
        p=app/n
        require(app in p.resolve().parents and p.resolve()==p,'destination')
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open('xb') as target:
            target.write(b)
        require(digest(p)==sha(b),'extracted')
    expected=dict(python='3.10.11',version='0.4.1' if official else '0.4.0',name=name,
                  module=listed['spanver/product.py'],model=sha(model),numeric=sha(raw) if official else None,
                  calibration=CAL,size=len(model))
    report=dict(sha256=sha(data),zip_bytes=len(data),within_600000=len(data)<=600000,files=len(files),
                manifest=sha(manifest),weights=paths[0],unpacked_weight_bytes=len(raw),unpacked_weight_sha256=sha(raw),
                product=expected)
    return expected,report


FLAGS=('accepted','calibrated','non_authorship','lexical','schema','unit','backend','lengths')


def check_one(row, output):
    for key in ['estimate','raw']:
        value=output.get(key)
        require(type(value) in (float,int) and math.isfinite(value) and 0<=value<=1,'range_'+key)
    for key in FLAGS:
        require(output.get(key) is True,'metadata_'+key)
    require(type(output.get('verify_ns')) is int and output['verify_ns']>0,'worker_timer')
    require(output['raw']==float(row['raw']) and output['estimate']==row['expect'],'signal_disagreement')


def align(rows,journal,expected):
    require(len(journal)==len(rows)+2 and journal and journal[0]['event']=='worker'
            and journal[-1]['event']=='end' and journal[-1]['n']==len(rows),'incomplete_journal')
    require(all(journal[0]['proof'][k]==v for k,v in expected.items()),'worker_provenance')
    for i,(r,y) in enumerate(zip(rows,journal[1:-1],strict=True)):
        require(y['event']=='observation' and y['index']==i,'observation_index')
        check_one(r,y)
        r.update(estimate=exact(y['estimate']),number=y['estimate'],verify_ns=y['verify_ns'])


def summarize(rows):
    n=len(rows)
    require(n>0,'empty_slice')
    q=[r['estimate']-r['target'] for r in rows]
    raw=[abs(r['raw']-r['target']) for r in rows]
    float_max=max(abs(r['number']-float(r['target'])) for r in rows)
    errs=list(map(abs,q))
    exceed=sum(x>BOUND for x in errs)
    return dict(n=n,mean_target=str(sum(r['target'] for r in rows)/n),
                mean_estimate=str(sum(r['estimate'] for r in rows)/n),
                mean_signal=str(sum(r['raw'] for r in rows)/n),max_error=str(max(errs)),
                max_error_float=float_max,max_signal_error=str(max(raw)),
                bias=str(sum(q)/n),mae=str(sum(errs)/n),above=exceed,above_fraction=str(F(exceed,n)),
                within=not exceed and float_max<=float(BOUND),signal_within=max(raw)<=BOUND,
                unit_count=sum(r['total'] for r in rows),noncopy_units=sum(r['new'] for r in rows))


def by_step(rows):
    return dict(total=summarize(rows),steps={str(q):summarize([r for r in rows if r['target']==q]) for q in GRID})


def collisions(rows):
    grouped={}
    for r in rows:
        key=(r['answer'],r['document'])
        grouped.setdefault(key,[]).append((r['target'],r['estimate']))
    widths=[]
    for group in grouped.values():
        require(len({v for _,v in group})==1,'non_deterministic_estimate')
        targets=[q for q,_ in group]
        widths.append(max(targets)-min(targets))
    return dict(distinct_inputs=len(grouped),conflicting_input_classes=sum(x>0 for x in widths),
                records_in_conflict=sum(len(g) for g,x in zip(grouped.values(),widths,strict=True) if x>0),
                necessary_max_error_at_least=str(max(widths)/2))


def contrast(rows):
    s=by_step(rows)
    endpoints=[]
    constants=0
    for i in range(12):
        g=[r for r in rows if r['group']==i]
        require(tuple(r['target'] for r in g)==GRID,'contrast_grid')
        endpoints.append(g[-1]['estimate']-g[0]['estimate'])
        constants+=len({r['estimate'] for r in g})==1
    s.update(groups=len(endpoints),constant_groups=constants,mean_end_delta=str(sum(endpoints)/len(endpoints)),
             collisions=collisions(rows))
    return s


def assess(obs,source,official):
    results={}
    for name,role in zip(NAMES,['val','train','train'],strict=True):
        stats=by_step(obs[role])
        if official:
            past=source['prior'][name]
            require(past['n']==stats['total']['n'] and past['max_float']==stats['total']['max_error_float'],
                    'history_disagreement')
        results[name]=stats
    passes=[z['total']['within'] for z in results.values()]
    diagnostic={p:contrast(obs[p]) for p in imaginary64.PROFILES}
    return dict(scope='mechanical sentence-source mixtures',confusion_matrix=None,authorship_verified=False,
                limit=str(BOUND),protocol_passed=all(passes[:2]) if official else None,
                all_ci_gates=all(passes) if official else None,mechanical=results,
                synthetic_only=diagnostic,synthetic_collisions=collisions([r for p in diagnostic for r in obs[p]]))


def lock_contains(obj):
    if type(obj) is str:
        yield obj
    if type(obj) is dict:
        for v in obj.values():
            yield from lock_contains(v)
    if type(obj) is list:
        for v in obj:
            yield from lock_contains(v)


def checkout(path,sha256,name,zip_sha,script_sha):
    data=valid_path(path).read_bytes()
    equal_hash(sha(data),sha256)
    values=set(lock_contains(json.loads(data)))
    require(name in values and zip_sha.lower() in {x.lower() for x in values}
            and script_sha in {x.lower() for x in values},'freeze_entries')


def invoke(out,obs,expected):
    records=[r for rows in obs.values() for r in rows]
    request=blob(dict(expected=expected,pairs=[[r['answer'],r['document']] for r in records]))
    cmd=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(WORKER)]
    env=dict(os.environ,TMP=str(out),TEMP=str(out),TMPDIR=str(out))
    begin=time.perf_counter_ns()
    process=subprocess.run(cmd,cwd=out,env=env,input=request,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=1200)
    elapsed=time.perf_counter_ns()-begin
    save(out/'execution.json',dict(exitcode=process.returncode,wall_ns=elapsed,stdout=len(process.stdout),
                                   stderr=len(process.stderr),requested=len(records)))
    require(process.returncode==0 and not process.stdout and not process.stderr,'worker_failed')
    jr=[json.loads(line) for line in (out/'observations.jsonl').read_bytes().splitlines()]
    align(records,jr,expected)
    times=sorted(r['verify_ns'] for r in records)
    require(0<sum(times)<=elapsed,'inconsistent_clocks')
    return dict(worker=jr[0]['proof'],hashes=jr[-1],product_calls=len(times),process_ns=elapsed,
                total_verify_ns=sum(times),max_verify_ns=times[-1],median_low_ns=times[(len(times)-1)//2],
                non_contract_latency=True)


def _evaluate(out,roles,path,pin,name,lock=None,lock_pin=None,tests=None):
    official=out==HERE/'confirmation'
    require(official or (out.parent==HERE and re.fullmatch(r'rehearsal[0-9]{2}',out.name)),'output_name')
    require(out==out.resolve() and not out.exists(),'write_once')
    out.mkdir()
    begin=time.perf_counter_ns()
    status=dict(utc=now(),official=official,accepted_procedure=False,protocol_passed=None,all_ci_gates=None)
    try:
        registration,codes=check_files()
        if official:
            checkout(lock,lock_pin,name,pin,codes['m8_64.py'])
            require(metadata()[0]['approved_data_manifest_sha256']==digest(ROOT/'data/frozen_manifest.json'),
                    'approved_manifest')
        else:
            require(path==PRIOR and pin==registration['baseline'] and name=='Q-18651' and tests,'rehearsal')
            require(tuple(roles.values())==imaginary64.sandbox_pools(),'fictional_inputs_required')
        save(out/'initial.json',dict(utc=now(),registration=REG,codes=codes,code_file=digest(HERE/'code.json'),
                                      archive=pin,release_lock=lock_pin,model=name,official=official,tests=tests))
        expected,archive=unpack(out,path,pin,name,official)
        save(out/'archive.json',archive)
        obs,source=construct(roles,official)
        save(out/'source.json',source)
        timer=invoke(out,obs,expected)
        save(out/'timer.json',timer)
        result=assess(obs,source,official)
        save(out/'metrics.json',result)
        require(check_files()==(registration,codes) and digest(path)==pin.lower(),'end_provenance')
        if official:
            checkout(lock,lock_pin,name,pin,codes['m8_64.py'])
        status.update(accepted_procedure=True,protocol_passed=result['protocol_passed'],
                      all_ci_gates=result['all_ci_gates'],archive_sha256=pin,product_calls=timer['product_calls'],
                      counts={k:x['total'] for k,x in result['mechanical'].items()},
                      synthetic={k:x['total'] for k,x in result['synthetic_only'].items()})
    except Exception as exc:
        status.update(failure=str(exc) if isinstance(exc,AuditError) else type(exc).__name__)
    status.update(finished=now(),elapsed_ns=time.perf_counter_ns()-begin,
                  evidence={f.name:digest(f) for f in sorted(out.iterdir()) if f.is_file()})
    check=save(out/'summary.json',status)
    return dict(status,report=f'calibration/{out.name}/summary.json',report_sha256=check)


def confirm(train_rows,val_rows,zip_path,zip_sha256,release_lock,release_lock_sha256,model_name):
    """Exactly once in the release process, using its already-loaded open rows."""
    try:
        return _evaluate(HERE/'confirmation',{'train':train_rows,'val':val_rows},Path(zip_path),
                         zip_sha256,model_name,Path(release_lock),release_lock_sha256)
    except Exception as exc:
        return dict(official=True,accepted_procedure=False,protocol_passed=None,all_ci_gates=None,
                    failure=str(exc) if isinstance(exc,AuditError) else type(exc).__name__)
