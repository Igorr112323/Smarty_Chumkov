"""Check a pinned, already expanded integrated build on invented feature cases only."""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

HERE=Path(__file__).resolve().parent
EXPECTED=Path('F:/Smarty_Chumkov_work/work/w65/featureaudit')
ZIP='spanver-0.2.3+rule53.zip'
REGISTRATION='443bd82b7458e1aa84c0932791c70b6f88ef22e9ba5fedcfeeb5f64154b735fb'
LINKS={'active_config':'spanver/rule53.py','code':'spanver/product.py',
       'manifest':'SHA256SUMS.txt','web':'spanver/web.py'}
CORE={'spanver/'+n+'.py' for n in ('__init__','module','evidence34','feat65')}
MAX_TOTAL=16*1024*1024


def digest(b):
    return hashlib.sha256(b).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def unique(fields):
    d=dict(fields)
    need(len(d)==len(fields),'duplicate-key')
    return d


def obj(b):
    x=json.loads(b.decode('utf-8'),object_pairs_hook=unique)
    need(type(x) is dict,'json-object')
    return x


def valid_hash(s):
    return type(s) is str and bool(re.fullmatch(r'[a-f0-9]{64}',s))


def tag_ok(tag):
    return (type(tag) is str and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}',tag))
            and not re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d',tag,re.I))


