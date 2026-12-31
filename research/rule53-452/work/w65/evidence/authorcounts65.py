"""Count every registered authored exercise. Only summaries, no examples or predictions."""
from evidence65 import *
import quality65 as quality
OUT=O/'quality/authored'
A=U/'authored/a1'
SOURCE='ea1d3d30998f62b06e37364e075306a6623d96c4b2cf5d6793c7fa1b52370d1a'
ENTRY='c3209af1acbf8f8225d4b579e51b7bab8af33088c74714b20a9c612bf9fab259'
def main():
    validate()
    r=read(A/'complete.json',SOURCE)
    e=read(A.parent/'entry.json',ENTRY)
    assert e['closed']=='bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc' and e['boxes']==['i9','ff6ae9a6b00831c62baa765a4be5f0dd8ae7482227323707080c5f75bfdee9ba','i9a','0169fcfd9f52317ce76386af6e049a4008e69e3a68c5bde8c1105de743bb3f01']
    for path,idx in [('updated',0),('integrated',2)]:
        check(U/'package'/path/e['boxes'][idx]/'complete.json',e['boxes'][idx+1])
    assert r['authored_only'] and not r['official_acceptance'] and r['count']==763
    assert r['comparison']==dict(comparisons=763,different=0,token_mean_max=0.0)
    check(A/'start.json',r['start'])
    assert set(r['versions'])=={'3.10.11','3.12.14'}
    for exe,h in r['versions'].items():
        data=read(A/(exe+'.json'),h)
        assert data['metrics']==r['metrics'] and data['start']==r['start']
        assert r['invalid'][exe]['tests_per_path']==2 and r['invalid'][exe]['paths']==3
    assert set(r['metrics'])=={'raw','rule53','core','integrated'}
    q=quality.Evidence('authored')
    extras=[]
    for name,method in (('raw','ref61-raw'),('rule53','rule53'),('core','rule53-vessel-1'),('integrated',quality.METHOD)):
        for key,pairs,unk in [('unit',523,27),('examples',84,15)]:
            v=r['metrics'][name][key];c=v['counts']
            assert c['pairs']==pairs and v['ambiguous']==unk and v['clean']+v['errors']==pairs
            assert v['clean_exact']+v['positive_exact']==v['exact']
            assert c['total'][19]==v['clean_exact'] and c['total'][18]+c['total'][16]==v['errors']
            assert 0<=v['positive_exact']<=c['total'][16] and 0<=v['flagged_ambiguous']<=unk
            q.add(method,key,'micro',SOURCE,c)
            extras.append(dict(method=method,scope=key,usable=pairs,clean=v['clean'],clean_exact=v['clean_exact'],
                    errors=v['errors'],positive_exact=v['positive_exact'],both_exact=v['exact'],ratio=str(Q(v['exact'],pairs)),
                    unlabelled=unk,flagged_unlabelled=v['flagged_ambiguous'],source_sha256=SOURCE))
    assert 523+27+84+15+108+6==r['count']
    q.finish(dict(checker=sha(Path(__file__)),full=SOURCE,config=ENTRY,authored_only=True,previously_seen=True,
        exact=save(OUT/'exact.csv',table(extras)),ablations=4,fictitious_without_labels=114,
        input_rejections=sum(v['tests_per_path']*v['paths']for v in r['invalid'].values())))
if __name__=='__main__':main()
