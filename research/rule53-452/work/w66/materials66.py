"""Load authenticated fixed releases of the A-trained and full models. No corpus reads."""
from control66 import *
import ast,zipfile,zlib
SHIP=R/'shipment'
PL='e9bc3c7ea51e04fc48946010d8ddff5c4d73e9b4ab4dbe1c3bf1133aec2e83fc'
VSEL='09b936ac7bafe918b1519f4c2aefb5d84d28727f4cf3ddb8d6aab204b4accf21'
FULL='87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11'
SPEED='6ab34040c25caeaefa9fa84dc1919dedc4e8b8fd3e5cda787fec22af5d2a16ff'
TABLES='72bb5353a37659b9bb7b9c9f585a3815c894f5124969555f77ccbc060a759e62'
TRIAL='f2e2eda2568e02cedf4655a710d3bc3299125bdd175eedb837b0d552f1d223ba'
WEB='e4ce85ec415c0358daf50c94c56449d8e066462b529a95a4651bc86eac574148'
GRAPH='54046e3f55ca9ff7b4fb4b7773e965c356ada881fdaaae26eb1d47136d3166c2'
M7DENY=('semantic_acceptance','held351','/splits.json','.jsonl','.parquet','.ndjson','/validation/')
ARCHIVE='spanver-0.2.3+rule53.zip';MANIFEST='SHA256SUMS.txt';EVID='spanver/evidence34.py'
RULEMOD='spanver/rule53.py';PAGE='spanver/web.py'
OTR=U/'package/proof/vsl1'
ELSEWHERE=('encoder_adapter','io_parquet','levers_runtime_v6','lexfeat','lexical_v6','ragtruth','span_detector','stage_train')
EXTRAS={'spanver/'+n+'.py'for n in ELSEWHERE}|{'spanver/lt/'+n+'.py'for n in ('__init__','base','compat','evaluator','trainer','transformer')}
DELTA={MANIFEST,RULEMOD,EVID,*['spanver/'+n for n in ('context65.zlib','model_head.json','multispan_config.json','precision_config.json',
  'ranker_weights.json','span_confidence.json','type_thresholds.json')]}
def index(files):return {k:H(b)for k,b in sorted(files.items())}
def manifest(files):return ''.join(v+'  '+k+'\n'for k,v in index(files).items()if k!=MANIFEST).encode('ascii')
def zip_bytes(files):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False)as z:
        for name,b in sorted(files.items()):
            assert not any(t in name.lower()for t in M7DENY)
            assert name in ('README.txt',MANIFEST)or re.fullmatch(r'spanver/(?:(?:lt|_rules53)/)?[a-zA-Z0-9_]+[.](?:py|json|zlib)',name)
            meta=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));meta.create_system=3
            meta.external_attr=0o100644<<16;meta.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(meta,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    raw=buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw))as z:
        assert z.testzip()is None and z.namelist()==sorted(files)and not z.comment
        assert all(z.read(k)==v for k,v in files.items())
    assert files[MANIFEST]==manifest(files)
    return raw
def assignment(raw,name):
    values=[ast.literal_eval(e.value)for e in ast.parse(raw).body if isinstance(e,ast.Assign) and any(isinstance(t,ast.Name)and t.id==name for t in e.targets)]
    assert len(values)==1
    return values[0]
