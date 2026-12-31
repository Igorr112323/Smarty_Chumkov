"""Technical i8a rehearsal only, initialise its registered modules before checking."""
import bindpublic65 as pre
p=pre.OPEN/'prelude'
assert pre.sha(p/'plan.md')==pre.read(p/'registration.json')['plan']
assert pre.sha(pre.Path(__file__))==pre.read(p/'registration.json')['script']
assert len(pre.sys.argv)==1
key='f36b5be3de3e49fd4545c84be7dcc46b948c4740703f4dd418ee594a3d914d98'
pre.verify_header(key)
s,check=pre.pinned('shift')
assert s['fixed']==720 and check['script']=='857865957fde7e11dcff7fa1adf0d4737b7229e0b72cd1911869a59cb0d7a733'
pre.qualify('demo',key,'fiction')
