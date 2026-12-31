from pathlib import Path
import sys,subprocess,json,hashlib
HERE=Path(__file__).resolve().parent
from budget128 import local_env
def run(py,app,cmd,code=0,plain=False):
    args=[str(py),'-I','-B','-S','-X','utf8',*cmd]
    p=subprocess.run(args,cwd=app,capture_output=True,env=local_env(HERE/'scratch'),timeout=1800)
    if p.returncode!=code:
        raise RuntimeError((p.returncode,p.stderr.decode('utf8','replace')[-1700:]))
    return p.stdout.decode('utf8').strip() if plain else json.loads(p.stdout)
def cli(py,app):
    start=['-c',"import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"]
    version=run(py,app,start+['--version'],plain=True)
    assert version=='spanver 0.4.1'
    base=['verify','--json','--answer-text']
    for answer,document,labels in [
        ('🚊 Отправление в 18 часов.\r\nЦена билета 240 рублей.','🚊 Отправление в 16 часов.\r\nЦена билета 200 рублей.',['number','number']),
        ('Завод не работает.','Завод работает.',['contradiction'])]:
        args=base+[answer,'--document-text',document]
        result=run(py,app,start+args)
        assert [x['type'] for x in result['spans']]==labels
    assert run(py,app,start+base+['  ','--document-text',document],code=2)['error']
    assert run(py,app,start+args+['--backend','model'],code=2)['error']
    return dict(version=version,missing_model_rejected=True,empty_rejected=True,public_examples=2,commands=5)
