"""Build a local, self-contained viewer from the aggregate ledger."""
import hashlib,sys,json,html,re,csv,io
from pathlib import Path
B=Path(__file__).resolve().parent
assert B==Path('F:/Smarty_Chumkov_work/work/w66/report') and not(B/'__pycache__').exists()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
JS='434ea63cee0f46f0bd512a827b33079cbd145296e9d9d642bcb99ed2423aea45'
CSS='7d0c4056a9233bd9bef350cf915cdbcf84b6bbfb219502068919c6b4d8a69c6f'
HTML='3b06fce507e5dfa502e8e8df9ebabfc98b9d3c42567a81e64e0a17d02fd19e9a'
LEDGER='ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b'
assert hashlib.sha256((B/'ledger66.py').read_bytes()).hexdigest()==LEDGER
sys.path.insert(0,str(B))
import ledger66 as l
assert Path(l.__file__)==B/'ledger66.py'
MODES=['all','direct','anchored','R','E','P','mix']
NAMES={'raw':'До rule53','rule53':'Исходный rule53 · контроль','rule53-vessel-2':'rule53-vessel-2 · версия 65',
   'fixed-statement':'Утверждения · первое исследование'}
LABELS={'all':'Все варианты','direct':'Без опоры','anchored':'С опорой на rule53','token11':'Критерий §11',
  'R':'R · регрессия','E':'E · деревья','P':'P · деревья с дополнительными целями','mix':'Среднее R, E, P'}
def names():
    keys=['nested-all','fixed-all',*NAMES,'nested-token11']+[mode+'-'+pool for pool in MODES[1:] for mode in ('nested','fixed')]
    def lookup(k):
        if k in NAMES:return NAMES[k]
        x,y=k.split('-')
        return LABELS[y]+' · '+('отбор в каждом фолде'if x=='nested'else'общий отбор')
    return {k:lookup(k)for k in keys}
def column(r):return (r['part'],r['scheme'],r['fold'],r['method'])
def collect(place,sign):
    book=l.get(place/'complete.json',sign)
    assert book['ledger']==LEDGER and book['registration']=='520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d'
    def sheet(name):
        key=name+'.csv'
        m=book['reports'][key]
        raw=l.stamped(place/key,m['sha256']).decode('utf-8-sig')
        rows=list(csv.DictReader(io.StringIO(raw)))
        assert len(rows)==m['rows']
        return rows
    sheets=sheet('folds')
    data={}
    for row in sheets:
        clean={k:v for k,v in row.items()if k in ['part','scheme','fold','method','choice','pairs','D','M','type_correct','type_denominator','predicted','outside',*l.METRICS]}
        assert column(clean)not in data
        if not clean['choice']:clean['choice']='—'
        data[column(clean)]={**clean,'thresholds':{},'counts':{}}
    for name,k,token in [('counts','counts','unit'),('targets','thresholds','criterion')]:
        for row in sheet(name):
            record=data[column(row)][k]
            assert row[token]not in record
            record[row[token]]={n:v for n,v in row.items()if n in ('precision','recall','f1','fpr','TP','FP','FN','TN',
                'threshold','value','needed_at_same_denominator','passed')}
    block=list(data.values())
    for row in block:
        assert len(row['counts'])==6 and len(row['thresholds'])==14
        for src in l.AXES[:-1]:assert row[src]==row['counts'][src]['f1']
        for src in l.AXES[3:]:assert row[src+'_fpr']==row['counts'][src]['fpr']
    cis={}
    for row in sheet('bootstrap'):
        if row['units']!='component' or row['reference']!='rule53':continue
        key=(row['scheme'],row['method'],row['metric'])
        fields={n:v for n,v in row.items()if n in ('scheme','method','metric','value','lower','upper','delta','delta_lower','delta_upper')}
        assert fields==cis.setdefault(key,fields)
        assert fields['value']==data['T',row['scheme'],'sum',row['method']][row['metric']]
    assert len(cis)==304 and len(block)==456 and set(names())==set(r["method"]for r in block)
    return dict(folds=block,ci=list(cis.values()),names=names())
def build(payload):
    methods=''.join('<option value="'+k+'">'+html.escape(n)+'</option>'for k,n in names().items())
    choices=''.join('<option value="'+s+'-'+str(k)+'">'+s+' · '+('сумма'if k=='sum'else str(k))+'</option>'for s in l.SCHEMES for k in ('sum',0,1,2,3,4))
    parts={'CSS':l.stamped(B/'view66.css',CSS).decode(),'JS':l.stamped(B/'view66.js',JS).decode(),'OPTIONS':methods,'FOLDS':choices,
           'DATA':l.encode(payload).decode().replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')}
    src=l.stamped(B/'phrases66.html',HTML).decode()
    for name,part in parts.items():
        key='@@'+name+'@@'
        assert src.count(key)==1
        src=src.replace(key,part)
    assert '@@'not in src and src.count('</script>')==2
    assert json.loads(src.split('<script id="study" type="application/json">')[1].split('</script>')[0])==payload
    return src.encode()
def make(tag,sig):
    assert re.fullmatch('e[0-9]+',tag)
    place=l.Z/'ordered'/tag
    payload=collect(place,sig);output=build(payload)
    stamp=l.write(place/'index.html',output)
    print('Interactive view',stamp,len(output),l.write(place/'view.json',l.encode(dict(utc=l.now(),sha256=stamp,
           program=l.hash_bytes(Path(__file__).read_bytes()),style=CSS,code=JS,layout=HTML,ledger=sig))+b'\n'))
if __name__=='__main__':
    if sys.argv[1:]==['static']:
        sample=build(dict(folds=[],ci=[],names=names()))
        print('Template',len(names()),len(sample))
    else:make(*sys.argv[1:])
