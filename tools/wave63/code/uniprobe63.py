"""Unicode decimal conversion check. Only synthetic strings and the runtime's Unicode tables."""
from pathlib import Path
import sys,json,os,hashlib,unicodedata
sys.path.insert(0,str(Path.cwd()))
from spanver import product,entry63
def main():
    role=sys.argv[1]
    assert role in ('before','after')
    c=entry63._lib_scope
    decimal=others=0
    differences=[]
    if len(sys.argv)>2:
        for code in range(sys.maxunicode+1):
            x=chr(code)
            if x.isdecimal():
                assert x.isdigit() and int(x)==unicodedata.decimal(x)
                decimal+=1
            elif x.isdigit():
                others+=1
                try:int(x)
                except ValueError:pass
                else:raise AssertionError('unexpected accepted digit')
                try:v=c.multiply(x,1000)
                except ValueError:
                    assert role=='before'
                    differences.append(code)
                else:
                    assert role=='after' and x==v
                    differences.append(code)
        assert len(differences)==others>0
    a='Секция 12. Высота стойки ² м.'
    d='Секция 12. Высота стойки пять метров.'
    try:ans=product.verify(a,d,backend='compact')
    except ValueError:
        assert role=='before'
        verdict='ValueError'
    else:
        assert role=='after'
        assert ans['meta']['tokens']==len(a.split())
        verdict='accepted'
    print(json.dumps(dict(role=role,version=sys.version.split()[0],unicode=unicodedata.unidata_version,
             status=verdict,decimal=decimal,non_decimal=others,characters=sys.maxunicode+1 if decimal else None,
             group=hashlib.sha256(json.dumps(differences).encode()).hexdigest())))
if __name__=='__main__':main()
