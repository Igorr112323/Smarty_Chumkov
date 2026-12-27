"""In addition to the DOM simulation, check the same artificial input in a clean headless browser."""
from service63 import *
import tempfile
JS=CODE/'page63.cjs'
def main():
    info,release,z,folder=identity('page63')
    assert stamp(folder)==stamp(ROOT)
    service=read(SERVICE/'complete.json')
    assert all(service['same'].values())
    cli=read(SERVICE/'exe.json')
    assert cli['http']['page_sha']==hashlib.sha256(PAGE.encode()).hexdigest()
    script=Path(os.environ['NODE63'])
    browser=Path(os.environ['WEBENGINE63'])
    package=Path(os.environ['PW_DIR63'])/'playwright/package.json'
    assert script.exists() and package.exists() and browser.exists()
    root=OP/'browser'
    root.mkdir(exist_ok=True)
    area=root/('browser-'+str(time.time_ns()))
    area.mkdir()
    for f in ('user','profile'):(area/f).mkdir()
    settings=dict(info,js=sha(JS),node=sha(script),browser=sha(browser),pw=sha(package),
           service=sha(SERVICE/'complete.json'),command='local ZIP CPython 3.10.11',utc=now())
    pin=lock(area/'start.json',settings)
    data=dict(page=cli['http']['page_sha'],answer=A.replace('\r\n','\n'),document=D.replace('\r\n','\n'),name=release['name'])
    with loopback(command(folder,'zip310'),area) as mem:
        env=clean_extra(area)
        env.update(USERPROFILE=str(area),HOME=str(area),PW_DIR63=str(package.parents[1]),WEBENGINE63=str(browser),
                   LOCALAPPDATA=str(area/'profile'),APPDATA=str(area/'user'),TEMP=str(area),TMP=str(area))
        proc=subprocess.run([str(script),str(JS)],cwd=area,env=env,input=jbytes(data),timeout=135,
                  capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        peak=mem()
    if proc.returncode:
        (area/'failure.txt').write_bytes(proc.stderr)
        raise RuntimeError((area.name,proc.returncode,proc.stderr.decode('utf8','replace')[-1300:]))
    r=json.loads(proc.stdout)
    assert r['onlyLocal'] and r['requests']==2 and len(r['observations'])==2
    for obs in r['observations']:
        assert obs['page']==data['page'] and obs['request']==200 and obs['exceptions']==0
        assert obs['screen_sha']==sha(area/('check-'+str(obs['entry']['view'])+'.png'))
    lock(area/'complete.json',dict(r,utc=now(),control=digest(data),peak=peak,start=sha(area/'start.json')))
    print('Browser UI verified',area.name,r['browser'],[(x['entry']['view'],x['marks'],x['no_overflow']) for x in r['observations']])
if __name__=='__main__':main()
