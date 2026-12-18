"""Independent measurement v2. Offsets are Unicode code points, inclusive."""
import re
from .protocol_candidates import candidate_spans

def scores(tp, fp, fn, tn=None):
    def ratio(x,y):
        return x/y if y else None
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=ratio(tp,tp+fp),
                recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),
                fpr=ratio(fp,fp+tn) if tn is not None else None)

def hit(a,b):
    overlap=min(a[1],b[1])-max(a[0],b[0])+1
    return overlap>0 and 2*overlap>=max(a[1],b[1])-min(a[0],b[0])+1

def match(left,right):
    """Maximum-cardinality assignment via augmenting paths, without recursion."""
    edges=[[j for j,g in enumerate(right) if hit(p,g)] for p in left]
    assigned={}
    chosen={}
    for root in range(len(left)):
        queue=[root]
        prev={}
        for i in queue:
            for j in edges[i]:
                if j in prev:
                    continue
                prev[j]=i
                if j in assigned:
                    queue.append(assigned[j])
                    continue
                while True:
                    i=prev[j]
                    old=chosen.get(i)
                    assigned[j]=i
                    chosen[i]=j
                    if old is None:
                        break
                    j=old
                break
            else:
                continue
            break
    return chosen

def check(spans,answer):
    result=[]
    for s in spans:
        a,b=s['start'],s['end']
        if type(a) is not int or type(b) is not int or not 0<=a<=b<len(answer):
            raise ValueError('bad inclusive interval')
        if 'text' in s and s['text']!=answer[a:b+1]:
            raise ValueError('span text mismatch')
        result.append((a,b))
    return result

def measure(rows, predictions):
    totals={k:[0,0,0,0] for k in ('span','token','answer','candidate')}
    out=0
    n=0
    def add(kind,actual,flagged):
        totals[kind][(0 if flagged else 2)+(0 if actual else 1)]+=1
    for row,spans in zip(rows,predictions,strict=True):
        n+=1
        ans=row['model_output']
        gold=check(row['spans'],ans)
        pred=check(spans,ans)
        m=len(match(pred,gold))
        for i,value in enumerate((m,len(pred)-m,len(gold)-m)):
            totals['span'][i]+=value
        add('answer',bool(gold),bool(pred))
        for token in re.finditer(r'\S+',ans):
            def covered(intervals):
                return any(a<token.end() and b>=token.start() for a,b in intervals)
            add('token',covered(gold),covered(pred))
        universe={(a,b) for a,b,_ in candidate_spans(ans)}
        chosen=set(pred)
        out+=sum(x not in universe for x in pred)
        for c in universe:
            add('candidate',any(hit(c,g) for g in gold),c in chosen)
    totals['span'][3]=None
    return dict(n=n, outside=out, **{k:scores(*v) for k,v in totals.items()})

def report(pairs):
    from .module import verify
    rows=list(pairs)
    stats=measure(rows,(verify(p['model_output'],p['document_text'])['spans'] for p in rows))
    stats.update(protocol='document-answer-v2', matching='maximum cardinality IoU >= 0.5',
                 token_rule='non-whitespace, any intersection',candidate='audit-candidates-v1',
                 candidate_metrics=stats.pop('candidate'))
    return stats
