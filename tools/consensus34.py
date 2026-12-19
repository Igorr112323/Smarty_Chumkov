"""Exploratory replay on published OOF predictions, never a product metric.

Both 23 predictions for row i came from fits that excluded i's document.
No labels in the combination rule. No fit on the resulting OOF table.
"""
from tools.replay34 import development, read, HISTORY, summarize, short, dump
from tools.score34 import risk


def combine(n, pair, signals, policy, role):
    a,b = pair[role],pair[1-role]
    p = sum(map(risk,signals))/len(signals)
    if not a and not b:
        return []
    if not a or not b:
        if policy=='both' or (policy!='either' and p<.35):
            return []
    start,end = (a or b)[0]
    if policy in ('either','both','vote'):
        return [dict(start=start,end=end)]
    if a and b:
        # Keep independent orientations and combine the two anchor positions.
        other = b[0]
        center = (2*(start+end)+sum(other))//6
        width = max((n+1)//2, end-start+1)
        if policy=='expand':
            breadth = sum(x[0][2] for x in signals)/len(signals)
            if breadth>=.44:
                width = max(width,round(n*min(.92,.55+.7*(breadth-.4))))
        start = min(max(0,center-width//2),n-width)
        end = start+width-1
    return [dict(start=start,end=end)]


def main():
    rows,val,folds = development()
    history = read(HISTORY/'23-final-coords.json')
    data = [read(f'out/{m}-34.json') for m in ('compact','ground')]
    out = {}
    for policy in ['both','either','vote','center','expand']:
        for role in (0,1):
            preds = []
            for i,(row,f) in enumerate(zip(rows,folds)):
                signals = [d[k][i] for d in data for k in (f,(f-1)%5)]
                pair = [history[r][i] for r in 'tc']
                preds.append(combine(len(row['model_output']),pair,signals,policy,role))
            key = policy+'-'+'tc'[role]
            out[key] = summarize(rows,preds,folds)
            print(key, short(out[key]['total']))
    dump('consensus.json',out)


if __name__ == '__main__':
    main()
