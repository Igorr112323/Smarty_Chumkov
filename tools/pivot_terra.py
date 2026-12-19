"""Add public Russian entailment examples only to the claim model."""
import hashlib,json,gzip,zipfile,sys,subprocess
from collections import Counter
from pathlib import Path
from tools.pivot_prepare import cache,store,dump,read,OUT,rows
from tools.prec_inputs import Guard,row,norm,valid,opaque_isolation
from tools.pivot_fit import build
from spanver.pivot_features import profile,context
from spanver.pivot_score import score
URL='https://huggingface.co/datasets/RussianNLP/russian_super_glue/resolve/53cb9d7f38b34c308a2eea3f4797f9edc7947d8b/data/TERRa.zip'
SHA='fc7320210b5b6f7087615f13558868de55f46d5e0e365d9d82968c66e6e0dba7'
def prepare():
    f=OUT/'terra22.zip'
    if not f.exists() and '--download' in sys.argv:
        subprocess.run(['curl.exe','-fsSL','--max-time','100',URL,'-o',str(f)],check=True)
    assert hashlib.sha256(f.read_bytes()).hexdigest()==SHA
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as r:lm=json.load(r)
    guard=Guard()
    with zipfile.ZipFile(f) as archive:
        items=[json.loads(l) for l in archive.open('TERRa/train.jsonl')]
    grouped=Counter(norm(x['hypothesis']) for x in items)
    good=[];pool=[];reject=Counter()
    for x in items:
        a=x['hypothesis'].strip();d=x['premise'].strip()
        if grouped[norm(a)]>1 or len(a)<20 or len(d)<35:
            reject['duplicate_or_short']+=1;continue
        assert x['label'] in ('entailment','not_entailment')
        pos=x['label']=='not_entailment'
        if pos and norm(a) in norm(d):
            reject['conflict']+=1;continue
        r=row(d,a,[(0,len(a)-1,'Unconfirmed')] if pos else [],'terra22',str(x['idx']))
        if guard.accept(r) or guard.blocked(d):
            reject['related_or_bad']+=1;continue
        assert valid(r)
        good.append(r);pool.append([profile(a,context(d),lm),int(pos),'terra'])
    opaque_isolation(good,guard.f)
    store('terra-examples',good);store('terra',pool)
    info=dict(raw=len(items),accepted=len(good),rejected=reject,positives=sum(t[1] for t in pool),source_sha256=SHA)
    assert len(good)+sum(reject.values())==len(items)
    dump(OUT/'22-terra.json',info)
    print(info,flush=True)
def fit():
    extra=cache('terra');hard=cache('hard');features=cache('features')
    ds=rows();splits=read(OUT/'22-split.json')
    models={}
    for name,pool in [('terra',extra),('plus',hard+extra)]:
        models[name]=[build(r['train'],ds,features,pool,'extra') for r in splits]
        models[name].append(build(list(range(551)),ds,features,pool,'extra'))
    for tag in ('c','v','t'):
        bags=cache(tag)
        store('transfer-'+tag,{key:[score(p,*features[i],heads[k]) for k,i,p in bags] for key,heads in models.items()})
    dump(Path('tools/pivot_transfer_release.json'),{key:h[-1] for key,h in models.items()})
if __name__=='__main__':
    if '--cached' not in sys.argv:prepare()
    fit()