def checked_path(p,folder=False):
    mode=p.lstat()
    need(not getattr(mode,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,'reparse')
    need((stat.S_ISDIR if folder else stat.S_ISREG)(mode.st_mode) and p.resolve(strict=True)==p,
         'unexpected-path')
    return mode.st_size


def read(p,cap=1024*1024):
    n=checked_path(p)
    need(0<=n<=cap,'input-size')
    data=p.read_bytes()
    need(len(data)==n,'input-read')
    return data


def settings():
    need(HERE==EXPECTED==Path.cwd() and sys.flags.dont_write_bytecode and sys.flags.isolated and
         sys.flags.no_site and sys.flags.utf8_mode and sys.implementation.name=='cpython' and
         all(Path(os.environ[k])==HERE for k in ('TEMP','TMP','TMPDIR')),'session')
    registration=read(HERE/'registration.json')
    need(digest(registration)==REGISTRATION,'registration')
    r=obj(registration)
    need(digest(read(HERE/'plan.md'))==r['plan'],'plan')
    control=read(HERE/'controller.json')
    facts=obj(control)
    need(facts['registration']==REGISTRATION and set(facts['files'])==
         {'audit_features65.py','reference65.py','selfcheck65.py'},'sources')
    for name,h in facts['files'].items():
        need(digest(read(HERE/name))==h,'source-sha')
    abi='.'.join(map(str,sys.version_info[:3]))
    target=Path(os.environ['PY10'] if abi=='3.10.11' else
        r'C:/UsersLocal/LOCAL_PROFILE/.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
    need(target==Path(sys.executable) and (abi!='3.10.11' or target.drive=='F:') and
         digest(target.read_bytes())==r['python'][abi],'interpreter')
    return dict(python=abi,executable_sha256=r['python'][abi],registration=REGISTRATION,
                controller=digest(control),plan=r['plan'],files=facts['files'])


def member_ok(name):
    if any(re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d',x.split('.')[0],re.I) for x in name.split('/')):
        return False
    return name in ('README.txt','SHA256SUMS.txt') or bool(
        re.fullmatch(r'spanver/(?:[A-Za-z_]\w*/)*[A-Za-z0-9_][\w.-]*\.(py|json|zlib)',name,re.ASCII))


def unpack(blob,receipt,members,zip_sha,receipt_sha):
    need(valid_hash(zip_sha) and valid_hash(receipt_sha) and digest(blob)==zip_sha and
         digest(receipt)==receipt_sha,'external-sha')
    r=obj(receipt)
    need(r['zip']==zip_sha and r['zip_ok'] is True and r['bytes']==len(blob)<=600000 and
         r['margin']==600000-len(blob) and r['members']==digest(members),'receipt')
    recipe=r['recipe']
    need(recipe['fold']=='full' and recipe['route']==r['mode'] and
         re.fullmatch(r'rule53-[A-Za-z0-9_-]+',recipe['method']),'recipe')
    pins=obj(members)
    need(r['files']==len(pins)<=512 and len({n.casefold() for n in pins})==len(pins)
         and CORE.issubset(pins) and all(member_ok(n) and valid_hash(h) for n,h in pins.items())
         and all(pins.get(n)==r[k] for k,n in LINKS.items()),'members')
    files={}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        need(len(z.infolist())==len(pins) and set(z.namelist())==set(pins)
             and sum(i.file_size for i in z.infolist())<=MAX_TOTAL,'file-list')
        for entry in z.infolist():
            name=entry.filename
            need(entry.orig_filename==name and not entry.flag_bits&1 and
                 entry.compress_type in (zipfile.ZIP_DEFLATED,zipfile.ZIP_STORED) and
                 stat.S_IFMT(entry.external_attr>>16) in (0,stat.S_IFREG),'zip-entry')
            raw=z.read(entry)
            need(len(raw)==entry.file_size and digest(raw)==pins[name],'member-sha')
            files[name]=raw
    lines=files['SHA256SUMS.txt'].decode('utf-8').splitlines()
    entries={}
    for line in lines:
        pair=re.fullmatch(r'([a-f0-9]{64})[ \t]+\*?([A-Za-z0-9_./-]+)',line)
        need(pair and pair[2] not in entries,'manifest-line')
        entries[pair[2]]=pair[1]
    need(entries=={n:h for n,h in pins.items() if n!='SHA256SUMS.txt'},'manifest-map')
    return files,recipe['method'],dict(members=r['members'],manifest=r['manifest'],mode=r['mode'],
                                       bytes=r['bytes'],files=r['files'],variant=recipe['method'])


def inspect_verify(source):
    funcs=[f for f in ast.parse(source).body if isinstance(f,ast.FunctionDef) and f.name=='verify']
    need(len(funcs)==1,'verify-source')
    compact=[f for f in ast.walk(funcs[0]) if isinstance(f,ast.If)
             and ast.dump(f.test)==ast.dump(ast.parse("backend=='compact'",mode='eval').body)]
    need(len(compact)==1,'verify-compact')
    body=ast.Module(body=compact[0].body,type_ignores=[])
    scopes=[x for x in ast.walk(body) if isinstance(x,ast.With) and len(x.items)==1
            and ast.dump(x.items[0].context_expr)==ast.dump(ast.parse(
                'alignment_scope(answer,document)',mode='eval').body)]
    need(len(scopes)==1,'verify-scope')
    names=('select','transform','estimate','route','attach','summary')
    calls=[x for x in ast.walk(scopes[0]) if isinstance(x,ast.Call)
           and isinstance(x.func,ast.Name) and x.func.id in names]
    need(tuple(x.func.id for x in sorted(calls,key=lambda x:(x.lineno,x.col_offset)))==names,
         'verify-order')
    meta=ast.dump(ast.parse("result['meta'].update(summary(answer,document))").body[0])
    need(sum(ast.dump(x)==meta for x in scopes[0].body)==1,'verify-summary')
    uses=[n.module for n in ast.walk(body) if isinstance(n,ast.ImportFrom) and n.level==1
          and any(v.name=='summary' and not v.asname for v in n.names)]
    need(uses in (['feat65'],['evidence34']),'verify-import')
    return dict(summary_import=uses[0],compact_calls_in_source_order=names,summary_target='result.meta')


def check_tree(root,files):
    checked_path(root,True)
    want_dirs={p.as_posix() for name in files for p in Path(name).parents if p!=Path('.')}
    todo=[root]
    seen=set()
    while todo:
        for path in todo.pop().iterdir():
            name=path.relative_to(root).as_posix()
            if name in want_dirs:
                checked_path(path,True)
                todo.append(path)
            else:
                need(name in files and read(path,MAX_TOTAL)==files[name],'expanded-bytes')
                seen.add(name)
    need(seen==set(files),'expanded-files')


@contextlib.contextmanager
def offline(root):
    """Extra local guard for this trusted, pinned program. Not a sandbox for hostile code."""
    reads=(root,Path(sys.base_prefix),Path(sys.prefix))
    state=[True,False]

    def watch(event,args):
        if not state[0]:
            return
        blocked=event.startswith(('subprocess.','socket.','os.exec','os.spawn','os.startfile',
            'os.system','os.remove','os.mkdir','os.rmdir','os.rename','os.link','os.symlink',
            'os.truncate','os.chdir','os.putenv','os.unsetenv','winreg.'))
        if event=='open':
            path,mode,flags=args
            blocked=bool(set(mode or '')&set('wax+')) or bool(flags&(
                os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if not blocked:
                blocked=not isinstance(path,(str,bytes)) or not any(
                    Path(os.path.abspath(os.fsdecode(path))).is_relative_to(r) for r in reads)
        if blocked:
            state[1]=True
            raise PermissionError('feature-audit-guard')

    sys.addaudithook(watch)
    try:
        yield
        need(not state[1],'guard-event')
    finally:
        state[0]=False


def imports(root):
    return sorted((name,str(Path(mod.__file__).relative_to(root).as_posix()))
                  for name,mod in sys.modules.items() if name=='spanver' or name.startswith('spanver.'))


def exercise_verified(root,files,method,features,shape):
    check_tree(root,files)
    need(not any(n=='spanver' or n.startswith('spanver.') for n in sys.modules),'loaded-spanver')
    sys.path.insert(0,str(root))
    logs=io.StringIO()
    try:
        with offline(root),contextlib.redirect_stdout(logs),contextlib.redirect_stderr(logs):
            from spanver import feat65,evidence34,product,rule53
            need(rule53.NAME==method,'rule-name')
            origin=shape['summary_import']
            for func,module in ((product.verify,'product'),(evidence34.align,'evidence34'),
                    (feat65.iter_words,origin),(feat65.iter_tokens,origin),(feat65.summary,origin),
                    (feat65._bound65,origin),(feat65._aligned65,origin)):
                need(func.__module__=='spanver.'+module and
                     Path(func.__code__.co_filename)==root/'spanver'/(module+'.py'),'function-source')
            if origin=='evidence34':
                need(all(getattr(feat65,n) is getattr(evidence34,n) for n in (
                     'iter_words','iter_tokens','summary','alignment_scope','_bound65','_aligned65')),
                     'feature-link')
            result=features.exercise(feat65,evidence34,product.verify,method)
            used=imports(root)
            for name,source in used:
                prefix=name.replace('.','/')
                need(source in files and source in (prefix+'.py',prefix+'/__init__.py'),'module-source')
            need(not logs.getvalue(),'unexpected-log')
            shape.update(spanver_module_count=len(used),module_path_sha256=digest(features.encode(used)))
    finally:
        sys.path.pop(0)
        check_tree(root,files)
    return result


def run(tag,zip_sha,receipt_sha):
    need(tag_ok(tag) and valid_hash(zip_sha) and valid_hash(receipt_sha),'arguments')
    env=settings()
    output=HERE/('verified-'+tag+'-'+env['python']+'-'+zip_sha[:16]+'.json')
    need(not output.exists(),'output-exists')
    path=HERE.parent
    for d in ('package','integrated',tag,'copy-1'):
        path=path/d
        checked_path(path,True)
    raw=(read(path/ZIP,600000),read(path/'receipt.json'),read(path/'members.json'))
    files,method,package=unpack(*raw,zip_sha,receipt_sha)
    shape=inspect_verify(files[LINKS['code']])
    sys.path.insert(0,str(HERE))
    try:
        import reference65 as features
        need(Path(features.__file__)==HERE/'reference65.py','reference-source')
    finally:
        sys.path.pop(0)
    result=exercise_verified(path/'expanded',files,method,features,shape)
    need(raw==(read(path/ZIP,600000),read(path/'receipt.json'),read(path/'members.json'))
         and settings()==env,'after-state')
    payload=features.encode(dict(status='PASS',kind='synthetic-compact-features-only',
        environment=env,tag=tag,zip_sha256=zip_sha,receipt_sha256=receipt_sha,package=package,
        source=shape,comparison=result))+b'\n'
    with output.open('xb') as stream:
        stream.write(payload)
    need(read(output)==payload,'written')
    print(json.dumps(dict(status='PASS',file=output.name,sha256=digest(payload),
          pairs=result['synthetic_pairs'],tokens=result['totals']['token_count'],
          scalars=result['scalar_comparisons']),sort_keys=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag',required=True)
    parser.add_argument('--zip-sha',type=str.lower,required=True)
    parser.add_argument('--receipt-sha',type=str.lower,required=True)
    args=parser.parse_args()
    try:
        run(args.tag,args.zip_sha,args.receipt_sha)
    except Exception as e:
        msg=str(e) if type(e) is ValueError or type(e).__name__=='Mismatch' else ''
        code=msg if re.fullmatch(r'[a-z_.-]{1,45}',msg) else type(e).__name__
        print(json.dumps(dict(status='FAIL',code=code),sort_keys=True))
        raise SystemExit(1)


if __name__=='__main__':
    main()
