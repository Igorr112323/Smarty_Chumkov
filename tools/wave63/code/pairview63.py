"""Build a standalone local reader from synthetic intervention results. No project data."""
import sys,os,csv,json,zlib,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pairgen63 as gen
def table(base,folder):
    root=base/'evidence/contrasts'
    rows=gen.cases()
    meta=json.loads((root/'registration.json').read_bytes())
    assert gen.audit(rows)==meta['sample']
    body=json.loads(zlib.decompress((root/'artificial.z').read_bytes()))
    summaries={}
    with (base/'tables/contrast-pairs.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            key=(row['model'],row['kind'],row['form'])
            assert key not in summaries
            summaries[key]=[int(row[t]) for t in ('correct','reverse','both','neither','strict','both_orientations','both_strict')]
    assert len(summaries)==405
    appcheck={}
    outputs={}
    for app,values in body.items():
        assert len(values)==1536
        displays=values if app=='rule53' else [x['spans'] for x in values]
        outputs[app]=[[[e['start'],e['end']] for e in arr] for arr in displays]
        appcheck[app]=[summaries[app,g,f] for g in ('all',*gen.GROUPS) for f in ('all',*gen.FORMS)]
    items=[]
    for row in rows:
        assert '§' not in row['document_text']
        gold=row['spans']
        claim=[gold[0]['start'],gold[0]['end']] if gold else []
        doc=row['document_text'].replace(gen.PADDING,'§')
        assert doc.replace('§',gen.PADDING)==row['document_text']
        items.append([row['model_output'],doc,claim])
    payload=dict(items=items,sites=[site[0] for site in gen.SITES],check=appcheck,spans=outputs,padding=gen.PADDING)
    data=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c').replace('&',r'\u0026')
    page=(folder/'layout.html').read_text('utf8')
    for marker,text in zip(('__CSS__','__DATA__','__SCRIPT__'),
                           ((folder/'visual.css').read_text('utf8'),data,(folder/'logic.js').read_text('utf8'))):
        assert page.count(marker)==1
        page=page.replace(marker,text)
    return page.encode()
def build():
    base=Path(os.environ['KIT63'])
    w=Path(os.environ['WORK63'])
    name=sys.argv[1]
    assert name in ('view1','view2','view3','view4') and w.drive=='F:'
    folder=w/'publication/contrasts'/name
    data=table(base,folder)
    with (folder/'Contrast.html').open('xb') as f:f.write(data)
    print('Built standalone paired-document reader',len(data),hashlib.sha256(data).hexdigest())
if __name__=='__main__':build()
