"""Prepare independent tools only. Read-only inputs on F, no product execution."""
import hashlib,json,sys,ast,difflib
from pathlib import Path
here=Path(__file__).resolve().parent
work=here.parent
base=work.parents[1]
parent=work/'clients'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
assert here==Path('F:/Smarty_Chumkov_work/work/w64/clientsnext')
sys.path.insert(0,str(here))
import page_assertions

digest=lambda b:hashlib.sha256(b).hexdigest()
def copy_new(rel,b):
    p=here/rel
    assert p.resolve()==p and p.is_relative_to(here)
    if p.exists():
        assert not p.is_symlink() and p.stat().st_nlink==1 and p.read_bytes()==b
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
        assert p.read_bytes()==b
    return digest(b)

def read(path,h):
    assert path.resolve()==path and path.is_relative_to(base)
    payload=path.read_bytes()
    assert digest(payload)==h,path
    return payload

PLAN='be3327ea8340c51e00cac8b27a27dfebf733223b168bde8ff323c60e7a221eb3'
ORIGINAL='2cdd9a01cffa5544cb858424773409946e776975deb6124f656a18c7b5b3a04d'
SUMMARY='5b6ad35067d1de184956df830a2e2fe0504c03d088258950d807d7633a9df936'
OLD='7908603b33208a0871cf653bf10961e2e7c2398b824cf6c5f92eb0fdca0d6944'
NEW='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
PAGE='daa79ee30409408a1e6a4b9930ade6a3f91490d40544d32b9fe84ed6594881e7'
XI='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88'
read(here/'plan-next.md',PLAN)
old=json.loads(read(parent/'manifest.json',ORIGINAL))
assert len(old['scripts'])==14
sources={key:read(parent/key,h) for key,h in old['scripts'].items()}
summary=read(parent/'analysis/summary64.py',SUMMARY)
orig=read(work/'runtime/xi-artifacts/XI-130/T3/standard/app/spanver/web.py',OLD)
web=read(work/'webcompat/web.py',NEW)
test=base/'work/repo/tests/test_api.py'
def literal(raw):
    stmt,=[n for n in ast.parse(raw).body if isinstance(n,ast.Assign) and n.targets[0].id=='PAGE']
    return ast.literal_eval(stmt.value)
a,b=literal(orig),literal(web)
assert digest(b.encode())==PAGE and a[:a.index('<script>')]==b[:b.index('<script>')]
original=page_assertions.check(test,a)
current=page_assertions.check(test,b)
assert current['passed']==10 and original['passed']==8
static=sources['static64.py'].decode()
def replace_once(needle,by):
    global static
    assert static.count(needle)==1,needle
    static=static.replace(needle,by)
replace_once("HERE==BASE/'work/w64/clients'","HERE==BASE/'work/w64/clientsnext'")
replace_once("pw=HERE/'deps/node_modules'","pw=WORK/'clients/deps/node_modules'")
replace_once("'browser64.cjs','verify64.py')","'browser64.cjs','verify64.py',\n       'plan-next.md','next.json','prepare.py','page_assertions.py','analysis/summary64.py','web.diff','static.diff')")
replace_once("    assert sha(ROOT/'spanver/web.py')==BASE_WEB",f"""    assert sha(ROOT/'spanver/web.py')==BASE_WEB
    assert sha(WORK/'clients/manifest.json')=='{ORIGINAL}'
    assert sha(HERE/'plan-next.md')=='{PLAN}'
    assert sha(ROOT/'tests/test_api.py')=='{page_assertions.TEST_SHA}'
    assert sha(WORK/'webcompat/web.py')=='{NEW}'
    check_page((WORK/'webcompat/web.py').read_bytes(),False)""")
replace_once("def check_page(web):","def check_page(web,original_xi):")
replace_once("    assert HASH(old)==BASE_WEB and HASH(web)==TECH_WEB",f"""    assert HASH(old)==BASE_WEB and HASH(web)==(TECH_WEB if original_xi else '{NEW}')""")
replace_once("    new=literal(web,'PAGE')",f"""    new=literal(web,'PAGE')
    if not original_xi:
        from page_assertions import check
        assert HASH(new.encode())=='{PAGE}'
        assert check(ROOT/'tests/test_api.py',new)['passed']==10""")
replace_once("base=BASE_WEB,web=TECH_WEB,","base=BASE_WEB,web=HASH(web),")
replace_once("page_info=check_page(files['spanver/web.py'])",f"page_info=check_page(files['spanver/web.py'],sha(path)=='{XI}')")
compile(static,'static64.py','exec')
diff=lambda x,y,title:''.join(difflib.unified_diff(x.decode().splitlines(keepends=True),y.decode().splitlines(keepends=True),fromfile='old/'+title,tofile='next/'+title)).encode()
inventory={p:copy_new(p,v) for p,v in sources.items() if p!='static64.py'}
inventory['analysis/summary64.py']=copy_new('analysis/summary64.py',summary)
inventory['static64.py']=copy_new('static64.py',static.encode())
inventory['web.diff']=copy_new('web.diff',diff(orig,web,'web.py'))
inventory['static.diff']=copy_new('static.diff',diff(sources['static64.py'],static.encode(),'static64.py'))
import static64
assert static64.HERE==here
static64.assert_pins()
result=dict(plan='C64.2',plan_sha=PLAN,parent=ORIGINAL,unchanged=13,files=inventory,base=static64.check_page(orig,True),current=static64.check_page(web,False),
            same_before_script=True,previous_static_assertions=original,approved_static_assertions=current,
            same_inputs=static64.digest(static64.specimen_descriptors())==old['inputs'],resources='original 173 Playwright files rechecked by resources()')
assert result['same_inputs']
for page,flag in ((orig,False),(web,True)):
    try: static64.check_page(page,flag)
    except AssertionError:pass
    else: raise AssertionError('Wrong version unexpectedly accepted')
result['wrong_version_rejected_both_ways']=True
record=copy_new('next.json',static64.js(result)+b'\n')
print('C64.2',record,result['current'],current['passed'])
