"""Choose between frozen development policies, never read acceptance receipts.

The same criterion gets applied before all new blind trials. Repeated trials
do not create an independent estimate. No threshold of the official protocol
is changed by this auxiliary ranking.
"""
import argparse,json,math,re
from pathlib import Path
from tools.scoreboard38 import REPORT,export,concise
from spanver.fact38 import checksum

WEIGHTS={'train':.27,'domain':.21,'val':.27,'challenge':.115,'contrast':.085,'authored':.05}
def pos(x):return max(0.,x)
def value(total):
    s,t,a=[total[k]['f1']for k in ('span','token','answer')]
    positive=sum(pos(total[k]['fpr']-.35)for k in ('token','answer','candidate'))
    miss=sum(pos(total[k]['fpr']-.4)for k in ('token','answer','candidate'))
    low=pos(.5-t)+pos(.5-a)
    return s+.24*t+.14*a+.25*min(s,.53)-positive*.52-1.8*miss-.88*low

def slack(c):
    return min(c['token']['f1']-.5,c['answer']['f1']-.5,
        *(.4-c[k]['fpr']for k in ('answer','token','candidate')))

def measure(row):
    observed={k:v['M']['total']for k,v in row.items()}
    if 'domain'not in observed:observed['domain']=observed['train']
    assert all(k in observed for k in WEIGHTS)
    score={k:value(observed[k])for k in WEIGHTS}
    primary=['train','domain','val']
    stability=min(value(row['train'][k]['total'])for k in ('T','C','M'))
    rank=sum(WEIGHTS[k]*score[k]for k in WEIGHTS)
    worst=min(score[k]for k in primary)
    min_span=min(observed[k]['span']['f1']for k in primary)
    other=min(slack(observed[k])for k in primary)
    rank=.65*rank+.17*worst+.09*stability+.09*min_span-1.5*pos(-other)
    return dict(rank=rank,other=other,weak_span=min_span,stability=stability,local_scores=score,
                transfer='source held out'if 'domain'in row else 'no fitted head, reuse 551')
def select(tags,store):
    results={}
    files={}
    for tag in tags:
        assert re.fullmatch('(mixed|jury|fusion|geometry|scope|council|stitch|course|stage|rank|alignment|cross|register|vote|margin)-[a-z0-9-]+',tag)
        path=REPORT/(tag+'.json')
        meta=json.loads(path.read_bytes())
        k=meta.get('selection',meta.get('lock'))
        assert k==checksum(REPORT/(tag+'-selection.json'))
        files[path.name]=checksum(path)
        selected=meta.get('selected',meta.get('chosen',{}))
        for arm in sorted(set(selected.values())):
            table=meta['results'][arm]
            if not set(WEIGHTS)-{'domain'}<=set(table):continue
            if 'domain'not in table:
                selection=json.loads((REPORT/(tag+'-selection.json')).read_bytes())
                assert 'readouts'in selection and not selection['readouts']
            results[tag+'/'+arm]=measure(table)
    order=sorted(results,key=lambda k:(-results[k]['rank'],k))
    assert order
    for key in order[:8]:
        r=results[key]
        print(key,*(round(r[k],4)for k in ('rank','other','weak_span','stability')),flush=True)
    out=dict(files=files,source=checksum(__file__),weights=WEIGHTS,profiles=results,order=order,
             mode='Development only. Absolute rank is not a quality metric. Val selected profiles and fixed controls only. Hardest non-span task slack and weakest span F1 over train OOF, source-excluded train and val.')
    if store:
        assert re.fullmatch('[a-z0-9-]+',store)
        target=REPORT/('frontier-'+store+'.json')
        if target.exists():raise FileExistsError(target)
        print('saved',export(target,out))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tags',nargs='+')
    p.add_argument('--store')
    select(**vars(p.parse_args()))
