"""C64.3. Source-only gate, no application launch. Reproduction does not write."""
import argparse
import hashlib
import sys
from pathlib import Path
HOME=Path(__file__).resolve().parent
STATIC={
 'basis48.py':'61161ae65d3a846a9dbfbb4b34b0307bcfa076c7461e0b9587c881e916fbb5bf',
 'maps48.py':'05616f3d0fdb9e71bf99a1ac5fa2e6df15e986a4e4d484e21cf9aa175d14a0f7',
 'receipt48.py':'304f5ef860d638edd81358949bfeb18817459a3881498f355ddfdc75652c35ae',
 'lock48.py':'ba60d807306cecb53f182fcfb05b1542390a577130df6deec48dd9c9f036823c',
 'challenge48.py':'de4e4f5b91c204e8811c93e0f0fabfab4a707de0d359fbecb3959f255e1279ae',
 'technical.json':'7a76a3aa12d931744e9d302deb267e2b1d8c966de05ed62918df478d3daadd35'}
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
        and HOME==Path('F:/Smarty_Chumkov_work/work/w64/clients48')):
    raise RuntimeError('Use the isolated interpreter on F')
for key,digest in STATIC.items():
    path=HOME/key
    if path.resolve()!=path or path.stat().st_nlink!=1 or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Registered dependency changed: '+key)
if (HOME/'__pycache__').exists():raise RuntimeError('Unexpected local cache')
sys.path.insert(0,str(HOME))
from challenge48 import *
for module in ('basis48','maps48','receipt48','lock48','challenge48'):
    need(Path(sys.modules[module].__file__)==HERE/(module+'.py'),'controller_path')
def prepare():
    a=inputs()
    e,proposal=maps48.registered()
    tech=strict(read(HERE/'technical.json',STATIC['technical.json']))
    pins=identity(a,e,tech)
    c,page=clients(a)
    scripts={**STATIC,'anchors.json':ANCHOR,'plan.md':PLAN,'registration.json':REG,
             'plan-spaces.md':maps48.ADDITION,'spaces.json':maps48.SPACES,'gate48.py':sha(read(HERE/'gate48.py'))}
    for name,h in scripts.items():read(HERE/name,h)
    fixed=dict(revision='C64.3',parent='C64.2',client=C64,protocol='1.0.0',controls=scripts,
       technical_only=True,references=pins,source_parents=a['parents'],frozen_technical={k:tech[k] for k in ('zip','receipt','bytes','base')},
       members=86,name_digest=a['names'],expected_controls={'L46':18,'L48':33,'binding':9},
       proposed={'primary':PRIMARY,'comparison':SECOND,'primary_input':e['proposal'],
                 'comparison_input':e['parent_comparison']},retained=78,changed=a['changed'],issue_delta=a['issue'],
       previous_scripts=stamp(strict(read(C/'manifest.json',C64))['scripts']),inputs=a['clients']['inputs'])
    return fixed,(a,e,proposal,tech,c,page)
def evaluate(fixed,args):
    a,e,proposal,tech,c,page=args
    products=proofs(*args)
    negative,counts=matrix(a,e,tech,proposal,products,c,page)
    need(counts==fixed['expected_controls'],'wrong_scope')
    report=dict(revision='C64.3',manifest=stamp(fixed),prior_client=C64,
        mode='technical-source-only',technical=[k for k in ('L46','L48')],parent_only=['L47'],
        products={tag:state[-1] for tag,state in products.items()},
        expected=counts,negative=negative,rejected=len(negative),unexpected=0,
        client_runs=0,executable_runs=0,product_runs=0,pytest_runs=0,network=False,
        measurements=False,proves_quality=False,proves_functionality=False,proves_native=False)
    return report,products
def validate(fixed,content):
    need(content['manifest']==stamp(fixed) and content['revision']==fixed['revision'] and content['prior_client']==C64,'manifest')
    need(content['mode']=='technical-source-only' and content['technical']==['L46','L48'] and content['parent_only']==['L47'],'qualifier')
    need(content['expected']==fixed['expected_controls'] and content['rejected']==len(content['negative'])==60 and
         not content['unexpected'] and all(x['rejected'] and x['expected']==x['observed'] for x in content['negative']),'negatives')
    for k,n in content['expected'].items():
        need(n==len({x['case'] for x in content['negative'] if x['subject']==k}),'negative_cases')
    need(not any(content[x] for x in ('product_runs','client_runs','executable_runs','pytest_runs','network','measurements',
                                     'proves_quality','proves_functionality','proves_native')),'execution_scope')
    notes=content['products']
    for k in ('L46','L47','L48'):
        p=notes[k]
        ref=(fixed['frozen_technical'] if k=='L48' else fixed['source_parents'][k])
        need(all(p[q]==ref[q] for q in ('zip','receipt','bytes')) and p['client']['members']==86 and p['client']['page_checks']==10,'technical_form')
    need(notes['L47']['model']==dict(notes['L48']['model'],detector=notes['L47']['model']['detector']),'model_equivalence')
    need(notes['L48']['origin']['sv26']['stream_exact'] and notes['L48']['origin']['sv26']['repacked_exact'],'legacy')
def admission(fixed):
    need(read(HERE/'manifest.json')==js(fixed),'manifest_on_disk')
    evidence=strict(read(HERE/'admissions.json'))
    validate(fixed,evidence)
    need(read(HERE/'admissions.json')==js(evidence),'admission_canonical')
    return evidence
def save(name,obj):
    need(name in ('manifest.json','admissions.json') and clean(HERE)==HERE,'local_output')
    payload=js(obj)
    target=HERE/name
    with target.open('xb') as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    need(read(target)==payload,'written')
    print(name,sha(payload))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=('register','admit','verify','reproduce','preflight'))
    for n in ('zip','exe','lock','lock-sha','xgp-input-sha'):ap.add_argument('--'+n)
    opt=ap.parse_args()
    argv=[opt.lock,opt.lock_sha,opt.xgp_input_sha,opt.zip,opt.exe]
    need(all(argv) if opt.action=='preflight' else not any(argv),'arguments')
    fixed,args=prepare()
    if opt.action=='register':return save('manifest.json',fixed)
    need(read(HERE/'manifest.json')==js(fixed),'policy_changed')
    if opt.action=='admit':
        need(not (HERE/'admissions.json').exists(),'duplicate_admission')
        report,_=evaluate(fixed,args)
        validate(fixed,report)
        return save('admissions.json',report)
    evidence=admission(fixed)
    if opt.action=='reproduce':
        regenerated,_=evaluate(fixed,args)
        need(js(regenerated)==js(evidence),'reproduction')
    if opt.action=='preflight':
        a,e,proposal,tech,c,page=args
        products=proofs(*args)
        need({name:q[-1] for name,q in products.items()}==evidence['products'],'current_evidence')
        report=preflight(a,e,tech,products,(c,page),*argv)
        print('Static owner-release binding',stamp(report),'client execution still required')
        return
    print('C64.3',stamp(fixed),stamp(evidence),'technical only',evidence['rejected'],'rejected. Zero application launches')
if __name__=='__main__':main()
