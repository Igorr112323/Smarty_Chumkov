"""Build-time precompilation of project regex literals with the matching CPython compiler."""
import sys,json,re,hashlib
def main():
    if sys.implementation.name!='cpython' or sys.version_info[:3]!=(3,10,11):raise RuntimeError('CPython 3.10.11 required')
    import _sre,sre_parse,sre_compile
    groups=[]
    for pattern,flags in json.load(sys.stdin):
        ordinary=re.compile(pattern,flags)
        parsed=sre_parse.parse(pattern,flags)
        code=sre_compile._code(parsed,flags)
        # The same signature as sre_compile.compile, with no instruction rewriting.
        groupindex=parsed.state.groupdict
        indexgroup=[None]*parsed.state.groups
        for k,i in groupindex.items():indexgroup[i]=k
        args=[pattern,flags|parsed.state.flags,list(map(int,code)),parsed.state.groups-1,groupindex,indexgroup]
        exported=_sre.compile(*args[:5],tuple(indexgroup))
        assert ordinary==exported
        assert ordinary.pattern==exported.pattern and ordinary.flags==exported.flags and ordinary.groups==exported.groups
        assert ordinary.groupindex==exported.groupindex
        groups.append([flags,args])
    payload=dict(magic=_sre.MAGIC,codesize=_sre.CODESIZE,groups=groups,version=sys.version.split()[0])
    print(json.dumps(payload,separators=(',',':')))
if __name__=='__main__':main()
