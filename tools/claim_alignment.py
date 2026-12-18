"""Check the optional alignment path, including fall-throughs and ambiguous edits."""
from spanver.aligned_facts import align_facts
from tools.check_ranks import read
from tools.short_latency import text
from tools.extent_full5 import counts
import json
from pathlib import Path

def main():
    d = 'Первый поезд прибыл на станцию в 1982 году.'
    a = d.replace('1982','1987')
    found = align_facts(a,d)
    assert len(found)==1 and a[found[0]['start']:found[0]['end']+1]=='1987'
    assert align_facts(a,d+' '+d.replace('1982','1983')) is None
    assert align_facts(d,d)==[]
    assert align_facts('Поезд не прибыл на станцию.',d) is None
    assert align_facts('Данные обработаны.',d) is None
    val = read('val')
    resolved = []
    for row in val:
        pred = align_facts(row['model_output'],row['document_text'])
        if pred is not None:
            resolved.append(counts(row,pred))
    short = [align_facts(text(i),text(50)) for i in range(50,60)]
    summary = dict(val_resolved=len(resolved),counts=resolved,
            changed_number_spans=[None if x is None else len(x) for x in short])
    print(summary)
    Path('out/claim-alignment.json').write_text(json.dumps(summary,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
