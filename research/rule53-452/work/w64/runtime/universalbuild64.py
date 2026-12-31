"""Write paired deterministic portable assemblies for the explicit synthetic engineering matrix."""
from pathlib import Path
import sys,json,datetime
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import universal64 as u
import assets4a as a
from bundle64 import write,read,shafile,sha,receipt,task_limits
AREA=HOME/'universal-artifacts'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    cap=task_limits()
    a.require()
    u.check_plan()
    assert not AREA.exists()
    cases=a.inputs()
    metadata={'time':now(),'plan':a.PLAN,'xc_plan':a.XC_PLAN,'programs':{
         p:shafile(HOME/p) for p in ['assets4a.py','universal64.py','portlink64.py','universalbuild64.py','codec64.py']},
         'hashes':a.PINS,'modes':u.MODES,'cases':list(cases),'job':cap()}
    write(AREA/'registration.json',receipt(metadata))
    report={}
    for label,cfg in cases.items():
        report[label]={}
        inputs=a.plugin(label)
        for mode in u.MODES:
            destination=AREA/label/mode
            raw,meta=u.make_zip(inputs,cfg,cfg['theta'],'TECH-'+label,demo=True,mode=mode)
            assert meta['link']['short_entry63_import']==(label=='XS')
            assert meta['model_json']==sha(u.codec64.exact_json(u.wrapper.configuration64(cfg,cfg['theta'],'TECH-'+label)))
            app=u.emit(destination/'standard',raw,meta)
            if mode=='U2':
                target=destination/'portable/app'
                for file in app.rglob('*'):
                    if file.is_file() and file.suffix!='.pyc':
                        output=target/file.relative_to(app)
                        write(output,read(file))
            report[label][mode]={k:meta[k] for k in ['zip','zip_pass','zip_bytes','product','model_json','model_packed',
                 'theta','model_bytes','container','bytecode','attempts','identical_rebuild','manifest']}
            print(label,mode,meta['zip_bytes'],meta['zip_pass'],meta['bytecode'],
                 meta['attempts'][-1]['omitted'],meta['link']['regex']['static_expressions'],flush=True)
    write(AREA/'report.json',receipt(dict(plan=a.PLAN,cases=report,job=cap(),utc=now())))
    print('Finished',cap(),flush=True)
if __name__=='__main__':main()