def parent(label):
    root=basis()
    pin(SHIP/'plan.md',PL)
    receipt=read(OTR/'complete.json',VSEL)
    if label=='full':
        package=U/'package/integrated/i9a/copy-1';expected=FULL
    else:
        assert label in init.FOLDNAMES
        loc=OTR/label
        info=read(loc/'complete.json',receipt['folds'][label])
        notes=read(loc/'start.json',info['start'])
        assert notes['label']==label and notes['indices']['fixed']==2 and info['compare']['fixed']['different']==0
        a,b=[read(loc/(v+'.json'),info['reports'][v])['modes']['fixed']for v in ('3.10.11','3.12.14')]
        expected=a['artifact']
        assert expected==b['artifact']and a['zip']==b['zip']
        package=loc/'fixed'
    rec=read(package/'receipt.json',expected)
    assert rec['recipe']['fold']==label and rec['recipe']['method']=='rule53-vessel-2' and rec['recipe']['index']==2
    if label!='full':assert rec['zip']==a['zip'] and rec['recipe']['model']==notes['model']
    else:assert rec['zip']==root['zip']
    members=read(package/'members.json',rec['members'])
    assert len(members)==136 and set(members)==set(root['files'])
    assert all(not any(q in k.lower()for q in M7DENY)for k in members)
    basedir=package/'expanded'
    files={k:pin(basedir/k,h).read_bytes()for k,h in members.items()}
    assert set(p.relative_to(basedir).as_posix()for p in basedir.rglob('*')if p.is_file())==set(members)
    raw=pin(package/ARCHIVE,rec['zip']).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw))as z:
        assert len(z.namelist())==len(files)and set(z.namelist())==set(files)and z.testzip() is None
        assert all(z.read(n)==q for n,q in files.items())
    assert files[MANIFEST]==manifest(files)and members[MANIFEST]==rec['manifest']and len(raw)==rec['bytes']<=600000
    assert {n for n,h in members.items()if root['files'][n]!=h}<=DELTA
    assert assignment(files[RULEMOD],'HEADS')['context65']==members['spanver/context65.zlib']
    assert init.digest(assignment(files[EVID],'_FAST_PARAMS'))==rec['recipe']['fast']
    return files,dict(label=label,input=expected,zip=rec['zip'],manifest=rec['manifest'],fast=rec['recipe']['fast'],
              members=rec['members'],model=rec['recipe']['model'],context65=members['spanver/context65.zlib'])
def essential(files):
    graph=read(U/'native/run-vessel9/input.json',GRAPH)['graph']
    live={graph['sources'][n]for n in graph['required']}
    assert len(EXTRAS)==14 and EXTRAS<=set(graph['sources'].values())and not live&EXTRAS
    out={n:t for n,t in files.items()if n not in EXTRAS}
    forbidden=set(ELSEWHERE)|{'lt'}
    for k,v in out.items():
        if not k.endswith('.py'):continue
        for node in ast.walk(ast.parse(v)):
            if isinstance(node,ast.ImportFrom):
                module=node.module or ''
                if module.startswith('spanver.')or node.level:
                    assert not set(module.split('.'))&forbidden,k
                    if not module or module=='spanver':assert not {x.name for x in node.names}&forbidden,k
            if isinstance(node,ast.Import):
                assert not {part for x in node.names if x.name.startswith('spanver.')for part in x.name.split('.')}&forbidden,k
        assert all(('spanver.'+x).encode()not in v for x in forbidden),k
    return out
def fast_line(b):
    lines=[s for s in b.splitlines(keepends=True)if s.startswith(b'_FAST_PARAMS = ')]
    assert len(lines)==1
    return lines[0]
def prepare(label):
    orig,info=parent(label)
    template={k:pin(BASE/k,h).read_bytes()for k,h in read(R/'origin.json',BASESHA)['files'].items()}
    pin(R/'speed/stage66b.py',SPEED);pin(R/'speed/tables66.py',TABLES)
    from speed.stage66b import apply
    old=fast_line(template[EVID]);new=fast_line(orig[EVID])
    assert orig[EVID]==template[EVID].replace(old,new)
    tuned=apply(template)
    changed={n:[H(template[n]),H(b)]for n,b in tuned.items()if template[n]!=b}
    assert changed=={n:v for n,v in read(R/'speed/build.json',TRIAL)['changed'].items()if n!=MANIFEST}
    assert not set(changed)&(DELTA-{EVID})
    result={**orig,**{n:tuned[n]for n in changed}}
    assert result[EVID].count(old)==1
    result[EVID]=result[EVID].replace(old,new)
    assert init.digest(assignment(result[EVID],'_FAST_PARAMS'))==info['fast']
    result[PAGE]=pin(R/'browser/bundle13/web.py',WEB).read_bytes()
    result[MANIFEST]=manifest(result)
    small=essential(result);small[MANIFEST]=manifest(small)
    info.update(research_only=index({k:orig[k]for k in EXTRAS}),runtime=index(small),speed=SPEED,web=WEB)
    return small,info
def main(key):
    assert re.fullmatch('check[0-9]+',key)
    final={}
    for name in ['full',*init.FOLDNAMES]:
        files,p=prepare(name)
        raw=zip_bytes(files)
        print(name,len(files),len(raw),flush=True)
        final[name]=dict(zip_preview_bytes=len(raw),digest=H(raw),proof=p)
    print('Materials',seal(SHIP/(key+'.json'),dict(setup=PL,script=sha(Path(__file__)),source=BASESHA,
      origin=VSEL,records=final,utc=now())))
if __name__=='__main__':main(*sys.argv[1:])
