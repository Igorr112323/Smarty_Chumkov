"""Operating evidence. Only aggregate records, synthetic QA images and timer traces."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import *
from operationcheck63 import *
def record_services():
    op=w/'function/operations'
    publish(['optional/release.json'])
    scopes={'service':['start','zip310','zip312','exe','complete'],
            'portability':['validation/done','runtime/done'],
            'optional':['start','size','completed'],
            'updates':['start','python-ok','python-bad','native-ok','native-bad','with_weights-ok','completed']}
    for sub,names in scopes.items():
        publish(['function/operations/'+sub+'/'+n+'.json' for n in names])
    valid=list((op/'browser').glob('browser-*/complete.json'))
    assert len(valid)==1
    web=valid[0].parent
    for name in ('complete.json','start.json'):
        copy(web/name,ev/'function/operations/browser'/name)
    for n in ('check-1440.png','check-390.png'):
        copy(web/n,k/'illustrations'/n)
    tables=operational(ev,w,k)
    for name,rows in tables.items():
        put(k/'tables'/name,csvbytes(rows))
        print(name,len(rows),flush=True)
    copy(code/'operationcheck63.py',k/'tools/operationcheck63.py')
def record_timing():
    timing_root=w/'function/operations/timing'
    files=['session.json','complete.json']
    for arm in ARMS:
        files.append(arm+'/outcome.json')
        for row in read(timing_root/arm/'outcome.json')['results']:
            stem=arm+'/'+row['case']['scenario']
            files.extend([stem+'.begin.json',stem+'.json'])
    assert len(files)==120
    publish(['function/operations/timing/'+p for p in files])
    records,group=timing(ev,w)
    put(k/'tables/timing.csv',csvbytes(records))
    put(k/'tables/timing-summary.csv',csvbytes(group))
    print('Speed records',len(records),'summaries',len(group))
if __name__=='__main__':
    if not __debug__:raise SystemExit('need asserts')
    for what in sys.argv[1:]:{'services':record_services,'timing':record_timing}[what]()
