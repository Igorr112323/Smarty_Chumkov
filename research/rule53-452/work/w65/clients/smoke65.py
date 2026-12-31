"""One isolated short developer probe. No browser, EXE, candidate, child process or repository import."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w65/clients') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "77a3a8677c21e8b32b085cbff961cb8e099c3861b4e19fd65d21e43369ec999b",
  "integrity65.py": "fe3bdd16084017f32688c562587e50d8b7773bdbf20194f4d495a48cbf12df69",
  "members65.json": "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "plan-cases.md": "bbbc04daa92b5840b0c270b7db491cbe6db552662e763a53154512cdb48cad37",
  "plan.md": "736e71e8e747c36b9385670e891010fa3cbfe81664020af33926b97934839a16",
  "probe65.py": "3c0203034f8ea3eed1cbb85048a7ab0777df6d1b52978dbdbb53b829de5632f0",
  "registration.json": "686920bcf3023c03896a4084251fcbece4408e09fd710c664fa9d556afb3d4fc",
  "specimens65.py": "e4bf6f72023aff3943b3406b0996862f9abe03e8702670c0e0a5ea60da988ace",
  "transport65.py": "fd3d9b1fab156046cac2885584155cd676f60c5f301f5253d67468207eb9a273"
}
def lock():
    for name,h in PIN.items():
        fn=TOP/name
        st=fn.lstat()
        if fn.resolve()!=fn or st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT or st.st_nlink!=1 or hashlib.sha256(fn.read_bytes()).hexdigest()!=h:
            raise RuntimeError('Changed dependency '+name)
lock()
sys.path.insert(0,str(TOP))
from transport65 import *
def main():
    environment()
    need(len(sys.argv)==2 and re.fullmatch(r'debug[0-9]{2}',sys.argv[1]),'debug label')
    sys.addaudithook(net_guard)
    packet,art=archive(BASE,BASE_SHA)
    need(art['technical'],'fixed baseline only')
    port_free()
    run=mkdir(HERE/sys.argv[1])
    init=emit(run/'start.json',dict(utc=now(),scope='in-process probe',technical=art,controller=H(local(Path(__file__))),
        dependencies=PIN,synthetic_only=True,product_processes=0,browser=False,candidate=False,releases=0))
    try:
        pkg=unpack(packet,run)
        spec=stage(run,'quick')
        need(len(spec['valid'])==7 and not any(q['long'] for q in spec['valid']),'quick only')
        os.chdir(run)
        enter(run,True)
        report=direct(mkdir(run/'direct'),True,'quick')
        cli=run_checks(run,mkdir(run/'cli'),report,cli_py,debug=True)
        with embedded_server():http=service_checks(run,mkdir(run/'http'),report,art['page'],debug=True)
        need(inventory(pkg)==art['files'],'runtime package changed')
        lock()
        parts={n:{k:v[k] for k in ('passed','total','failed')} for n,v in (('cli',cli),('http',http))}
        ok=report['integration_discriminated'] and cli['ok'] and http['ok']
        out=dict(start=init,synthetic_only=True,technical_probe=True,application_subprocesses=0,
             direct=metadata_log(report),in_process=parts,ok=ok,independent_client_tests=False,
             shared_server=False,release=False,contract_evidence=False,
             records={n:H(local(run/n)) for n in ('direct/direct.json','cli/complete.json','http/complete.json','inputs/spec.json')})
        print('Developer probe',emit(run/'complete.json',out),flush=True)
        print(js(out).decode(),flush=True)
        return 0 if ok else 2
    except Exception as e:
        report=show_error(e)
        emit(run/'incident.json',report)
        print(js(report).decode(),flush=True)
        raise
if __name__=='__main__':raise SystemExit(main())
