"""Feed the current approved train inputs to the registered local verifier in memory."""
import contextlib,sys,os,io,json,hashlib
from pathlib import Path
if not __debug__ or sys.stdout.isatty() or sys.argv[1:]!=['--in-memory-verifier']:
    raise SystemExit('Use run_xt.ps1')
D=Path(__file__).resolve().parent
W=D.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xtb')
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto','socket.getaddrinfo'):raise RuntimeError('Offline only')
sys.addaudithook(offline)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
record=read('start.json')
assert sha(Path(__file__))==record['inputs']['xtb/payload_xt.py']
assert sha(W/'data64.py')==record['inputs']['data64.py']=='112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145'
assert read('full.json')['lock']==sha(D/'lock.json')
sys.path[:0]=[str(W),str(Path(os.environ['WORK63'])/'code')]
with contextlib.redirect_stdout(io.StringIO()):
    from data64 import source_train
    g,none,_,splits,groups,receipt=source_train()
assert none==[] and len(g)==551 and len(groups)==533
assert splits==read('local/fold-indices.json')['splits']
assert receipt['schemes']==record['definition']['assignments']
assert all(r['split']=='train' for r in g)
data=json.dumps([[r['document_text'],r['model_output']] for r in g],separators=(',',':'),ensure_ascii=True)
sys.stdout.buffer.write(data.encode('ascii'))
