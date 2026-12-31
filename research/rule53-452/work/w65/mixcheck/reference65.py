"""Pin and selectively execute pure arithmetic references. No module-level application code."""
import ast
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import re
from types import SimpleNamespace
import unicodedata


HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
REGISTRATION = HERE/'registration.json'
LOCAL = ('plan.md','mix65.py','reference65.py','run65.py','test_mix65.py')
SOURCES = {
    'repo/tools/make_calibration.py': ('sentences','build_document','pick','interleave'),
    'repo/tools/calibrate_ai_share.py': ('mixtures',),
    'w64/calibration/m8_64.py': ('exact','identity','leaveouts','units','observe','repetitions','separation',
                                 'check_one','summarize','by_step','collisions','contrast','assess'),
    'w64/calibration/m8worker.py': ('number','output'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def local_hashes():
    return {name:sha((HERE/name).read_bytes()) for name in LOCAL}


def selected(path, wanted):
    # Keep only top-level definitions on the explicit allow-list. Do not
    # include config constants, import statements or registration digests.
    sections = {k:[] for k in wanted}
    name = None
    with path.open('r',encoding='utf-8-sig') as source:
        for line in source:
            if line.strip() and not line[0].isspace():
                m = re.match(r'^def (\w+)\(',line)
                name = m[1] if m and m[1] in sections else None
            if name:
                sections[name].append(line)
    if not all(sections.values()):
        raise RuntimeError('Reference function missing')
    return '\n\n'.join(''.join(parts).rstrip() for parts in sections.values())+'\n'


def snapshots():
    return {file:selected(WORK/file,wanted) for file,wanted in SOURCES.items()}


def verify_local():
    frozen = json.loads(REGISTRATION.read_bytes())
    if local_hashes()!=frozen['files']:
        raise RuntimeError('MX65 changed after registration')
    return frozen


def register():
    if Path.cwd()!=HERE or HERE.drive.upper()!='F:' or not __debug__:
        raise RuntimeError('Registration requires the original MX65 directory')
    refs = snapshots()
    record = dict(utc=datetime.now(timezone.utc).isoformat(),files=local_hashes(),
                  reference_sections={k:sha(v.encode()) for k,v in refs.items()},
                  purpose='synthetic controller self-tests only', product_invocation=False,
                  source_collections='new fictional', requested_call_count=330,
                  roles=['mechanical','controls'],official_m8=False,
                  python=['3.10.11','3.12.14'])
    with REGISTRATION.open('xb') as f:
        f.write((json.dumps(record,sort_keys=True,indent=2)+'\n').encode())
    print('registration.json',sha(REGISTRATION.read_bytes()))


def arithmetic_reference():
    frozen = verify_local()
    texts = snapshots()
    if {k:sha(v.encode()) for k,v in texts.items()}!=frozen['reference_sections']:
        raise RuntimeError('Arithmetic reference changed')
    namespace = {
        'F':Fraction, 'BOUND':Fraction(3,20), 'GRID':tuple(Fraction(i,4) for i in range(5)),
        'NAMES':('validation','leave_one_mixture_out','leave_one_source_group_out'),
        'imaginary64':SimpleNamespace(PROFILES=('separated','normalized','quotation','reverse')),
        'GROUPS':{'train':12,'val':6},'COUNT':40,'SHARES':(0.,.25,.5,.75,1.),
        'SENTENCE_RE':re.compile(r'[^.!?\n]+[.!?]?'),'MIN_SENTENCE':40,'MAX_SENTENCE':220,
        'DOCUMENT_CHARS':12000,
        'SHARE_DEFINITION':'response-source sentence count / total sampled sentence count; not true AI-origin share',
        'FLAGS':('accepted','calibrated','non_authorship','lexical','schema','unit','backend','lengths'),
        'Counter':Counter,'re':re,'unicodedata':unicodedata,'hashlib':hashlib,'math':math,'random':random,
    }
    def check(ok, code):
        if not ok:
            raise AssertionError(code)
    namespace['require'] = check
    namespace['__builtins__'] = {f.__name__:f for f in (
        abs,all,any,bool,dict,enumerate,float,int,len,list,map,max,min,range,round,set,sorted,str,sum,tuple,
        type,zip,ValueError)}
    namespace['__builtins__']['print'] = lambda *a,**kw:None
    for file,source in texts.items():
        tree = ast.parse(source)
        if not all(type(v) is ast.FunctionDef for v in tree.body):
            raise RuntimeError('Reference contains module actions')
        if tuple(v.name for v in tree.body)!=SOURCES[file]:
            raise RuntimeError('Reference allow-list mismatch')
        if any(isinstance(v,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal)) or
               (isinstance(v,ast.Attribute) and v.attr.startswith('__')) for v in ast.walk(tree)):
            raise RuntimeError('Unexpected reference dependency')
        exec(compile(tree,'<MX65-pure-reference>','exec'),namespace)
    return SimpleNamespace(**namespace)


if __name__=='__main__':
    register()
