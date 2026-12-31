"""Pure D65 package, transport and statistics checks. No corpus, generator or product imports."""
from __future__ import annotations

import ast
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import PureWindowsPath
import re
import stat
import zipfile
import zlib

VERSIONS = ('3.10.11','3.12.14')
BASE = 'ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b'
ARCHIVE = 'spanver-0.2.3+rule53.zip'
LIMIT = 600000
INDEX = 'SHA256SUMS.txt'
RULE = 'spanver/rule53.py'
PRODUCT = 'spanver/product.py'
TYPES = {'contradiction','number','entity','omission','unsupported_addition','temporal','scope'}
BAD = re.compile(r'(?i)(?:^|[/_.-])(?:val|validation|held|heldout|private|protected|dataset|datasets|'
                 r'test301|semantic|artifacts|extra|M7|M8|gold|corpus|train|splits[.]json)(?:\d|[/_.-]|$)'
                 r'|[.](?:jsonl|parquet|ndjson|csv|tsv)(?:[.]|$)')
CAP = 32 * 1024 * 1024


class Block(Exception):
    """Only fixed labels are safe to report to the operator."""


def need(ok, code):
    if not ok:
        raise Block(code)


def sha(data):
    return sha256(data).hexdigest()


def is_sha(value):
    return type(value) is str and re.fullmatch(r'[0-9a-f]{64}',value) is not None


