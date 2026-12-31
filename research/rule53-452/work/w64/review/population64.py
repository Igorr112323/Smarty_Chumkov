"""Verify scope. No loading or derivation of any replacement reference."""
from pathlib import Path
import sys,re,collections,os
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from flow64 import *
from data64 import v7
from spanver.evaluate import covered_tokens
from tools.rule39 import metrics as official
PUBLISHED=dict(commit='735172a0af234c1379d8635ccd96041cb58d3e12',profile='data/v7_working_token_product_profile.json',
   profile_blob='bb2d72224d39e309e023aa76995bcd19fe654f81',source='tools/v7_train_inputs.py',
   source_blob='389ff977de17d2f1a7e7139b2b78aa2648a41116',
   source_name='gold-qc',source_sha256='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9',
   reference_sha256='3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8',scope='historical v7 §12 only',
   token_confusion=[4431,4211,2965,9229],answer_confusion=[96,81,99,275],iou_confusion=[72,105,141,None])
def counts(rows):
    c=collections.Counter()
    for r in rows:
        a=r['model_output'];gold=[(x['start'],x['end']) for x in r['spans']]
        pairs=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
        by_rule={i for i,(l,h) in enumerate(pairs) if any(u<=l<=v or u<=h<=v for u,v in gold)}
        by_endpoint=covered_tokens(a,gold)
        assert by_rule==by_endpoint
        c.update(pairs=1,gold=len(gold),positives=int(bool(gold)),tokens=len(pairs),positive_tokens=len(by_rule),negative_tokens=len(pairs)-len(by_rule))
    d=official(rows,lambda r:[])
    assert d['token_level']['fn']==c['positive_tokens'] and d['token_level']['tn']==c['negative_tokens']
    assert d['span_strict']['fn']==c['gold'] and d['pair_existence']['fn']==c['positives']
    return dict(c)
def main():
    g,_,_,splits,groups,r=source_train()
    report=counts(g);reference=v7.digest(g)
    by={s:[counts([a for i,a in enumerate(g) if assignment[i]==k]) for k in range(5)] for s,assignment in splits.items()}
    for fold in by.values():
        for key,value in report.items():assert sum(z[key] for z in fold)==value
    assert reference=='bce08a933113c993a6092f5c9cb4d4143f0e81f5f32f71b3dd942d286cd58d41'
    assert reference!=PUBLISHED['reference_sha256']
    a,b,c,d=PUBLISHED['token_confusion']
    assert a+b+c+d==report['tokens']==20836
    assert report['positive_tokens']-a-c==b+d-report['negative_tokens']==102
    dest=D/'population.json'
    lock(dest,dict(utc=now(),registration=sha(D.parent/'registration.json'),code=sha(Path(__file__)),
       current_train=r['receipt']['training_data_sha256']['train.jsonl'],current_core_reference=reference,
       historical=PUBLISHED,measured=report,folds=by,positive_difference=102,
       use='The two denominators differ. No row-wise attribution and no change to the scoring reference.'))
    print('Population',report,sha(dest),now())
if __name__=='__main__':main()
