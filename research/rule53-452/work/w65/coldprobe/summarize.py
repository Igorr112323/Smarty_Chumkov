"""Offline CP65.1 aggregation of the synthetic diagnostic receipts. No package reads or imports."""
import sys,hashlib,re,json,statistics
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(p,expected):
    need(p.parent.parent==HERE and p.resolve()==p and p.stat().st_nlink==1,'source location')
    data=p.read_bytes()
    need(hashlib.sha256(data).hexdigest()==expected,'changed evidence')
    return data
def load(p,h):return json.loads(read(p,h))
def summary(items):
    xs=list(items)
    need(bool(xs),'empty group')
    return dict(n=len(xs),low=min(xs),median=statistics.median(xs),high=max(xs),raw=xs)
def import_log(err,expected):
    rows=err.decode('utf8').splitlines()
    need(rows.count('@@CP65_START@@')==rows.count('@@CP65_STOP@@')==1,'markers')
    start=rows.index('@@CP65_START@@')
    end=rows.index('@@CP65_STOP@@')
    need(end>start,'order')
    out=[]
    for row in rows[start+1:end]:
        m=re.fullmatch(r'import time:\s+(\d+) \|\s+(\d+) \| ( *)(\S+)\s*',row)
        need(m is not None and len(m[3])%2==0,'import log format '+row[:60])
        out.append((m[4],int(m[1]),int(m[2]),len(m[3])//2))
    need(bool(out)==expected,'import logs vs mode')
    return out
def process(records):
    plain=[q for q in records if q['mode']=='plain']
    series=[q for q in records if q['mode']=='importtime']
    trace,=[q for q in records if q['mode']=='trace']
    need(len(plain)==len(series)==3 and len(records)==7,'group size')
    for key in ('lengths','preloaded','case','python','method','name','tokens','spans'):
        need(all(row[key]==trace[key] for row in records),'inconsistent '+key)
    plain_summary=dict(cold_ms=summary(q['seconds']*1000 for q in plain),
         internal_ms=summary(q['elapsed_ms'] for q in plain),
         before_and_return_ms=summary(q['seconds']*1000-q['elapsed_ms'] for q in plain))
    modules=defaultdict(list)
    sum_times=[]
    covered=[]
    groups=defaultdict(list)
    for row in series:
        tuples=row['imports']
        unique={name for name,_,_,_ in tuples}
        covered.append(sorted(set(row['loaded'])-unique))
        root_total=sum(inc for _,_,inc,depth in tuples if depth==0)
        parts=defaultdict(int)
        own=defaultdict(int)
        tree=defaultdict(int)
        depthmap={}
        for name,self_us,inc_us,depth in tuples:
            own[name]+=self_us
            tree[name]+=inc_us
            depthmap[name]=min(depth,depthmap.get(name,depth))
            if depth==0:
                if name=='spanver.product':part='product'
                elif name in ('spanver.rule53','spanver.widen65'):part='transform'
                elif name=='spanver.feat65':part='feat65'
                else:part='other'
                parts[part]+=inc_us
        need(sum(parts.values())==root_total,'import grouping')
        for part in ('product','transform','feat65','other'):
            groups[part].append(parts[part]/1000)
        for name in unique:modules[name].append((own[name],tree[name],depthmap[name]))
        sum_times.append((sum(own.values()),root_total,100*root_total/(row['seconds']*1e6),row['seconds']*1000-root_total/1000))
    catalog={k:dict(self_us=summary(x[0] for x in vs),inclusive_us=summary(x[1] for x in vs),depths=sorted({x[2] for x in vs}))
                     for k,vs in sorted(modules.items())}
    all_groups={k:summary(v) for k,v in groups.items()}
    calls=Counter(entry[0][3:] for entry in trace['trace'] if entry[0].startswith('fn:'))
    path='ranker_D1' if calls['spanver.ranker.select_spans'] else 'fast_scores' if calls['spanver.evidence34.fast_features'] else 'direct'
    traced=defaultdict(list)
    for label,parent,elapsed,own in trace['trace']:
        if label.startswith('load:'):traced[label[5:]].append(elapsed)
    return dict(case=trace['case'],python=trace['python'],lengths=trace['lengths'],tokens=trace['tokens'],spans=trace['spans'],
       name=trace['name'],method=trace['method'],path_observed=path,preloaded=trace['preloaded'],modules_after=trace['loaded'],
       stable_sha=sorted(set(v['stable'] for v in records)),nonmeans_sha=sorted(set(v['nonmeans'] for v in records)),
       identical_across_modes=(len({v['stable'] for v in records})==1),means=trace['means'],same_import_set=all(q['loaded']==trace['loaded'] for q in records),
       plain=plain_summary,
       instrumented=dict(cold_ms=summary(q['seconds']*1000 for q in series),unattributed_names=covered,files=catalog,groups_ms=all_groups,
             self_sum_ms=summary(x[0]/1000 for x in sum_times),roots_ms=summary(x[1]/1000 for x in sum_times),
             share_percent=summary(x[2] for x in sum_times),other_processing_ms=summary(x[3] for x in sum_times)),
       separate_trace=dict(calls=dict(calls),loads=sorted(traced),source=trace['identifier']))
def main():
    need(HERE==Path('F:/Smarty_Chumkov_work/work/w65/coldprobe') and len(sys.argv)==4,'arguments')
    tag,receipt,out=sys.argv[1:]
    need(re.fullmatch('[a-z0-9-]{2,20}',tag) and re.fullmatch('[a-z0-9-]{2,30}[.]json',out),'file names')
    folder=HERE/('run-'+tag)
    body=load(folder/'receipt.json',receipt)
    start=load(folder/'start.json',body['start'])
    need(start['schema']=='CP65.1' and not start['official'] and len(start['queue'])==len(body['rows'])==56,'scope')
    groups=defaultdict(list)
    for spec,row in zip(start['queue'],body['rows'],strict=True):
        need(all(v==row[k] for k,v in spec.items()) and row['exit']==0,'job metadata')
        ident=spec['identifier']
        need(re.fullmatch(r'\d\d-31[02]-(?:copy|number|near|brief)-(?:trace|importtime|plain)',ident),'job name')
        actual=load(folder/(ident+'.json'),row['stdout'])
        need(all(actual[k]==spec[k] for k in ('case','mode')) and start['versions'][spec['abi']]==actual['python'],'correspondence')
        actual['imports']=import_log(read(folder/(ident+'.log'),row['stderr']),row['mode']=='importtime')
        actual['identifier']=ident
        groups[(spec['case'],spec['abi'])].append(actual)
    grid={case:{abi:process(groups[case,abi]) for abi in ('310','312')} for case in ('copy','number','near','brief')}
    abi={}
    for case,pair in grid.items():
        left,right=pair['310'],pair['312']
        abi[case]=dict(exact=left['stable_sha']==right['stable_sha'],nonmeans=left['nonmeans_sha']==right['nonmeans_sha'],
          max_feature_mean_gap=max(abs(x-y) for x,y in zip(left['means'],right['means'],strict=True)))
    result=dict(schema='CP65.1.profile',protocol=False,synthetic=True,receipt=receipt,start=body['start'],measurements=56,
         programs=start['programs'],analyser=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),grid=grid,abi=abi)
    raw=json.dumps(result,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()+b'\n'
    with (HERE/out).open('xb') as fp:fp.write(raw)
    print(hashlib.sha256(raw).hexdigest(),len(raw))
    for c,v in grid.items():
        for a,t in v.items():
            ins=t['instrumented']
            print(c,a,t['path_observed'],t['identical_across_modes'],t['same_import_set'],ins['unattributed_names'][0],
               [round(t['plain'][k]['median'],3) for k in ('cold_ms','internal_ms','before_and_return_ms')],
               [round(ins[k]['median'],3) for k in ('cold_ms','roots_ms','share_percent','other_processing_ms')],
               {k:round(q['median'],3)for k,q in ins['groups_ms'].items()})
    print(abi)
if __name__=='__main__':main()
