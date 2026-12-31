"""Emit expectations only, before any imports from the modules under test."""
from pathlib import Path
import json,hashlib,sys,os
here=Path(__file__).resolve().parent
assert here==Path('F:/Smarty_Chumkov_work/work/w65/factcheck')
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert Path(os.environ['TEMP'])==here/'scratch'
sys.path.insert(0,str(here))
from examples import generate
rows=list(generate())
assert len({(s['answer'],s['document']) for s in rows})==len(rows)
assert all(0<len(s['answer'])<=2500 and 0<len(s['document'])<=24000 for s in rows)
data=json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n'
with (here/'oracle.json').open('xb') as f:f.write(data)
print('expected',len(rows),sum(s['expected'] is None for s in rows),
      sum(s['expected']==[] for s in rows),sum(len(s['expected'] or ())for s in rows),hashlib.sha256(data).hexdigest())
