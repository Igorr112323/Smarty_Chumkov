"""CP310 or CP312 child. Only activated by a staged run. Strictly direct, verify, version, or local serve."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w66/clients') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "77a3a8677c21e8b32b085cbff961cb8e099c3861b4e19fd65d21e43369ec999b",
  "probe65.py": "3c0203034f8ea3eed1cbb85048a7ab0777df6d1b52978dbdbb53b829de5632f0",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "specimens65.py": "e4bf6f72023aff3943b3406b0996862f9abe03e8702670c0e0a5ea60da988ace",
  "extended65.py": "6a56e84ff1c32da6f38fde3bfe261994d60cfa8308aa13064d58df2509e4de4d",
  "transport65.py": "fd3d9b1fab156046cac2885584155cd676f60c5f301f5253d67468207eb9a273",
  "recount65.py": "73787ffff88d23619d1278251e2f374cc0e181fe4cc2eea557d8259caed05798",
  "integrity65.py": "7208bcd729884922546cb056413dfc1160cc61682cb98bf5c5d28f322df54af1",
  "plan.md": "4f4dbf1148a4cb11b23621f571beb5e242d1222a8688234eea1124f23f6837da"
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
    need(init['synthetic_only'] and init['stage']=='C66.1' and init['controls']['worker65.py']==H(local(Path(__file__))),'child start')
    need(all(init['controls'][k]==v for k,v in PIN.items()),'child controls')
    need(arm in init['references'],'child arm')
    need(inventory(root/'package')==init['identity']['files'],'child staged package')
    if kind=='direct':
        need(not args,'direct arguments')
        enter(root,False)
        report=full_direct(folder,init['identity']['technical'],init['tier'])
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
