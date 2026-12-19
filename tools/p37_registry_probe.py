"""Bounded Windows registry key-path snapshots; never enumerate values or data."""
import hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT, DEPTH, TIMEOUT = 30000, 6, 45
ROOTS = (r'HKCU\Software', r'HKLM\SOFTWARE', r'HKLM\SYSTEM\CurrentControlSet\Services')

def worker(root):
    import winreg
    hive, sub = root.split('\\', 1)
    paths, errors, capped = [], 0, False
    def visit(name, depth):
        nonlocal errors, capped
        if len(paths) >= LIMIT: capped = True; return
        try:
            with winreg.OpenKey(getattr(winreg, 'HKEY_CURRENT_USER' if hive == 'HKCU' else 'HKEY_LOCAL_MACHINE'), name, 0, winreg.KEY_READ) as key:
                paths.append(hive + '\\' + name)
                if depth >= DEPTH: capped = True; return
                i = 0
                while len(paths) < LIMIT:
                    try: child = winreg.EnumKey(key, i)
                    except OSError as e:
                        if getattr(e, 'winerror', None) not in (None, 259): errors += 1
                        break
                    visit(name+'\\'+child, depth+1); i += 1
                if len(paths) >= LIMIT: capped = True
        except OSError: errors += 1
    visit(sub, 0)
    print(json.dumps({'paths': paths, 'errors': errors, 'capped': capped}))

def snapshot():
    result = {}
    for root in ROOTS:
        try:
            p = subprocess.run([sys.executable, '-B', __file__, '--worker', root], capture_output=True, text=True, encoding='utf-8', timeout=TIMEOUT)
            result[root] = json.loads(p.stdout) if p.returncode == 0 else {'error': 'worker_failed'}
        except subprocess.TimeoutExpired: result[root] = {'error': 'timeout'}
    return result

def compare(a, b):
    result = {}
    for root in ROOTS:
        x, y = a[root], b[root]
        if 'paths' not in x or 'paths' not in y:
            result[root] = {'status': 'incomplete', 'before':x.get('error'), 'after':y.get('error')}; continue
        old, new = set(x['paths']), set(y['paths'])
        added, removed = sorted(new-old), sorted(old-new)
        result[root] = {'status':'bounded', 'added_count':len(added), 'removed_count':len(removed),
                        'added_paths':added[:100], 'removed_paths':removed[:100], 'truncated_diff':len(added)>100 or len(removed)>100,
                        'before_count':len(old), 'after_count':len(new), 'before_errors':x['errors'], 'after_errors':y['errors'],
                        'before_depth_or_count_capped':x['capped'], 'after_depth_or_count_capped':y['capped']}
    return result

def main():
    assert sys.platform == 'win32'
    if len(sys.argv) == 3 and sys.argv[1] == '--worker': worker(sys.argv[2]); return
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}; env['PYTHONDONTWRITEBYTECODE']='1'
    archive=ROOT/'artifacts/spanver-0.2.0.zip'; sha=hashlib.sha256(archive.read_bytes()).hexdigest(); assert sha==(ROOT/'package.sha256').read_text().split()[0]
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(archive) as z: z.extractall(folder)
        a=snapshot()
        control=subprocess.run([sys.executable,'-B','-c','import json, pathlib, sys; print(json.dumps({"ok": True}))'],cwd=folder,env=env,capture_output=True,timeout=45)
        b=snapshot()
        cmd=[sys.executable,'-B','-m','spanver','verify','--answer','Synthetic document.', '--document','Synthetic document.']
        proc=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,timeout=45)
        c=snapshot()
    try: valid=isinstance(json.loads(proc.stdout)['spans'],list)
    except (ValueError,KeyError,TypeError): valid=False
    report={'scope':'bounded names-only winreg snapshots, no values; ambient runner is not isolated', 'limits':{'depth':DEPTH,'keys_per_root':LIMIT,'seconds_per_root':TIMEOUT},'zip_sha256':sha,
            'control_exit':control.returncode,'product_exit':proc.returncode,'product_json_valid':valid,'control_diff':compare(a,b),'product_diff':compare(b,c),
            'classification':'Control interval estimates ambient/Python noise; product-interval-only changes are temporal associations, not proof of causation. Capped/inaccessible subtrees and values are not covered.'}
    Path('out/p37').mkdir(parents=True,exist_ok=True); Path('out/p37/registry-paths.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
    import base64,zlib
    encoded=base64.b64encode(zlib.compress(json.dumps(report,ensure_ascii=True).encode(),9)).decode()
    chunks=[encoded[i:i+2500] for i in range(0,len(encoded),2500)]
    for i,chunk in enumerate(chunks): print(f'::notice title=P37-Registry-{i+1:03d}-of-{len(chunks):03d}::{chunk}')
    if control.returncode or proc.returncode or not valid: raise SystemExit(1)
if __name__ == '__main__': main()
