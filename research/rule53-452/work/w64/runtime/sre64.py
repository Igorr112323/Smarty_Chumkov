"""Build-time adapter for the exact native CPython re compiler on the target interpreter."""
import sys,os,re,json,hashlib,unicodedata,_sre
def signature():
    return (sys.implementation.name,sys.version_info[:3],sys.implementation.cache_tag,
            sys.platform,sys.byteorder,sys.maxsize.bit_length(),unicodedata.unidata_version,_sre.MAGIC,_sre.CODESIZE)
def compile_native(pattern,flags):
    if sys.version_info[:3]==(3,10,11):
        import sre_parse as parser,sre_compile as compiler
    elif sys.version_info[:3]==(3,12,14):
        from re import _parser as parser,_compiler as compiler
    else:raise RuntimeError('Use an explicitly supported compiler')
    parsed=parser.parse(pattern,flags)
    code=list(map(int,compiler._code(parsed,flags)))
    names=parsed.state.groupdict
    index=[None]*parsed.state.groups
    for k,i in names.items():index[i]=k
    params=(pattern,int(flags|parsed.state.flags),code,parsed.state.groups-1,names,tuple(index))
    first=_sre.compile(*params)
    actual=re.compile(pattern,flags)
    assert first==actual and (first.groups,first.groupindex,first.flags)==(actual.groups,actual.groupindex,actual.flags)
    sample=('🚲 Цех ждёт 3,7 км. 19.01.2018. Не случилось. При этом было 132 ₽. Утром! \n'
            'Установлено в 2026 году, однако позднее случилось иное.\r\n## 433\n31/12/2020')
    assert list(first.findall(sample))==list(actual.findall(sample))
    assert [m.span() for m in first.finditer(sample)]==[m.span() for m in actual.finditer(sample)]
    assert first.sub('#',sample)==actual.sub('#',sample)
    return (flags,params)
def main():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site
    values=json.load(sys.stdin)
    assert sys.version.split()[0]==sys.argv[1]
    obj={'abi':signature(),'tables':[compile_native(p,f) for p,f in values]}
    print(json.dumps(obj,separators=(',',':'),sort_keys=True,ensure_ascii=True))
if __name__=='__main__':main()
