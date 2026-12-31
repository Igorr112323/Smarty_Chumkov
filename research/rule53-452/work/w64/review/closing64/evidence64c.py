"""Confirm signatures without touching corpora, validation cases, or semantic test records."""
from pathlib import Path
import json,os,sys,hashlib,datetime,re
HERE=Path(__file__).resolve()
W=Path(os.environ['WORK64'])
O=Path(os.environ['OUT64'])
F=O.parents[1]
PIN={
  "work/w64/qualification/release-lock.json": "fa18c3be69b40023a4b23793b788be723612fcec83008f61d0377d090b081c8d",
  "work/w64/qualification/open150/complete.json": "66bb24bf99c9aa2346b3eabfad87effab6200bec8a773621b8f5bdc3073621de",
  "work/w64/qualification/m7/result.json": "887fa4cccd61690974d32ebb753a8a339699983388d74e7528709a91d251d021",
  "work/w64/calibration/confirmation/summary.json": "b3f33b479eb9c4af8ce1635222b80314df4ebff6a30e4a5c2b3a628485c07d94",
  "work/w64/calibration/confirmation/metrics.json": "141f265131f052c2633984c4ebb936a2e95f0152af219a64a75976ec81da47db",
  "work/w64/qualification/storage/confirmation/complete.json": "4e56857d8445bc825cbeac88fdc4a518024d85d6e10ba84f58826bc9b3c3ff9a",
  "work/w64/qualification/supplement/contrast/complete.json": "be97bbfe124d6802eb3f10a87155b09b63f6ed86981511f425167caab8987861",
  "work/w64/posix/confirmed/complete.json": "aa81838bb8253855896e3bd40f8b5ae771ab2470dbff98adc6a17b9f8295a90e",
  "work/w64/regression/confirmation/summary.json": "6affd50ce632aa924721cc22ddc4cb9df5135f91050f53761df7d6fc0547e8b1",
  "work/w64/clientsnext/confirmation/complete.json": "439ed1aca8a10af84e90a0fc8d5d23d05c5cf50febabdfd0e7e432943abb1cf8",
  "outputs/wave64/contract64/proof.json": "28ab2dbd29c54cac189a2663ddb2f098d4561c5ba603672a133b8e8f5872be03",
  "outputs/wave64/result/manifest.json": "a83f0f4289d9ecdefd74b20803f77d10c29796f34cdc19954d15a8370d79ba19",
  "work/w64/review/panel-check/final64/complete.json": "31c1a496a24fc2c5741bab24da3a5e42168126e2febf1fc15c70c835cc842b4c",
  "outputs/wave64/client-report/index.json": "d9f64c5eea40829f409ed036706eb72586807effd4f1e53dd89e82479186aadd",
  "outputs/wave64/client-report/README.md": "e635fb53d76d41aaa1bf86cb9ff2172eeb34a215cc86afecca1418017c42b710",
  "outputs/wave64/REGRESSION-NOTE.md": "8c24b9343f024b490c3d00fb428b1869799417d01974449f3e7f21b59d48d9b8",
  "outputs/wave64/checkpoint10.json": "79b93e3894381e0746612413389fad06ffb697136c1d1a5002fcbd18fd55acc9",
  "outputs/wave63/REQUIREMENTS.md": "008231569309f54396edb4688f7b1931d47b0fe19af988e690ed0564ed1e5eff",
  "work/w64/qualification/timing/complete.json": "81f6e0123b6043114c13e0ddf3950e6eeee022e4d8561204edbb8e0b37680ebb",
  "outputs/wave64/RESULTS.md": "e7adac14c2bbaa78b0b31258798cac0a2093329ed9eda40a12d88039bfe0825b",
  "outputs/wave64/COMMANDS.md": "e3b3b7262c19f300876ca3a0cd5b77d4b1859ebb69e7f06b0298d2309d854500",
  "outputs/wave64/CONTINUE_RESEARCH.md": "9ceffe2339147fefe58dd1e4cd7d3523794e177f0c82f9bf1741cac3697242b9",
  "work/w64/review/document64/plan.md": "7f15f0bc469ad194f1ad391da80deb77104a32c8d9cfb793bb77a357dc96f74a",
  "work/w64/qualification/speed48/comparison.json": "a412fb06f2a865f4b3ecfd486bae03a2a0c292fbc3afaec3c65703b34eb11fbb",
  "outputs/wave64/times.csv": "c1608f275338516c5d87c4bf02b7d74a213eeb56bccc69312dde1fbe59804ab7",
  "outputs/wave64/samples.csv": "08b73ff2a6fa18110f16b7e5a7c43d1c18631f23c1a10fc5ee8c4ec44a063049",
  "work/w64/review/closing64/NOTICE.md": "3965f1d61b7497ab248f6a76fbec183349b464c1bbefd3bcea4b72660a9f5f94"
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,b):
    assert p.parent==O and p.resolve()==p
    with p.open('xb') as out:out.write(b);out.flush();os.fsync(out.fileno())
    return sha(p)
