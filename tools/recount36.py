"""Read the local series 36 audit ZIP and check every dev counter with frozen train labels."""
from pathlib import Path
import csv
import hashlib
import json
import sys
import zipfile
from spanver.measurement import match
from tools.replay34 import development, summarize

ROLES=('separate-t','separate-c','pooled-t','pooled-c')
STAGES=('start','veto','hard','recover','coverage')


def recount(read, detail=None):
    predictions=read('paths.json')
    lock=json.loads(read('lock.json'))
    expected=lock['sources']['out/series36/paths.json']
    if hashlib.sha256(predictions).hexdigest()!=expected:
        raise ValueError('Prediction archive checksum mismatch')
    paths=json.loads(predictions)
    results=json.loads(read('results.json'))
    train,_,folds=development()
    n=0
    if detail:
        detail.writerow(['series','step','index','fold','clean','gold_count','pred_count',
                         'TP','FP','FN','TP_change','FP_change'])
    for series in ROLES:
        before=None
        for step,items in zip(STAGES,paths[series],strict=True):
            pred=[[dict(start=i,end=j) for i,j in row] for row in items]
            count=summarize(train,pred,folds)
            report=results[series][step]
            if count['total']!=report['total'] or count['folds']!=report['folds']:
                raise ValueError((series,step))
            prev=[]
            for k,(r,spans) in enumerate(zip(train,items,strict=True)):
                truth=[(s['start'],s['end']) for s in r['spans']]
                tp=len(match(spans,truth))
                fp=len(spans)-tp
                old=(tp,fp) if before is None else before[k]
                if detail:
                    detail.writerow([series,step,k,folds[k],int(not truth),len(truth),len(spans),
                                     tp,fp,len(truth)-tp,tp-old[0],fp-old[1]])
                prev.append((tp,fp))
            before=prev
            n+=1
    print('Verified',n,'tables with five folds each and',n*len(train),'rows')


if __name__=='__main__':
    source=Path(sys.argv[1])
    if source.is_dir():
        with (source/'detail.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            recount(lambda name:(source/name).read_bytes(),csv.writer(stream))
    else:
        with zipfile.ZipFile(source) as archive:
            recount(archive.read)
