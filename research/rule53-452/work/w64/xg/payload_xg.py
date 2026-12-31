"""Provide the permitted train inputs via a local in-memory pipe. Never run interactively."""
from pathlib import Path
import sys,contextlib,io,json,hashlib,os
if not __debug__ or sys.stdout.isatty() or sys.argv[1:]!=['--local-verification-pipe']:
    raise SystemExit('Use the registered script')
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):raise RuntimeError('No network')
sys.addaudithook(offline)
base=Path(__file__).resolve().parent
assert base==Path('F:/Smarty_Chumkov_work/work/w64/xg') and base.parent==Path(os.environ['WORK64']).resolve()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(name):return json.loads((base/name).read_bytes())
start=read('start.json')
assert sha(Path(__file__))==start['scripts']['payload_xg.py']
assert sha(base.parent/'data64.py')==start['source']=='112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145'
assert read('full.json')['lock']==sha(base/'lock.json')
sys.path[:0]=[str(base.parent),str(Path(os.environ['WORK63'])/'code')]
with contextlib.redirect_stdout(io.StringIO()):
    from data64 import source_train
    g,dummy,_,splits,groups,receipt=source_train()
assert len(g)==551 and dummy==[] and len(groups)==533
assert receipt['schemes']==start['parameters']['assignments']
assert splits==read('local/fold-indices.json')['splits']
assert all(r['split']=='train' for r in g)
text=json.dumps([[x['document_text'],x['model_output']] for x in g],ensure_ascii=True,separators=(',',':'))
sys.stdout.buffer.write(text.encode('ascii'))