def check(p):
    p=p.resolve()
    assert p.is_file() and F in p.parents and p.drive=='F:' and p.suffix.lower() not in ('.jsonl','.parquet')
    assert not any(x in p.as_posix().lower() for x in ('/open150/','/m7/','/held','/test301','/extra/','/splits.json'))
    return p
def build():
    assert F==Path('F:/Smarty_Chumkov_work') and W==F/'work/w64' and HERE==W/'review/closing64/evidence64c.py'
    doc=HERE.with_name('NOTICE.md')
    assert sha(doc)==PIN[doc.relative_to(F).as_posix()]
    if not (O/'NOTICE.md').exists():save(O/'NOTICE.md',doc.read_bytes())
    assert doc.read_bytes()==(O/'NOTICE.md').read_bytes()
    files={};prior={}
    def add(p,key=None):
        assert check(p)==p
        sig=sha(p)
        if key is not None:assert sig==key,p
        files[p.relative_to(F).as_posix()]=sig
    for n,h in PIN.items():
        if '/open150/' in n or '/m7/' in n:prior[n]=h
        else:add(F/n,h)
    for base,file in [('result','manifest.json'),('contract64','proof.json')]:
        for n,h in load(O/base/file)['files'].items():add(O/base/n,h)
    for item in load(W/'qualification/release-lock.json')['products']:
        for field in ['zip','exe']:
            if item.get(field):
                p=F/item[field];add(p,item[field+'_sha256'])
                assert item[field+'_bytes']==p.stat().st_size
    for n in ('NOTICE.md','checkpoint10.md','client-report/cases.csv','client-report/analysis.json'):add(O/n)
    for p in (HERE,HERE.with_name('evidence64.py'),HERE.with_name('evidence64b.py'),HERE.with_name('mdnote.md'),HERE.with_name('mdnote2.md'),HERE.with_name('time64.py'),HERE.with_name('aggregate64.py'),W/'review/Session64.ps1',
              W/'qualification/seal52.py',W/'qualification/speed48/engineering.csv',W/'qualification/speed48/profiles.csv',
              W/'runtime/release52/release-exe-xgp/failure.json',W/'plan.md',W/'qualification/plan.md',
              F/'outputs/wave63/tables/history-results.csv'):add(p)
    for name in ['RESULTS.md','NOTICE.md','COMMANDS.md','CONTINUE_RESEARCH.md']:
        md=re.sub(r'(?ms)^~~~[^\n]*\n.*?^~~~\s*$','',(O/name).read_text(encoding='utf-8-sig'))
        for url in re.findall(r'\[[^\[\]\n]+\]\(([^)$\n]+)\)',md):
            if not url.startswith(('http:','https:','#')):
                target=O/url.split('#')[0]
                assert target.exists() and F in target.resolve().parents,(name,url)
    body=dict(files=files,historical_evidence_no_reopen=prior,assembled_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              no_new_predictions=True,counts_only=True,protected_opened=False,not_independent=True)
    sig=save(O/'evidence64.json',(json.dumps(body,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    print('Saved',sig)
    verify(sig)
def verify(sig):
    p=O/'evidence64.json'
    assert sha(check(p))==sig
    x=load(p)
    for n,h in x['files'].items():
        assert sha(check(F/n))==h,n
    assert len(x['historical_evidence_no_reopen'])==2
    print('Verified W64',len(x['files']),'historical receipt refs',len(x['historical_evidence_no_reopen']),sig)
if __name__=='__main__':
    if sys.argv[1:]==['build']:build()
    elif len(sys.argv)==3 and sys.argv[1]=='verify':verify(sys.argv[2])
    else:raise ValueError('build | verify sha256')
