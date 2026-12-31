"""Create compact second encoding, without overwriting the first draft."""
from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'stage66.py').read_text('utf8')
i=s.index('    delta=bytes')
j=s.index("UNPACK='''")
s=s[:i]+'''    pairs=list(zip(a[::4],b[::4],strict=True))
    if any(a[j::4]!=b[j::4] for j in (1,2,3)):raise ValueError('incompatible high bytes')
    changes=sorted({(x,y) for x,y in pairs if x!=y})
    free=sorted(set(range(256))-{x for x,y in pairs if x==y})
    markers=dict(zip(changes,free[:len(changes)],strict=True))
    table=bytes([len(markers)])+bytes(markers.values())+bytes(x for x,y in changes)+bytes(y for x,y in changes)
    low=bytes(x if x==y else markers[x,y] for x,y in pairs)
    for vals,target in [(bytes(x for x,y in changes),a),(bytes(y for x,y in changes),b)]:
        if low.translate(bytes.maketrans(bytes(markers.values()),vals))!=target[::4]:
            raise ValueError('SRE table failed round trip')
    lanes=table+low+b''.join(a[j::4] for j in (1,2,3))
    return repr(tuple(shape)),repr(zlib.compress(lanes,9).hex())

'''+s[j:]
i=s.index('    import zlib\n    lanes=')
j=s.index('    import struct\n    return list(struct.unpack',i)
s=s[:i]+'''    import sys,zlib
    blob=zlib.decompress(bytes.fromhex(blob))
    m=blob[0]
    lanes=blob[1+3*m:]
    n=len(lanes)//4
    k=1+2*m if new else 1+m
    data=bytearray(4*n)
    data[::4]=lanes[:n].translate(bytes.maketrans(blob[1:1+m],blob[k:k+m]))
    for i in (1,2,3):
        data[i::4]=lanes[i*n:(i+1)*n]
    if sys.byteorder=='little':
        return memoryview(data).cast('I').tolist()
'''+s[j:]
s=s.replace(".replace(\"if __import__('sys').byteorder\", \"import sys\\n    if sys.byteorder\")",'')
s=s.replace('# Encode only the bit differences for 3.12. The high byte planes are mostly zero.','# Codes that differ only in the low byte use a spare marker in that byte plane.')
s=s.replace('slots={} if _bound65','slots={None:True} if _bound65').replace('if slots is None or kw:','if not slots or kw:')
s=s.replace("    text=_edit(text,line,tables)","    text=_edit(text,line,tables).replace('3.10.11 compiler output','3.10.11 and 3.12.14 compiler output')")
with (p/'stage66b.py').open('x',encoding='utf8',newline='\n') as fp:fp.write(s)