def dump(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def encode(x):
    return dump(x)+b'\n'


def strict(data):
    def pairs(items):
        row = dict(items)
        need(len(items)==len(row), 'json.duplicate')
        return row

    def finite(v):
        raise Block('json.nonfinite')

    def number(v):
        x = float(v)
        need(math.isfinite(x), 'json.nonfinite')
        return x

    return json.loads(data.decode('utf-8-sig'),object_pairs_hook=pairs,parse_constant=finite,parse_float=number)


def stamp(text):
    need(type(text) is str and 'T' in text, 'manifest.utc')
    dt = datetime.fromisoformat(text.removesuffix('Z') + ('+00:00' if text.endswith('Z') else ''))
    need(dt.utcoffset()==timedelta(0),'manifest.utc')
    return dt


def manifest(data, expected, current):
    need(is_sha(expected) and sha(data)==expected,'manifest.pin')
    m = strict(data)
    need(type(m) is dict and set(m)=={'schema','utc','decision_sha256','method','box','zip_sha256',
                                    'receipt_sha256','controller_sha256','python_sha256'}
         and m['schema']=='D65-frozen-v1','manifest.schema')
    need(stamp(m['utc'])<=current,'manifest.future')
    for key in ('decision_sha256','zip_sha256','receipt_sha256','controller_sha256'):
        need(is_sha(m[key]),'manifest.hashes')
    exe = m['python_sha256']
    need(type(exe) is dict and set(exe)==set(VERSIONS) and all(map(is_sha,exe.values())) and
         len(set(exe.values()))==2,'manifest.python')
    name = m['method']
    need(type(name) is str and name.isprintable() and name and name.strip()==name,'manifest.method')
    path = m['box']
    need(type(path) is str and not BAD.search(path),'manifest.box')
    parts = path.split('/')
    need(len(parts)>=3 and parts[0]=='package' and parts[-1]=='copy-1' and
         all(re.fullmatch('[A-Za-z0-9_+.-]+',p) and '..' not in p and not p.endswith('.') and
             not PureWindowsPath(p).is_reserved() and
             'splits' not in re.split('[^a-z0-9]+',p.lower()) for p in parts),'manifest.box')
    return m


def literals(source, required):
    tree = ast.parse(source)
    fields = {}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            key = node.targets[0].id
            if key in required:
                need(key not in fields,'package.repeated')
                fields[key]=ast.literal_eval(node.value)
    need(fields==required,'package.literals')
    return tree


def check_name(name):
    need(type(name) is str and name.isascii() and not BAD.search(name) and
         (name in (INDEX,'README.txt','README.md','LICENSE','LICENSE.txt') or
          re.fullmatch(r'spanver/(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*/)*[a-zA-Z0-9_][a-zA-Z0-9_.-]*',name))
         and '..' not in name and all(not PureWindowsPath(p).is_reserved() and not p.endswith('.')
                                      for p in name.split('/')),'package.path')
    if name.startswith('spanver/'):
        need(not name.lower().endswith(('.pyc','.pyo','.pyd','.dll','.exe','.bat','.cmd','.zip')),'package.extension')


def inspect_bundle(frozen, receipt_data, members_data, blob):
    need(sha(receipt_data)==frozen['receipt_sha256'],'receipt.pin')
    need(0<len(blob)<=LIMIT and sha(blob)==frozen['zip_sha256']!=BASE,'package.pin')
    receipt = strict(receipt_data)
    need(receipt['zip']==frozen['zip_sha256'] and receipt['zip_ok'] is True and
         receipt['bytes']==len(blob) and receipt['margin']==LIMIT-len(blob),'receipt.dimensions')
    need(sha(members_data)==receipt['members'],'receipt.members')
    index = strict(members_data)
    need(type(index) is dict and len(index)==receipt['files'] and 1<=len(index)<=512 and
         len({k.casefold() for k in index})==len(index) and all(map(is_sha,index.values())),'package.index')
    for name in index:
        if name == 'spanver/stage_train.py':
            need(index[name]=='f4238a77cfb4060de1295de5e5ab35cb3b096acc376dd92a75420540b99088ba' and
                 frozen['decision_sha256']=='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd' and
                 frozen['zip_sha256']=='335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024' and
                 frozen['receipt_sha256']=='87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11' and
                 frozen['method']=='rule53-vessel-2','package.pinned_program')
        else:
            check_name(name)
    fields = {'manifest':INDEX,'code':PRODUCT,'active_config':RULE,'web':'spanver/web.py'}
    need(set(fields.values())|{'spanver/__init__.py','spanver/evidence34.py','spanver/feat65.py'} <= set(index),
         'package.components')
    need(all(index[name]==receipt[key] for key,name in fields.items()),'receipt.code')
    need(all(is_sha(receipt[k]) for k in ('config','builder','approved')),'receipt.links')
    recipe = receipt['recipe']
    need(recipe['method']==frozen['method'] and recipe['route']==receipt['mode'] and
         recipe['fold']=='full' and recipe['baseline']==BASE and is_sha(recipe['fast']),'receipt.method')
    files = {}
    with zipfile.ZipFile(BytesIO(blob)) as package:
        entries = package.infolist()
        need(not package.comment and len(entries)==len(index) and set(package.namelist())==set(index)
             and sum(v.file_size for v in entries)<=16_000_000,'package.inventory')
        for item in entries:
            k = item.filename
            need(k==item.orig_filename and not item.is_dir() and not item.flag_bits&1 and
                 item.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and
                 not stat.S_ISLNK(item.external_attr>>16),'package.member')
            raw = package.read(item)
            need(sha(raw)==index[k],'package.member_sha')
            files[k]=raw
    sums = ''.join(index[k]+'  '+k+'\n' for k in sorted(index) if k!=INDEX).encode('ascii')
    need(files[INDEX]==sums,'package.manifest')
    literals(files['spanver/__init__.py'],{'__version__':'0.2.3'})
    literals(files[PRODUCT],{'LIMIT':2_000_000,'BACKENDS':('compact','model','lexical')})
    tree = literals(files[RULE],{'NAME':frozen['method']})
    count = sum(isinstance(n,ast.Name) and n.id=='NAME' and isinstance(n.ctx,(ast.Store,ast.Del))
                for n in ast.walk(tree))
    need(count==1,'package.name')
    return receipt,index,files


def data_shape(rows):
    groups = defaultdict(set)
    pairs = defaultdict(dict)
    seen = set()
    docs = set()
    n_marks = n_two = 0
    for row in rows:
        need(type(row) is dict and set(row)=={'document_text','model_output','spans','group','case'},'row.schema')
        need(all(type(row[k]) is str and row[k] for k in ('document_text','model_output','group','case')),
             'row.types')
        identity = row['case']
        contrast, sep, side = identity.rpartition('-')
        need(identity not in seen and contrast and sep and side,'row.identity')
        seen.add(identity)
        spans = row['spans']
        need(type(spans) is list and len(spans)<=2,'row.count')
        prev = -1
        for mark in spans:
            need(type(mark) is dict and set(mark)=={'start','end','type'} and mark['type'] in TYPES and
                 type(mark['start']) is int and type(mark['end']) is int and
                 prev<mark['start']<=mark['end']<len(row['model_output']),'row.interval')
            prev=mark['end']
        positive = bool(spans)
        need(positive not in pairs[contrast],'row.duplicate')
        groups[row['group']].add(contrast)
        pairs[contrast][positive]=row
        n_marks += len(spans)
        n_two += len(spans)==2
    for item in pairs.values():
        need(set(item)=={False,True} and item[False]['document_text']==item[True]['document_text'] and
             item[False]['group']==item[True]['group'] and item[False]['model_output']!=item[True]['model_output'],
             'row.contrast')
        doc = item[True]['document_text']
        need(doc not in docs,'row.repeated_document')
        docs.add(doc)
    return len(rows),len(pairs),n_marks,n_two,tuple(len(v) for v in groups.values())


def projected(rows, expected_rows_hash):
    need(len(rows)==128 and is_sha(expected_rows_hash),'stream.count')
    need(sha(b''.join(map(encode,rows)))==expected_rows_hash,'stream.pin')
    need(data_shape(rows)==(128,64,72,8,(8,)*8),'stream.shape')
    return text_only(rows)


def text_only(rows):
    return [[r['model_output'],r['document_text']] for r in rows]


def match(pred, gold):
    """Maximum eligible IoU for each prediction in order. Equal scores keep the first available mark."""
    available = list(range(len(gold)))
    selected = []
    for i,s in enumerate(pred):
        pick = None
        top,bottom = 0,1
        for j in available:
            g = gold[j]
            overlap = max(0,min(s['end'],g['end'])-max(s['start'],g['start'])+1)
            union = (s['end']-s['start']+1)+(g['end']-g['start']+1)-overlap
            if 2*overlap>=union and overlap*bottom>top*union:
                top,bottom,pick = overlap,union,j
        if pick is not None:
            available.remove(pick)
            selected.append((i,pick))
    return selected


def frac(n,d):
    return str(Fraction(n,d)) if d else None


def accuracy(n,d):
    return dict(correct=n,total=d,value=frac(n,d))


def confusion(tp,fp,fn,tn):
    return dict(TP=tp,FP=fp,FN=fn,TN=tn,precision=frac(tp,tp+fp),recall=frac(tp,tp+fn),
                f1=frac(2*tp,2*tp+fp+fn),fpr=frac(fp,fp+tn) if tn is not None else None)


def totals(rows, outputs):
    hits = extras = misses = correct_type = exact = positive_good = empty_good = 0
    decisions = Counter()
    contrasts = defaultdict(dict)
    for row, observed in zip(rows,outputs,strict=True):
        gs,ps = row['spans'],observed['spans']
        picked = match(ps,gs)
        count = len(picked)
        typed = sum(ps[i]['type']==gs[j]['type'] for i,j in picked)
        good = len(ps)==count==len(gs)
        identical = bool(gs) and good and typed==count and all(
            ps[i]['start']==gs[j]['start'] and ps[i]['end']==gs[j]['end'] for i,j in picked)
        hits += count
        extras += len(ps)-count
        misses += len(gs)-count
        correct_type += typed
        exact += identical
        positive_good += bool(gs) and good
        empty_good += not gs and good
        decisions[bool(gs),bool(ps)] += 1
        key = (row['group'],row['case'].rsplit('-',1)[0])
        need(bool(gs) not in contrasts[key],'measure.duplicate')
        contrasts[key][bool(gs)] = (good,bool(ps),identical)
    summary = defaultdict(Counter)
    all_both = 0
    for (group,_), sides in contrasts.items():
        clean, positive = sides[False],sides[True]
        success = clean[0] and positive[0]
        all_both += success
        summary[group].update(dict(n=1,empty=int(clean[0]),detected=int(positive[1]),
                                   exact_typed=int(positive[2]),both=int(success)))
    pairs = len(contrasts)
    presence = confusion(decisions[True,True],decisions[False,True],decisions[True,False],decisions[False,False])
    need(presence['TP']+presence['FN']==presence['FP']+presence['TN']==pairs and
         presence['TN']==empty_good and positive_good<=presence['TP'] and
         hits+misses==sum(len(r['spans']) for r in rows) and
         hits+extras==sum(len(r['spans']) for r in outputs),'measure.invariants')
    public = dict(fragments=confusion(hits,extras,misses,None),answers=presence,
                  strict=accuracy(empty_good+positive_good,len(rows)),clean=accuracy(empty_good,pairs),
                  positive=accuracy(positive_good,pairs),both=accuracy(all_both,pairs),
                  type_given_match=accuracy(correct_type,hits),exact_typed_positive=accuracy(exact,pairs))
    return public,summary


def private_table(groups):
    """Never put this auxiliary breakdown or individual examples in the public result."""
    keys = ('empty','detected','exact_typed','both')
    result = {g:{} for g,s in groups.items() if s['n']>=8}
    for k in keys:
        permit = {g for g in result if 3<=groups[g][k]<=groups[g]['n']-3}
        if len(groups)-len(permit)==1:
            permit.clear()
        for g in result:
            result[g][k] = accuracy(groups[g][k],groups[g]['n']) if g in permit else None
    return result


def numeric(x):
    return type(x) in (float,int) and math.isfinite(x)


def risk(x):
    return numeric(x) and 0<=x<=1


def packet(blob):
    need(type(blob) is bytes and 0<len(blob)<=CAP,'worker.length')
    try:
        stream = zlib.decompressobj()
        buffer = stream.decompress(blob,CAP+1)
    except zlib.error:
        raise Block('worker.deflate') from None
    need(stream.eof and not stream.unused_data and not stream.unconsumed_tail and len(buffer)<=CAP,
         'worker.framing')
    obj = strict(buffer)
    need(dump(obj)==buffer,'worker.canonical')
    return obj


def failed(value):
    if type(value) is not dict:
        return True
    return (any(value.get(k) for k in ('error','errors','exception','exceptions','traceback','error_message'))
            or value.get('ok') is False or value.get('success') is False or
            value.get('status') in ('failed','error','exception'))


def unpack(returncode, errors, stdout, version, frozen, receipt, index, items):
    """Validate a completed pipe before examining any scores. Never echo stderr or raw items."""
    need(returncode==0 and errors==b'', 'worker.exit')
    stats = packet(stdout)
    need(type(stats) is dict and set(stats)=={'version','executable','paths','outputs','calls',
         'scalar_features','files','fast','manifest'},'worker.envelope')
    need(stats['version']==version and stats['executable']==frozen['python_sha256'][version] and
         stats['fast']==receipt['recipe']['fast'] and stats['manifest']==receipt['manifest'],'worker.identity')
    answers = stats['outputs']
    need(type(answers) is list and type(stats['calls']) is int and
         len(items)==stats['calls']==len(answers),'worker.calls')
    opened = stats['files']
    need(type(opened) is list and sorted(set(opened))==opened and set(opened)<=set(index),'worker.origin')
    routes = Counter()
    token_count = 0
    for (text,doc),res in zip(items,answers,strict=True):
        need(not failed(res) and not failed(res.get('meta')),'worker.failure')
        meta = res['meta']
        spans = res['spans']
        need('elapsed_ms' not in meta and meta['backend']=='compact' and
             meta['rule_variant']==frozen['method'] and type(meta['method']) is str and
             meta['method']==meta['path'] and meta['method'],'worker.method')
        need(type(spans) is list and all(type(meta[k]) is int for k in ('answer_len','doc_len','n_spans','tokens'))
             and meta['answer_len']==len(text) and meta['doc_len']==len(doc) and
             meta['n_spans']==len(spans),'worker.lengths')
        for mark in spans:
            need(not failed(mark) and type(mark['start']) is int and type(mark['end']) is int and
                 0<=mark['start']<=mark['end']<len(text) and type(mark['type']) is str and
                 mark['type'] and risk(mark['risk']) and risk(mark['confidence']),'worker.span')
        expected = round(max((m['risk'] for m in spans),default=0.),4)
        need(risk(res['answer_risk']) and res['answer_risk']==expected and risk(res['ai_share']) and
             risk(meta['reliability']) and meta['reliability']==round(1-expected,6),'worker.scores')
        means = meta['token_feature_means']
        need(meta['token_feature_schema']=='compact-align65-whitespace-v1' and
             meta['tokens']==len(text.split())>0 and type(means) is list and
             len(means)==5 and all(map(numeric,means)),'worker.features')
        routes[meta['method']] += 1
        token_count += meta['tokens']
    need(dump(routes)==dump(stats['paths']) and type(stats['scalar_features']) is int and
         stats['scalar_features']==5*token_count,'worker.counts')
    return answers


def compare(left, right):
    need(len(left)==len(right)>0,'abi.count')
    compare_hash = sha256()
    maximum = 0.0
    for item,other in zip(left,right,strict=True):
        one = dict(item,meta=dict(item['meta']))
        two = dict(other,meta=dict(other['meta']))
        a = one['meta'].pop('token_feature_means')
        b = two['meta'].pop('token_feature_means')
        encoded = encode(one)
        need(encoded==encode(two),'abi.fields')
        compare_hash.update(encoded)
        maximum = max(maximum,max(abs(u-v) for u,v in zip(a,b,strict=True)))
    need(maximum<=1e-10,'abi.means')
    return dict(equal_fields=True,comparisons=len(left),mean_max_abs=maximum,
                mean_tolerance=1e-10,comparable_stream_sha256=compare_hash.hexdigest(),
                full_stream_sha256={VERSIONS[0]:sha(dump(left)),VERSIONS[1]:sha(dump(right))})
