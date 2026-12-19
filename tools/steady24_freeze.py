"""Take the global winner using the published rule. Verify its reconstruction before locking."""
import hashlib,json
from pathlib import Path
from tools.steady24_select import criterion,compare,development,read,OUT,cache,dump
from spanver.steady24_pipeline import decide,sources
LOCK=Path('tools/steady24_lock.json')
STAGES=['vote','blend','patch','residual','stack','endpoints']
def execute(ds,inputs,cfg):
    numerical={n:cache('24-pred-'+n) for n in sources(cfg)}
    offset=cache('24-offsets');coverage=cache('24-coverage')
    result=[]
    for k,i,u,z in inputs:
        key=str((u,i))
        pred={name:[*values[key],offset[i]] for name,values in numerical.items()}
        row=ds[i]
        result.append(decide(row['model_output'],row['document_text'],z,pred,coverage[key],cfg))
    return result
def fingerprint(p):
    return hashlib.sha256(Path(p).read_text('utf8').replace('\r\n','\n').encode()).hexdigest()
def main():
    items=[];summary={};total=0
    for stage in STAGES:
        results=read(OUT/f'24-{stage}.json')
        total+=results['trials']
        for name,plan in results['plans'].items():
            a,b=plan['val'],plan['mirror']
            if a['valid'] and b['valid']:
                items.append((criterion(a,b,plan['cfg']),stage,name,plan))
        summary[stage]=dict(trials=results['trials'],winner=results['plans']['winner'])
    rank,stage,name,obj=min(items,key=lambda z:z[:3])
    m,inputs=development()
    trial=execute(m.rows,inputs,obj['cfg'])
    computed=compare(m,inputs,trial,obj['cfg'])
    for key in ('val','mirror'):
        for field in ('raw','folds'):assert computed[key][field]==obj[key][field]
    files=['out/22-split.json','tools/cross23_consensus_lock.json','tools/cross23_guard_lock.json',
          'tools/cross23_snap_lock.json','tools/cross23_jury_lock.json']
    files+=sorted(str(p).replace('\\','/') for p in Path('spanver').glob('steady24_*.py'))
    lock=dict(version=24,protocol='55ca39b45b935faf4ed5b083bcaba605b489442c',
              selected_stage=stage,selection_label=name,slack=not bool(rank[0]),val_thresholds_examined=total,
              chosen=computed,inputs={f:fingerprint(f) for f in files})
    dump(LOCK,lock)
    dump(OUT/'24-val.json',dict(stages=summary,chosen=computed))
    print(stage,name,total,flush=True)
    for key in ('val','mirror'):print(key,computed[key]['raw'],computed[key]['span'],flush=True)
if __name__=='__main__':main()
