"""Engineering only. Report every first attempt and every repeat for each layout."""
from pathlib import Path
import os,sys,time,statistics,subprocess,json,datetime
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import task_limits,CPYTHONS,local_env,write,receipt,sha,shafile
import decimals64 as fmt
import assets4a as approved
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

def main():
    cap=task_limits()
    approved.require()
    area=HOME/'technical-05-codecs'
    assert not area.exists()
    assert shafile(HOME/'plan-size.md')==fmt.SIZE_PLAN
    self_test=fmt.check_codec()
    data=approved.codecs()
    xc=approved.xc()
    data['XC']=approved.wrapper.configuration64(xc,xc['theta'],'TECH-XC')
    record={'time':now(),'plan':fmt.SIZE_PLAN,'xc_plan':approved.XC_PLAN,
        'python':sys.version.split()[0],'programs':{n:shafile(HOME/n) for n in (
             'assets4a.py','decimals64.py','decimalprobe64.py','decimalchecks64.py')},
        'sample_count':len(data),'cpu':cap(),'self_test':self_test}
    write(area/'registration.json',receipt(record))
    forms={}
    files={}
    for label,cfg in data.items():
        forms[label]={}
        for mode in ['J','C']:
            exact,raw,payload=fmt.encode(cfg,mode)
            item={'bytes':len(payload),'raw_bytes':len(raw),'compressed_sha':sha(payload),
                  'raw_sha':sha(raw),'exact_sha':sha(exact),'measurements':{}}
            path=area/'numeric'/(label+'-'+mode+'.z')
            write(path,payload)
            files[label,mode]=path
            forms[label][mode]=item
        assert forms[label]['C']['exact_sha']==forms[label]['J']['exact_sha']
    for v,(version,py) in enumerate(CPYTHONS.items()):
        for n,(label,forms0) in enumerate(forms.items()):
            for mode in ('JC' if (v+n)%2==0 else 'CJ'):
                rec=forms0[mode]
                args=[str(py),'-B','-I','-S','-X','utf8',str(HOME/'decimalprobe64.py'),
                    str(files[label,mode]),rec['compressed_sha'],rec['raw_sha'],rec['exact_sha']]
                t=time.perf_counter_ns()
                result=subprocess.run(args,env=local_env(),capture_output=True,cwd=area,timeout=90)
                wall=time.perf_counter_ns()-t
                sample={'return':result.returncode,'wall_ns':wall,'utc':now()}
                if result.stderr:sample['stderr']=result.stderr.decode('utf8','replace')[-1600:]
                if not result.returncode:sample.update(json.loads(result.stdout))
                write(area/(label+'-'+mode+'-'+version+'.json'),receipt(sample))
                assert not result.returncode and sample['python']==version and sample['exact']
                median=[statistics.median(column) for column in zip(*sample['repeat'])]
                rec['measurements'][version]={'first':sample['first'],'median':median,'import_ns':sample['import_ns']}
            print(version,label,*(f"{m} {q['bytes']}B {q['measurements'][version]['median'][-1]/1e6:.4f}ms" for m,q in forms0.items()),flush=True)
    choices={}
    for label,forms0 in forms.items():
        b,j=forms0['C'],forms0['J']
        choices[label]='C' if b['bytes']<j['bytes'] and all(
            b['measurements'][v]['median'][-1]<j['measurements'][v]['median'][-1] for v in CPYTHONS) else 'J'
    write(area/'complete.json',receipt({'utc':now(),'forms':forms,'formats':choices,'memory':cap(),
        'ns_columns':sample['ns_columns'],'first_not_in_median':True,'plan':fmt.SIZE_PLAN}))
    print('Format only',choices,cap())
if __name__=='__main__':main()
