"""Emit deterministic PEP 552 checked-hash bytecode in memory for supplied Python sources."""
import base64,hashlib,importlib.util,importlib._bootstrap_external,sys,os,json,marshal,re,types

def build(key,source):
    if not re.fullmatch(r'spanver/[A-Za-z_][A-Za-z_0-9]*\.py',key):
        raise ValueError('Unexpected source path')
    code=compile(source,key,'exec',dont_inherit=True,optimize=0)
    check=importlib.util.source_hash(source)
    blob=bytes(importlib._bootstrap_external._code_to_hash_pyc(code,check,checked=True))
    assert blob[:4]==importlib.util.MAGIC_NUMBER and blob[4:8]==b'\3\0\0\0'
    assert blob[8:16]==check and marshal.loads(blob[16:])==code
    return 'spanver/__pycache__/'+key[8:-3]+'.'+sys.implementation.cache_tag+'.pyc',blob

def main():
    assert __debug__ and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert os.environ['PYTHONHASHSEED']=='0' and not os.environ.get('PYTHONPATH')
    assert sys.implementation.name=='cpython' and sys.version.split()[0]==sys.argv[1]
    files=json.load(sys.stdin)
    records={}
    for k,source in sorted(files.items()):
        relative,data=build(k,base64.b64decode(source,validate=True))
        assert relative not in records
        records[relative]=base64.b64encode(data).decode('ascii')
    print(json.dumps(records,sort_keys=True))
if __name__=='__main__':
    main()
