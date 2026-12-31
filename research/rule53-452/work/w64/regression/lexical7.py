"""Inverse map of a registered literal-space deletion. No archive module or builder is imported."""
import ast,base64,io,struct,tokenize
from identity4 import need,sha,stamp
from format3 import uncompressed,PROD,PLUGIN
def inventory(blob):
    tokens=tokenize.generate_tokens(io.StringIO(blob.decode('utf8')).readline)
    return [(t.type,'' if t.type==tokenize.INDENT else t.string) for t in tokens]
def recover(code,record):
    need(type(record)is dict and type(record.get('applied'))is bool,'lexical_record')
    need(record['result']==sha(code),'lexical_result')
    if not record['applied']:
        need('positions' not in record and record['source']==record['result'],'lexical_unused')
        return code
    need(record['candidate']==record['result'] and len(code)<2**20,'lexical_compressed')
    need(type(record['removed'])is int and type(record['gaps'])is int and
          0<record['gaps']<=record['removed']<=2**20,'lexical_counts')
    packed=base64.b64decode(record['positions'],validate=True)
    data=uncompressed(packed,'lexical_stream')
    need(len(data)==8*record['gaps'],'lexical_size')
    rows=code.decode('utf8')
    offset=removed=0
    pieces=[]
    for pos,count in struct.iter_unpack('<II',data):
        need(offset<=pos<=len(rows) and 0<count<=record['removed']-removed,'lexical_position')
        pieces.extend([rows[offset:pos],' '*count])
        removed+=count
        offset=pos
    pieces.append(rows[offset:])
    fresh=''.join(pieces).encode('utf8')
    need(removed==record['removed'] and len(fresh)-len(code)==removed,'lexical_removed')
    need(sha(fresh)==record['source'] and fresh.count(b'\n')==record['lines'],'lexical_origin')
    need(inventory(fresh)==inventory(code),'lexical_tokens')
    need(ast.dump(ast.parse(fresh))==ast.dump(ast.parse(code)),'lexical_ast')
    need(set(record['compiled'])=={'3.10.11','3.12.14'} and all(len(s)==2 and s[0]==s[1] for s in record['compiled'].values()),'lexical_build_records')
    return fresh
def restore(files,leg,pin):
    meta=leg.get('lexical')
    pair={p:files[p] for p in [PROD,PLUGIN]}
    if pin['lexical'] is None:
        need(meta is None,'lexical_unexpected')
        return pair,dict(compacted=False,restored=0,origin={k:sha(v) for k,v in pair.items()})
    need(type(meta)is dict and set(meta)=={PROD,PLUGIN},'lexical_layout')
    original={k:recover(v,meta[k]) for k,v in pair.items()}
    need(stamp(meta)==pin['lexical'],'lexical_sha')
    revised={k:len(original[k])-len(v) for k,v in pair.items()}
    need(revised==pin['revised'],'lexical_plan')
    return original,dict(compacted=any(revised.values()),restored=sum(revised.values()),origin={k:sha(v) for k,v in original.items()},
                         inverse=stamp(meta),revised=revised)
