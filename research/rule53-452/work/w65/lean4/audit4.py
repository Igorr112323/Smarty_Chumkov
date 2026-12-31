"""Offline audit of L4 technical evidence. No product imports or archive building."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={
  "cases4.py": "6282eacfd78762d1d93f6522e615acac3149f2f4a413b8d220ffdc41f90a5a83",
  "census4.py": "4346146a4ff9e4c1424d066441f9abce3c3a07d2253b321469fb9bf848dec5aa",
  "check4.py": "2ba5bb3478b04bc889edc6fc08b11c9ffd9b1062b2274a5be44647de2138c5ee",
  "checks-310.json": "08582f2f090350e13bfd130c07d616e63698b56d1d6ecaf911d07aadff92e9cf",
  "checks-312.json": "7b8b7bd3db4ae90104d9ef9d3c63a08ae11b5f7b73a5583dda44b16353891e02",
  "guard4.py": "47a8cd8c225c214f0d9e87d49ced8c3c739c47e841d21862e00ec7b3c5d302e1",
  "orders-310.json": "3a9e18efdc29e83f8aae16b6be819169998bf5b5cb4b7af9d5b1b98f57e3c835",
  "orders-312.json": "f26d7360440f9b7972b5e09648caca99e3587e2730eb33f42d9e7d3cfa418234",
  "plan.md": "b77bec15e972329d119b42ecd791e24ae6d533c03790c7a6e45c1144e7c740bb",
  "preparation.json": "c8010c94f527ae2d7b79c120c824b9b3350e7459161753da3e7cf99f943fb301",
  "prepare4.py": "7021fb8492bb4589df3eb5b74055140535d8bd17cc93c23a193f6394240ec5a6",
  "registration.json": "240a28537d2a922c8b9eb9d3a8ecbc7c1ebe3cf34d71ebe12d18dff1dd19efbb",
  "runtime4.py": "4b606770f5940e1c480bb7f38b16e154f086de872d7e64f401f5d61c8f44c16e",
  "SessionL4.ps1": "dc4a20eba56b31c984cb00939f60b50dd27ad0d2389b4e3b4b71516010e1d1cb",
  "sources-310.json": "71203121a0d65f7a4fe2c465d51f03d7e43ce65e109a20f4f0cb728a973394b9",
  "sources-312.json": "07a31330b1d34ee51359fcc9bc3e13ff6b541a6f95d9ed66d1bf8b32aca2467b",
  "stage4.py": "9eaa1fe227f277082bccaa386670e2812a8cfa868c7c22252365f9f7287dcb2d"
}
def H(b):return hashlib.sha256(b).hexdigest()
def js(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def need(ok,s):
    if not ok:raise ValueError(s)
def read(name,sha=None):
    p=HERE/name
    need(p.resolve()==p and p.stat().st_nlink==1 and p.is_relative_to(HERE),'physical file')
    raw=p.read_bytes()
    need(H(raw)==(sha or PINS[name]),'digest '+name)
    return raw
def get(name):return json.loads(read(name))
def main():
    for k in PINS:read(k)
    registered=get('registration.json')
    need(registered['plan']==PINS['plan.md'],'plan')
    receipt=get('preparation.json')
    item=json.loads(read('scratch/receipt.json',receipt['sha256']))
    need(item==receipt['receipt'] and item['stage']['program']==PINS['stage4.py'],'parent')
    for k,v in item['stage']['changes'].items():
        read('scratch/v2/'+k,v['before'])
        read('scratch/a/'+k,v['after'])
    need(item['graph']['count']==75 and len(item['reject'])==33,'graph and mutations')
    check=get('checks-310.json')
    second=get('checks-312.json')
    need((check.pop('executable'),second.pop('executable'))==('3.10.11','3.12.14') and check==second,'two environments')
    need(check['receipt']==receipt['sha256'] and check['samples']==38 and check['per_variant']==76 and check['matches'],'checks')
    rows={}
    orders={}
    for abi in ('310','312'):
        sources=get('sources-'+abi+'.json')
        need(len(sources)==12,'profiles')
        order=get('orders-'+abi+'.json')
        need(len(order)==14,'seven first imports')
        for mode in ('v2','a'):
            owners=check['owners']['before' if mode=='v2' else 'after']
            for row in order+sources:
                if row['tree']!=mode:continue
                need(row['owners']==owners,'actual definitions')
                need(row['abi']==('3.10.11' if abi=='310' else '3.12.14'),'ABI')
            a={v['tag']:v for v in sources if v['tree']==mode}
            b={v['first']:v for v in order if v['tree']==mode}
            need(len(a)==6 and len(b)==7 and len({v['signature']for v in b.values()})==1,'complete reports')
            for tag,r in a.items():
                need(r['before']==['spanver/__init__.py','spanver/module.py','spanver/locate.py','spanver/types.py'],'pre-import')
                entry=[r['count'],r['byte_count'],len(r['on_import']),len(r['during_verify'])]
                cell=rows.setdefault(tag,{})
                need(cell.setdefault(mode,entry)==entry,'same costs in both ABI')
                need(cell.setdefault('result',r['result'])==r['result'],'same result')
            for name,r in b.items():
                entry=orders.setdefault(name,{})
                need(entry.setdefault(mode,len(r['initial']))==len(r['initial']) and r['instances'],'import')
                need(entry.setdefault('result',r['signature'])==r['signature'],'first module')
    for tag,row in rows.items():
        need(row['a'][0]<row['v2'][0] and row['a'][1]<row['v2'][1],'strict source reduction')
    return dict(controller=PINS['stage4.py'],verified_abis=['3.10.11','3.12.14'],before=item['before'],route=item['after'],
       member_delta=item['stage']['changes'],size=item['size'],graph=item['graph'],public_digest=check['result_sha'],
       argument_digest=check['argument_sha'],samples=check['samples'],per_variant=check['per_variant'],
       independent=len(check['more']['independent']),owners=check['owners'],order=orders,source=rows,
       columns=['source_files','source_bytes','on_product_import','inside_verify'],real_exe=False,benchmark=False)
if __name__=='__main__':print(js(main()).decode())
