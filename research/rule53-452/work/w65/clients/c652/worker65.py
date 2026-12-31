"""CP310 or CP312 child. Only activated by a staged run. Strictly direct, verify, version, or local serve."""
import sys,os,hashlib,stat
from pathlib import Path
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
        and TOP==Path('F:/Smarty_Chumkov_work/work/w65/clients/c652') and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Use the isolated interpreter on F')
PIN={
  "browser65.cjs": "77a3a8677c21e8b32b085cbff961cb8e099c3861b4e19fd65d21e43369ec999b",
  "extended65.py": "6bb4a5a86bc61864a0890a5d1018d7a7c11523bb562dc852dc4673d1f3b8318b",
  "integrity65.py": "2cc65c0455185850076ddae1c9797b23a2f6b1af7113cba31c419c171a519b1e",
  "members65.json": "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3",
  "owner65.py": "833db3344b06613149c52566909df3abb1d6c19f719b4954a0fe621fde329e71",
  "plan.md": "087aad93bf9b40046ac27daa847f00ef9cad9cc8de03cb92f4af488aa5c0c209",
  "probe65.py": "9c9b0d98674fc2260a80dc5f9ecc55547404a3bf484d08c2f13a18081e6b68a2",
  "recount65.py": "4691a3c380e9d97b6223aead32c79028a140d8c202d9d9909e6b6fcda77f3b10",
  "registration.json": "cb51d53583b897c9ab3310b03acb2de452ff083f318c4c70d981b4a6a7d70f4b",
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
    need(init['synthetic_only'] and init['stage']=='C65.2' and init['controls']['worker65.py']==H(local(Path(__file__))),'child start')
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
