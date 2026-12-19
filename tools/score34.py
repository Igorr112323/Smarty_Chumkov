"""Evaluate a single predeclared policy. Coordinate files contain no source text."""
import argparse
import hashlib
import json
import zlib
from pathlib import Path
from spanver.evidence34 import decode, long_spans
from spanver.measurement import measure
from tools.replay34 import development, dump, short, summarize


def risk(prediction):
    (p,whole,mass),_ = prediction
    return .6*p+.2*whole+.2*mass


def threshold(calibration, anchor):
    # Shrink the negative 70th percentile towards a predeclared weak prior.
    neg = sorted(risk(p) for r,p in calibration if not r['spans'])
    raw = neg[int(.70*len(neg))] if neg else anchor
    return round(.7*anchor + .3*raw,6)


def infer(row,p,cut,policy):
    a,d = row['model_output'],row['document_text']
    if len(a)>3500 or len(d)>24000:
        return long_spans(a,d)
    return decode(a,d,p,cut,policy)


def study(mode, policy, anchor, save):
    rows,val,folds = development()
    data = json.loads(Path(f'out/{mode}-34.json').read_text('utf8'))
    result = {'mode':mode,'policy':policy,'anchor':anchor}
    for name,delta in [('t',0),('c',1)]:
        outputs = [None]*len(rows)
        cuts = []
        for k in range(5):
            predict = data[k]
            calibration = [(rows[i],predict[i]) for i,f in enumerate(folds) if f==(k+1-delta)%5]
            cut = threshold(calibration,anchor)
            cuts.append(cut)
            for i,f in enumerate(folds):
                if f==(k+delta)%5:
                    assert outputs[i] is None
                    outputs[i] = infer(rows[i],predict[i],cut,policy)
        summary = summarize(rows,outputs,folds)
        print(name,short(summary['total']),summary['total']['span']['tp'],summary['total']['span']['fp'],cuts)
        result[name]=dict(cut_by_chain=cuts,**summary)
        if save:
            dump(f'{mode}-{name}-coords.json',[[[s['start'],s['end']] for s in spans] for spans in outputs])
    dev = list(zip(val,data[-1][len(rows):],strict=True))
    final = threshold(dev,anchor)
    result['validation'] = measure(val,[infer(r,p,final,policy) for r,p in dev])
    result['cut'] = final
    print('val',short(result['validation']),final)
    if save:
        model = json.loads(zlib.decompress(Path(f'out/{mode}-34.zlib').read_bytes()))
        model.update(cut=final,policy=policy)
        blob = zlib.compress(json.dumps(model,separators=(',',':')).encode(),9)
        path = Path('spanver/evidence34.zlib') if mode=='compact' else Path('out/ground/evidence34.zlib')
        path.write_bytes(blob)
        result['model_sha256'] = hashlib.sha256(blob).hexdigest()
        dump(mode+'.json',result)
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode',choices=['compact','ground'])
    p.add_argument('--anchor',type=float,default=.36)
    p.add_argument('--policy',choices=['adaptive','full','hybrid','local','context'],default='adaptive')
    p.add_argument('--save',action='store_true')
    a = p.parse_args()
    study(a.mode,a.policy,a.anchor,a.save)
