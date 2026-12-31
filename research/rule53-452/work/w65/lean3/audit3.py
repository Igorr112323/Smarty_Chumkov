"""Offline report reconstruction. Only reads signed, already-recorded L3 results and local copies."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
PINS={
  "cases3.py": "6282eacfd78762d1d93f6522e615acac3149f2f4a413b8d220ffdc41f90a5a83",
  "census3.py": "42631e5ce329fe98cd09ccbae75545a20923c26c768eb3eeee62e8bd1fb9cd1f",
  "census3b.py": "ca680a0072d151a88d6fe2b88b4f496e94ef15409ef1827671ddf9f7f5786889",
  "check3.py": "20105ab1a83dc332ee8170a6e594a4c18b0226d98760ea04d254f7b445526f48",
  "check3b.py": "c2c6232e00939ecfebeffdcd1c6ebcbe3a30e0695fb7f9825d3514965f8ac99a",
  "check3v2.py": "be4195a7f8dfbf3ac8bf59140e73bc6ac20a266856989abd476394c22d4b6a7e",
  "checks-v1-310.json": "46e886703a905b3ce8608949f84780972a57af49fa0803496fab0ced81daadcc",
  "checks-v1-312.json": "08e99658f7edaee95503f01bf908ccc374409a5e31d1e10f4ead8294ed614afe",
  "checks-v2-310.json": "7a24f7a046125ac0d22960165ac2165c53f62eb8843ecf799ce49672e8e541a8",
  "checks-v2-312.json": "2f132de5b09fef1a7f49af65801cf826b2b71940b804b5395296c854a42f3e01",
  "Compare-ABI-B.ps1": "4a6d4b4f60f118fa47a06cb55bc655873dfb0984092ac29a4f5367aee54595d5",
  "Compare-ABI.ps1": "7745c97c4b06d8db2463f83b180056099f45df4f800e8489a48d733537f687c3",
  "cross-results.json": "df2d7d016e9e98d8a6af2615ecfec4ecba88408ce711c6a23bd4d784df30a743",
  "cross3.py": "d09ebd730e5c7ecfc81c84cd11ec7917fa3acbd7527846ee29bbdc80df3a84ab",
  "cross3b.py": "8d977ac322ec37d8be555de548b2bbe9da6c2ee3f2eebab6dec52777a8a0ac1f",
  "guard3.py": "3d5db7c2bd2b4bf9feeca60315022930bef61de8d5a0c8d155bcfde1b5c380ec",
  "incident-census.txt": "75e50d12bf205aae813e295000ab84343d7437e4a7a63c0e8a0410a47dcac5ef",
  "incident-check3.txt": "8ce150e811961a23e3348eccc259c9556135d1600b3850d823b54eda8cb9340a",
  "incident-cross.log": "5360757f5871014788049351ec670ff44bb115a96c93be66fad9556808e6f622",
  "incident-surface.txt": "65e83f9a605b55db299012292cfa32d94cd90b1a0c0c02d2a4715fad893615b2",
  "plan-census.md": "73e94d57221ee18eee0ecc20cb1291499ba83c4ebc117665ac21a96893bacce9",
  "plan-check.md": "812439798f29949a565bfdf21d01ad99e3c69cca4d68d4e599001d51c75a26e1",
  "plan-cross.md": "95e8fe57925ede06a0cd2179c4863ab0ebb833a40a80fbc47c2f1a04603d9260",
  "plan-crossb.md": "862c5777c44552d53d8f73133a52dddc0610ef60b592806d885e849081d8c347",
  "plan-v1.md": "9f9841dc6dc7a9411a4046430037b373ad37afd536ab4e1e0d2ffb29fc947da9",
  "plan-v2.md": "7653b72d27e6d8b0c944b775813d84c09d8a7d4ec96f3cc94d014bb47688d507",
  "plan.md": "9ad2b174dd5ebc1d696762b4f24dee9108d73819d2de54f62a53f9ed5c9ba2b8",
  "preparation-v2.json": "8ca3eb9eaba5495edfd1ece415d48113011d195de5fa2012b4b8512ee9f9fc0c",
  "preparation.json": "3550debb04437d9956be98c10c3eb5c1b19c9ab78210ca3e7f3c9fefdd8196ad",
  "prepare3.py": "d6d54599788fd2fde88d254772014fa9051f9ccaf6a28c5aa99162c747569b9b",
  "prepare3v2.py": "b7c21a97854a9a49fce44f25679a97da9e5bb49e452bd73c6bc1b7d3f0ca5af9",
  "profile-l2-310.json": "8ac9cb52ac001530a5c0ef0ab3ced57ce2a7a5238c3de5a66ddc40ce01a3cacc",
  "profile-v1-310.json": "f048e1555c7e7a3c7c1db86703f2eede3d3f710e891a3d2b2b32fd234cadc821",
  "profile-v2-310.json": "3ab955875b5ee519308cc134f144e422b9cf3c6b6f135cecc131d942435087f4",
  "registration.json": "9a6286320643ad7b7464dfa998a5735bb502551eb3411135afc40966993b22cb",
  "SessionL3.ps1": "a7cdc757a3effdcafa09017674271b5fdbed0c993a532abec708d1d6215f2368",
  "stage3.py": "f792c4ecabcedd225c29c32cf2c137a82a6e7f0c13a51d9e3229a0f6a92daa2e",
  "stage3v2.py": "1eb5ae9bf4dd4518a4026a35e051c9eab2d114a361ebd6f318a536a279fb63d4",
  "surface3.py": "6e827539de2996afd939e2bb09766907a0662d35e160fb59cfdb82424901d394"
}
def H(data):return hashlib.sha256(data).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def read(name,digest=None):
    path=HERE/name
    check(path.resolve()==path and path.stat().st_nlink==1,'plain '+name)
    raw=path.read_bytes()
    check(H(raw)==(digest or PINS[name]),'digest '+name)
    return raw
def get(name):return json.loads(read(name))
def main():
    for k in PINS:read(k)
    first=get('checks-v1-310.json')
    out=dict(source='technical L2 width-347',plan=PINS['plan.md'],registration=PINS['registration.json'],
             public_hash=H(json.dumps(first['outputs'],sort_keys=True,separators=(',',':')).encode()),
             pairs=first['cases'],per_variant=first['each_variant'],valid=first['valid_each_variant'],
             abi=['3.10.11','3.12.14'],snapshots={},timing=False,official=False,archive_build=False)
    for v,file,method in [('v1','preparation.json','stage3.py'),('v2','preparation-v2.json','stage3v2.py')]:
        prep=get(file)
        receipt=prep['receipt']
        note=json.loads(read('scratch/'+v+'/metadata.json',receipt))
        check(note==prep['summary'] and note['proof']['program']==PINS[method],'version '+v)
        for k,delta in note['changes'].items():
            check(not k.startswith('spanver/_rules53/') and k.endswith('.py') and '..' not in k,'code only')
            read('scratch/'+v+'/'+k,delta['after'])
        for abi in ('310','312'):
            row=get('checks-'+v+'-'+abi+'.json')
            check(row['matches'] and row['outputs']==first['outputs'] and row['steps']==first['steps'],'same outputs')
            check(row['input']==receipt and row['source']==note['changes'],'signed result')
            check(row['additional']['direct']==first['additional']['direct'] and
                  row['additional']['notice']==first['additional']['notice'],'direct calls')
            check(len(row['reject'])==26 and row['static_adapters']==first['static_adapters'],'guard checks')
            check(row['size']['estimates']['9']['growth']<=3072,'estimated DEFLATE')
        out['snapshots'][v]=dict(controller=PINS[method],receipt=receipt,names=sorted(note['changes']),
                plain=note['size']['plain_growth'],deflate9=note['size']['estimates']['9']['growth'])
    graph=note['graph']
    check(graph['visible']==75 and graph['v1']==graph['v2'],'graph')
    out['native_graph']=dict(count=graph['visible'],sha=graph['names'],entry='spanver.cli')
    out['cross']=get('cross-results.json')
    check(out['cross']['same_process_L2_V2'] and out['cross']['public']==38,'in-process results')
    out['cross']['first_strict_read']='FAILED compact memo-vary'
    rows={}
    prior={}
    for index,version in enumerate(('l2','v1','v2')):
        records=get('profile-'+version+'-310.json')
        check(len(records)==6 and len({v['case'] for v in records})==6,'profile cases')
        for tag in records:
            key=tag['case']
            item=tag['prior'],tag['result'],tag['calls'],tag['resources']
            check(item==prior.setdefault(key,item),'profile equivalence')
            rows.setdefault(key,[]).append([tag['source_count'],tag['source_bytes'],
                  sum(map(len,tag['regex'].values())),tag['counts'].get('evidence34.claims',0)])
    for k,v in rows.items():
        check(len(v)==3 and v[2][0]<=v[0][0] and v[2][2]<v[0][2],'profile criterion '+k)
        if k.startswith(('memo-word','memo-vary','memo-none')):
            check(all(v[2][i]<v[1][i] for i in range(3)),'V2 scope')
    out.update(profile_columns=['modules','source_bytes','regex_compile_calls','claim_calls'],
               profile_versions=['L2','V1','V2'],profiles=rows)
    return out
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,separators=(',',':')))
