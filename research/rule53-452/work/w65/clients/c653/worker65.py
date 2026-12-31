"""CP310 or CP312 child. Only activated by a staged run. Strictly direct, verify, version, or local serve."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w65/clients/c653') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "02f9affa54c642b396e8808e8a7f0ceec19f82f42ca5e845463778f7788fed43",
  "extended65.py": "0c7ab95abe6a2a4f7ee11c8f5b4e11d4ee5d80b335b31f1e25b957d7ff541d74",
  "integrity65.py": "59f8a89a1eaa345399d9ae469b1bc3a3fa97062e14f6796dd5920afe0f759d9b",
  "members65.json": "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "plan.md": "67c87ac095b715e985b8f55a3c59802fb4bdb7fd49bba2fb28a4277a5afd3b04",
  "probe65.py": "30ebc8aac9bcada5a35300778a84cac34e50c5a53acd503c13984d3ba21352e8",
  "recount65.py": "59da14c424ad8b61627e5cdf2488a838d212d5a9580105cf94c2a51d9f5c69d7",
  "registration.json": "b2745ea8bfa70b80e3b7b732207ef5cc9752c807a87e853d769d4214cfe60bfc",
  "specimens65.py": "e4bf6f72023aff3943b3406b0996862f9abe03e8702670c0e0a5ea60da988ace",
  "tape65.py": "af4ea2956cd03c2c424bbcb5d9ae556364326de5ee458ec1b2194e3ee18c5e25",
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
import runpy
from extended65 import *
def main():
    kind,arm,start,*args=sys.argv[1:]
    need(len(sys.argv)>=4 and digest(start) and kind in ('direct','cli','http') and arm in ACTUAL,'child selection')
    need(sys.version_info[:3]==ACTUAL[arm] and H(Path(sys.executable).read_bytes())==PY[arm],'child ABI')
    folder=clean(Path.cwd(),TOP,True)
    root=folder.parent
    need(root.parent==TOP and re.fullmatch('run-[a-z0-9-]{2,40}',root.name) and folder.name==kind+'-'+arm,'child cwd')
    init=strict(local(root/'start.json',start))
    need(init['synthetic_only'] and init['stage']=='C65.3' and init['controls']['worker65.py']==H(local(Path(__file__))),'child start')
    need(all(init['controls'][k]==v for k,v in PIN.items()),'child controls')
    need(arm in init['references'],'child arm')
    need(inventory(root/'package')==init['identity']['files'],'child staged package')
    variant=staged_rule(root,init['identity'])
    if kind=='direct':
        need(not args,'direct arguments')
        enter(root,False)
        report=full_direct(folder,init['identity']['technical'],init['tier'],variant)
        print('direct',arm,report['inputs'],report['changed'],report['integration_discriminated'])
        return
    need(arm in init['arms'],'not assigned')
    if kind=='http':
        need(('http' in init['suites'] or 'gui' in init['suites']) and
            args==['serve','--host','127.0.0.1','--port','8765'],'server arguments')
    else:
        need('cli' in init['suites'] and (args==['--version'] or args[0]=='verify'),'CLI arguments')
    enter(root,kind=='http')
    sys.argv=['spanver',*args]
    runpy.run_module('spanver',run_name='__main__')
if __name__=='__main__':main()
