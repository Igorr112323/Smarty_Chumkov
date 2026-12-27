"""Compare complete like-labelled runs of 0.3.0, keeping the limits actually present in each record."""
import sys,io,csv,json,math,statistics
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import sha,read,filehash,ensure,csvbytes,sat
OLD='0901fbc288e425da4f3897a03bf24c9aaf92d1937a09c3bf0fdccb441bd04604'
ARCHIVE='3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'
def parse(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def history(ev,table):
    key=ev/'audit/time62.csv'
    assert filehash(key)==OLD
    old=parse(key.read_bytes())
    assert len(old)==22
    prior=[x for x in old if x['zip_sha256']==ARCHIVE]
    timings=parse(csvbytes(table))
    current={x['scenario']:x for x in timings if x['arm']=='prior030'}
    new={x['scenario']:x for x in timings if x['arm']=='compact310'}
    assert len(prior)==len(current)==len(new)==11 and new.keys()==current.keys()=={p['scenario'] for p in prior}
    summary=[]
    for x in prior:
        name=x['scenario']
        a,b=current[name],new[name]
        assert a['zip_sha256']==ARCHIVE and all(a[n]==b[n] for n in ('doc_sha256','answer_sha256'))
        assert all(a[n]==x[n]==b[n] for n in ('answer_chars','document_chars'))
        values=json.loads(x['samples_seconds'],parse_float=F)
        assert len(values)==int(a['repeats'])==int(x['runs']) and all(v>0 for v in values)
        assert max(values)==F(x['max_seconds']) and statistics.median(values)==F(x['median_seconds'])
        first=F(x['cold_seconds'])
        for limit,scope,observed in [('internal_seconds','internal_pass',max(values)),('limit_seconds','warm_pass',max(values)),('limit_seconds','cold_pass',first)]:
            assert x[scope]==(str(observed<=F(x[limit])) if x[limit] else '')
        assert a['limit']==b['limit']
        if x['limit_seconds']:assert F(x['limit_seconds'])==F(a['limit'])
        summary.append(dict(scenario=name,answer=a['answer_chars'],document=a['document_chars'],previous_limit_s=x['limit_seconds'],
             previous_cold_s=x['cold_seconds'],previous_max_s=x['max_seconds'],previous_warm_flag=x['warm_pass'],
             new_limit_s=a['limit'],ref_cold_s=a['cold_s'],ref_max_s=a['warm_max_s'],ref_warm_pass=a['warm_pass'],
             compact_cold_s=b['cold_s'],compact_max_s=b['warm_max_s'],compact_warm_pass=b['warm_pass'],
             zip030=ARCHIVE,source='audit/time62.csv',source63='timing.csv'))
    check,=[x for x in summary if x['scenario']=='distinct-document-1000']
    assert check['previous_max_s']=='0.26247079999302514' and not check['previous_limit_s']
    assert check['ref_max_s']=='0.21337800001492724' and check['ref_warm_pass']=='False'
    assert check['compact_max_s']=='0.01988150001852773' and check['compact_warm_pass']=='True'
    return summary
def repeat(ev,src):
    out=[]
    for mode,count,total in [('events',256,38400),('folds',1188,654588)]:
        previous=read(ev/f'audit/check-{mode}.json')
        now=read(ev/f'audit/repeated-{mode}.json')
        sat([previous['utc'],now['utc']])
        assert previous==dict(now,utc=previous['utc'])
        assert now['response_groups']==count and now['public_pair_evaluations']==total
        assert now['predictor_calls']==0 and now['mode']==mode and now['formula']==read(ev/'audit/open.json')['approved']['tools/rule39.py']
        assert now['script']==filehash(src/'code/liveaudit63.py') and now['independent']==filehash(src/'code/recount63.py')
        out.append(dict(mode=mode,records=total,groups=count,hash=now['groups_hash'],predictor_calls=0,
                      original=previous['utc'],repeated=now['utc'],source=f'audit/repeated-{mode}.json'))
    return out
def publish(which):
    from collect63 import k,b,ev,w,copy,put
    if 'timing' in which:
        p=b/'evidence/timing.csv'
        assert filehash(p)==OLD
        assert filehash(w.parents[1]/'backup/resources.json')=='be7d645f197b5a14d9b53b11ca9580a94e6acc84fa6049e49d76ad43c308d8e4'
        assert read(w.parents[1]/'backup/resources.json')['files']['outputs/evidence/timing.csv']==[p.stat().st_size,OLD]
        copy(p,ev/'audit/time62.csv')
        data=history(ev,parse((k/'tables/timing.csv').read_bytes()))
        put(k/'tables/timing030.csv',csvbytes(data));print('Checked same 0.3.0',len(data))
    if 'repeated' in which:
        for mode in ('folds','events'):
            copy(w.parent/'recount63-01'/(mode+'.json'),ev/f'audit/repeated-{mode}.json')
        data=repeat(ev,w)
        put(k/'tables/recount.csv',csvbytes(data));print('Confirmed records',sum(x['records'] for x in data))
    if 'install' in which:copy(w/'code/earlier63.py',k/'tools/earlier63.py')
if __name__=='__main__':publish(sys.argv[1:])
