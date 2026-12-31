"""Register the new XGQ plan without opening any corpus."""
from pathlib import Path
import datetime,hashlib,sys,os,json
d=Path(__file__).resolve().parent
w=d.parent
assert __debug__ and sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
assert d==Path.cwd()==Path('F:/Smarty_Chumkov_work/work/w64/xgq')
def sha(p):return hashlib.sha256((d/p).read_bytes()).hexdigest()
def j(p):return json.loads((d/p).read_bytes())
p={'plan':d/'plan.md','context':d/'context.ps1','base':w/'plan.md','registration':w/'registration.json',
   'review':w/'review/plan.md','qualification':w/'qualification/plan.md','work':w/'review/status-301415.json',
   'remote':w/'review/github-301409.json','loader':w/'data64.py','flow':w/'flow64.py','register':d/'registerxgq.py',
   'decompose':w/'review/decompose/complete.json','observer':w/'xge/observe.py',
   'xgj_results':w/'xgj/results.json','xgj_lock':w/'xgj/lock.json','xgj_full':w/'xgj/full.json',
   'xgj_start':w/'xgj/start.json','xgj_fit':w/'xgj/fitxgj.py','xgj_runtime':w/'xgj/xgj64.py',
   **{fam:w/fam/'complete.json' for fam in ['xx','xga','xz','xgd','xge','xgc','xgj','xgk','xgi','xgn']}}
p.update({'xgn_'+n.replace('/','_').replace('.','_'):w/'xgn'/n for n in ('fitxgn.py','lossxgn.py','xgnlex.py','xgn64.py','slot64.py','registration.json','start.json','training.json','lock.json','full.json','results.json','RECEIPT.json','compare.json','bounds.json','p81/complete.json')})
reg={k:sha(v) for k,v in p.items()}
assert reg['plan']=='ba62440446e5935e6579953af8f59e66e4dbe2d83cc656d2c4041c8071897b09'
assert reg['context']=='2e9d7cad06311b949d8977d97146d5dabd3a8799aa087b73f5274475f7436607'
assert reg['observer']=='3036354b4aea00fb1a5f7a51264ee11cf14356543497cef7298d9b0a70132d41'
assert reg['xgj']=='7dc9eaf00f56be147cdd8cffea5298be2f60e0cc86dde5eb3c049ea6bd8ea5da'
assert reg['xgj_fit']=='d897d1eb2a7efe2031b95b2ac199216d556e9519a2cf5db47d0a8b8c0d80dff2'
assert reg['xgj_runtime']=='c909ead128fee325988e0a5d218dce4284187687ec33bcacc810a44ab4d11611'
assert reg['xgj_results']=='b166c6846f13b3722c8672524cf2e92b0d0c0ce2f6aad71793c3ffe1e894e3f8'
assert reg['xgj_lock']=='945502e4bc046a69eeeb1788c0bd8fa39f3c244686eb8b25b7d7c0f79502031e'
assert reg['work']=='051b743fdf559cdfe012420d2e5bd69a3ab24eaf940c7ec7f194eb9fa6a6dfe3'
assert reg['remote']=='c0152cf0b5c36eda7f305c698c87830cdf37aa98110abe439b9bf3bafcb7c734'
meta=j(p['work'])
assert meta['same'] and meta['n']==608 and meta['head']=='735172a0af234c1379d8635ccd96041cb58d3e12'
assert meta['tree']=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
remote=j(p['remote'])['arena']
assert remote['status']=='identical' and remote['base']==meta['head'] and remote['head']==meta['branch']
assert reg['base']==meta['plan'] and reg['registration']==meta['registration']
for n,h in meta['evaluation'].items():assert sha(w.parent/'repo'/n)==h
for fam in ['xgn','xgi','xgj','xgk','xgc','xge','xgd','xx','xga','xz']:
    receipt=j(p[fam])
    assert receipt['results']==sha(w/fam/'results.json') and receipt['start']==sha(w/fam/'start.json')
    if fam in ('xgn','xgi','xgj','xge','xz'):assert receipt['cross_version'] and not receipt['val_access'] and not receipt['held_access']
for n,h in j(p['xgj_start'])['inputs'].items():assert sha(w/n)==h,n
assert j(p['xgj_lock'])['definitions']['799']==[1,2,1,1,2,0]
assert reg['xgn']=='d83927279eefed3e40556b70eb74a909840418b6d8c2a5caa955ca34b3d242a2'
assert reg['xgn_RECEIPT_json']=='e068a26f6270877833e992b32de1095927e876b3a1581ebf969c40be80cdcab9'
assert reg['xgn_p81_complete_json']=='f64aadbeae7e9d700abddc6a0b7cc287a61a8b95fc674578de3bff0eb1478548'
assert reg['xgn_lock_json']=='e8699b609b64560603c32de50e4ccc9a812aca8809f81f3a4f048fedb42715c2'
assert reg['xgn_training_json']=='f899b378bc43d0906bf01c08b6807136a583b3313539aa43f78c2b79ad1263eb'
assert reg['xgn_results_json']=='4435b7d3f34fbd66331d65ae6e52554267bb94fbdecd578b5af706b67358a1a9'
assert j(w/'xgn/lock.json')['definitions']['81']==[0,0,0,1,2,0,0]
for f,h in j(w/'xgn/RECEIPT.json')['files'].items():assert sha(w/'xgn'/f)==h,f
for f,h in j(w/'xgn/start.json')['inputs'].items():assert sha(w/f)==h,f
versions=[sha(Path(os.environ['PY10'])),sha(Path(sys.executable))]
assert j(w/'xgi/start.json')['definition']['versions']==versions
assert sys.version_info[:3]==(3,12,14)
reg.update(count=655,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tree=meta['tree'],
           head=meta['head'],branch=meta['branch'],versions=versions)
with (d/'registration.json').open('xb') as out:out.write((json.dumps(reg,sort_keys=True,separators=(',',':'))+'\n').encode())
print(reg['utc'],sha('registration.json'))
