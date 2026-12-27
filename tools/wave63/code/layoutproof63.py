"""Verify the layout diagnosis against the complete 390-pixel browser observations."""
from pathlib import Path
import sys,json,zlib,struct,datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import digest,read,csvbytes,filehash
T=datetime.datetime.fromisoformat
REG='66cb2e2941b54b9d860d6e80ad99b3c0db6e98748f90f7be14ff52806c7af852'
DONE='305b54135bfdc7fe2b6e98a02e96b0364369dc3c817dc356f890ccf054816bfc'
def audit(base,src,site,root,formats,photos,local=False):
    assert filehash(site/'registration.json')==REG and filehash(root/'complete.json')==DONE
    m=read(site/'registration.json')
    assert m['plan']==filehash(site/'plan.md')
    assert m['code']==filehash(src/'code'/m['script']) and m['js']==filehash(src/'code/layoutprobe63.cjs')
    original=formats/'browser'
    assert m['previous']==filehash(original/'complete.json')
    assert m['registration']==filehash((src/'publication/interfaces' if local else formats)/'browser.json')
    assert T(read(original/'complete.json')['utc'])<T(m['utc'])
    start=read(root/'start.json');end=read(root/'complete.json')
    assert T(m['utc'])<T(start['utc'])<T(end['utc'])
    assert start['registration']==end['registration']==REG and end['start']==filehash(root/'start.json')
    assert end['sha256']==filehash(base/'runtime/spanver-0.4.0.exe') and end['synth_only'] is True
    assert end['geometry']==filehash(root/'geometry.z')
    data=json.loads(zlib.decompress((root/'geometry.z').read_bytes()))
    assert data['posts']==len(data['output'])==end['inputs']==222
    assert data['crashes']==data['external']==0
    assert m['widths']==[320,390,600,760,761,768,1440]
    summary=original/'390/complete.json'
    assert filehash(summary)==read(original/'complete.json')['reports']['390']
    info={};topics={}
    for topic,h in read(summary)['groups'].items():
        f=summary.parent/'responses'/(topic+'.z')
        assert filehash(f)==h
        block=json.loads(zlib.decompress(f.read_bytes()))
        assert data['browser']==block['browser'] and data['playwright']==block['pw']
        for item in block['feedback']:
            i=item['i']
            assert i not in info
            info[i]=item
            topics[i]=topic
    assert set(info)==set(range(1536))
    fail=[i for i in range(1536) if info[i]['overflow']>0]
    controls=sorted(min(i for i in range(1536) if topics[i]==topic and i not in fail) for topic in set(topics.values()))
    assert len(fail)==214 and len(controls)==8 and sorted(m['reference'])==controls
    assert max(fail,key=lambda i:info[i]['overflow'])==m['illustration']==484
    assert sorted(fail+controls)==m['chosen']==[o['i'] for o in data['output']]
    assert [img['width'] for img in data['screens']]==[390,600,1440]
    for shot in data['screens']:
        d=shot['width']
        assert shot['i']==484 and shot['file']==f'page-{d}.png'
        img=photos/(shot['file'] if local else f'overflow-{d}.png')
        assert filehash(img)==shot['sha']
        header=img.read_bytes()[:24]
        assert header[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',header[16:24])==(d,900 if d==1440 else 844)
    groups={'all':m['chosen'],'prior_overflow':fail,'controls':controls}
    for t in sorted(set(topics.values())):
        groups['topic_'+t]=[i for i in m['chosen'] if topics[i]==t]
    report=[]
    for pos,v in enumerate(m['widths']):
        obs={}
        for o in data['output']:
            i=o['i']
            assert o['same'] and o['fields']==info[i]['fields']
            assert len(o['values'])==len(m['widths'])
            q=o['values'][pos]
            assert q['view']==v and q['page']>=v
            assert q['grid']=='grid' and q['count'] in (0,1)
            p,marked,facts,detail,row,quote,editor=q['boxes']
            assert all(0<=x['left']<=x['right']<=v for x in [p,marked,facts,detail,editor])
            if q['count']:
                assert row and quote and q['rowMin']=='auto' and q['white']=='nowrap'
                assert row['right']==q['rowRight'] and quote['right']==q['quoteRight']
                assert q['track'].endswith('px') and abs(float(q['track'][:-2])-row['width'])<0.01
            else:
                assert row is quote is None and q['rowRight']==q['quoteRight']==0
            gap=q['page']-v
            obs[i]=dict(gap=gap,end=q['rowRight'],quote=q['quoteRight'],rows=q['count'],
                track=max(0,q['rowRight']-detail['right']),panel=max(0,q['rowRight']-p['right']),
                expected=max(0,round(q['rowRight'])-v),grid_width=detail['width'])
            if v==390:assert gap==info[i]['overflow']
        for group,ii in groups.items():
            a=[obs[i] for i in ii]
            outside=[s['gap'] for s in a if s['gap']>0]
            report.append(dict(width=v,selection=group,n=len(a),with_row=sum(s['rows'] for s in a),
               page_overflow=len(outside),min_positive_px=min(outside,default=0),max_px=max(outside,default=0),
               row_past_view=sum(s['end']>v for s in a),quote_past_view=sum(s['quote']>v for s in a),
               row_past_details=sum(s['track']>0 for s in a),row_past_report=sum(s['panel']>0 for s in a),
               max_past_report_px=max(s['panel'] for s in a),overflow_unexplained=sum(s['gap']!=s['expected'] for s in a),
               case484_width_details=obs[484]['grid_width'] if 484 in ii else '',
               case484_right_row=obs[484]['end'] if 484 in ii else '',case484_page=obs[484]['gap']+v if 484 in ii else ''))
    return {'layout.csv':report}
def prove(base,ev,src):
    return audit(base,src,ev/'layout',ev/'layout',ev/'formats',base/'illustrations')
def publish(cmd):
    from collect63 import k,ev,w,copy,put
    site=w/'publication/layout';root=w.parent/'width63-01'
    data=audit(k,w,site,root,w.parent/'formats63-01',root/'window',True)
    for t in data['layout.csv']:
        if t['selection']=='all':print(t['width'],t['n'],t['page_overflow'],t['row_past_report'],t['overflow_unexplained'])
    if cmd=='install':
        for s,files in [(site,['plan.md','registration.json']),(root,['start.json','complete.json','geometry.z'])]:
            for n in files:copy(s/n,ev/'layout'/n)
        for v in [390,600,1440]:copy(root/f'window/page-{v}.png',k/f'illustrations/overflow-{v}.png')
        assert data==prove(k,ev,w)
        for name,rows in data.items():put(k/'tables'/name,csvbytes(rows))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
        print('Installed',[(n,len(rows)) for n,rows in data.items()])
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['audit'],['install'])
    publish(sys.argv[1])
