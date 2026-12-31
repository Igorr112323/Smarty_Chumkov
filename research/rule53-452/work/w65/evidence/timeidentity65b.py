"""Cross-check the arm names with binary identity for every timing row."""
from evidence65 import *
from decimal import Decimal as N
RELEASE='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
REPORT='cc765ea32221445de787fc8498278da9d778d603c9aeabb1748f4f25ab2a081c'
SUM='e09542006309afed3736c8ca91b67ef28cd78168fe88745437201d7d1625503d'
ROOT=U/'timing/runs/release01'
DIR=O/'latency'
BASE='c226e464b5e49fc688fa8475cc94546e5ebcd1351e1df700b8767db4dc72d2e1'
def rows(p):return list(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines()))
def main():
    validate()
    r=read(U/'qualification/release.json',RELEASE)
    p=read(ROOT/'complete.json',REPORT)
    ss=read(ROOT/'session.json',p['session'])
    s=read(DIR/'index.json',SUM)
    v=read(DIR/'verified.json',s['source'])
    assert s['release']==RELEASE and s['inputs']==REPORT==v['report']
    m=ss['material']
    assert m['compact']['zip']==r['zip_sha256'] and m['compact']['variant']==r['method']=='rule53-vessel-2'
    assert m['compact']['receipt']==r['receipt_sha256'] and m['rule53']['zip']==BASE
    assert m['rule53']['external']=='96422483768fdfbffafbfcecb8326ee8bcf5f8ba198da6b8f737e18e476d09ec'
    original=rows(check(ROOT/'results.csv',p['csv']))
    obs=rows(check(DIR/'samples.csv',v['files']['samples.csv']))
    l=rows(check(DIR/'limits.csv',s['files']['limits.csv']))
    d=rows(check(DIR/'cases.csv',s['files']['cases.csv']))
    def identity(arm):
        new=m[arm]['zip']==r['zip_sha256']
        assert (arm=='compact')==new
        return dict(release=r['method']if new else '0.2.3 + external rule53',role='frozen'if new else 'historical',zip_sha256=m[arm]['zip'])
    ix={(a['series'],a['scenario']):a for a in original}
    assert len(d)==len(ix)==44 and len(obs)==184
    for row in d+obs:
        a=ix[row['series'],row['scenario']]
        arm,ver=row['series'].split('-')
        assert a['arm']==(arm+ver if arm=='compact'else arm) and row.get('arm',arm)==arm
        assert ver=={'3.12.14':'312','3.10.11':'310'}[a['python']]
        assert a['zip']==m[arm]['zip'] and a['variant']==m[arm].get('variant','external rule53')
        assert a['result_sha256']==row.get('sha',row.get('receipt'))
        assert a['section9']==row['section9']
        assert a['python']==row.get('abi',row.get('python'))
        if 'phase'in row:
            q=int(row['rep'])
            assert N(a['cold_seconds' if q==0 else 'warm'+str(q)])==N(row['seconds'])
    result=[]
    for arm in ('compact','rule53'):
        for scope,shown in [('all',''),('protocol','True'),('extra','False')]:
            for n in [1000,10000,50000,2000000]:
                for phase in ['cold','warm']:
                    group=[x for x in obs if x['arm']==arm and int(x['chars'])==n and x['phase']==phase and
                           (not shown or x['section9']==shown)]
                    if not group:continue
                    worst=max(group,key=lambda x:N(x['seconds']))
                    applied=[x for x in group if x['limit']]
                    ok=sum(x['passed']=='True'for x in applied)
                    if scope=='all':
                        [prev]=[x for x in l if x['arm']==arm and x['phase']==phase and int(x['chars'])==n]
                        assert int(prev['samples'])==len(group) and int(prev['passed']or 0)==ok
                        assert prev['max_s']==worst['seconds']
                    if applied:
                        assert ok==sum(N(x['seconds'])<=N(x['limit']) for x in applied)
                        assert len(group)==len(applied)
                    result.append(dict(**identity(arm),arm=arm,scope=scope,characters=n,phase=phase,observed=len(group),
                          limit_s=worst['limit'],passed=ok if applied else '',applicable=len(applied),
                          maximum_seconds=worst['seconds'],maximum_ms=str(N(worst['seconds'])*1000),
                          gap_seconds=worst['margin'],scenario=worst['scenario'],python=worst['python'],receipt=worst['receipt']))
    files={}
    for leaf,out in [('by-package.csv',result),('each-case.csv',[dict(**identity(x['series'].split('-')[0]),**x)for x in d]),
                     ('each-call.csv',[dict(**identity(x['arm']),**x)for x in obs])]:
        files[leaf]=save(DIR/leaf,table(out))
    rec=dict(inputs=REPORT,summary=SUM,script=sha(Path(__file__)),configuration=RELEASE,session=p['session'],variants=m,files=files)
    print('Time identity',save(DIR/'identity.json',encoded(rec)+b'\n'),len(result))
if __name__=='__main__':main()
