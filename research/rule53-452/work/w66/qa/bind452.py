"""Admit ordered packages for the training interpreter by an isolated local interpreter."""
import sys,hashlib,os,json
from pathlib import Path
base=Path('F:/Smarty_Chumkov_work/work/w66/qa')
assert Path(__file__)==base/'bind452.py' and __debug__ and sys.flags.utf8_mode
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
code=base/'approval452.py'
assert hashlib.sha256(code.read_bytes()).hexdigest()=='aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343'
sys.path.insert(0,str(base))
import approval452 as qa
assert Path(qa.__file__)==code and Path(sys.executable)==qa.CP312
tag,sig=sys.argv[1:]
q,box,rec,idx,exe,prod=qa.approved(tag,sig)
sys.stdout.buffer.write(qa.enc([q,str(box),rec,idx,str(exe),prod]))
