"""Evidence-only auditor for the original historical full-TRAIN D1 diagnostic. No examples or predictions."""
import sys,re,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import sha,read,filehash,ensure,listed,sat,csvbytes,ORIGIN
from posixproof63 import session,get_record,LAB,INDEX,QEMU,ARGS
from arithmeticproof63 import ARCHIVED,verify_difference,EXPECTED,PINS
REG='809fe1601ccc573ebcb36e0551f3c58075a3e84295b854147f9734d99a21422d'
SPEC='7e92958e98b457ca5a02701d558bfe2d5159fc373ae815c85ae366e0b7e98efa'
ORDER=('ENV','TRAIN','MATRIX','FOREST','RESULT')
def anchors(ev,src,where,prep,job,lines):
    m=ensure(where/'registration.json',REG)
    assert filehash(where/'plan.md')==m['plan'] and m['env']==LAB and m['metadata']==INDEX
    assert m['baseline']==ORIGIN and m['sources']['spanver/ranker_weights.json']==ARCHIVED['assembled']
    for name,value in m['tests'].items():assert filehash(listed(ev/'lab/smoke01',name))==value
    audit=read(ev/'audit/open.json')
    for name,value in m['checks'].items():
        if name=='audit/isolation.json':assert audit['receipt_file']==value
        elif name.startswith('code/'):assert filehash(listed(src,name))==value
        else:assert filehash(listed(ev,name.removeprefix('publication/')))==value
    for name in ('spanver/evaluate.py','spanver/protocol_candidates.py'):
        assert m['sources'][name]==audit['approved'][name]
    assert {**m['arithmetic'],**m['comparison']}==EXPECTED
    old=read(ev/'parity/pinned_archive.json')
    spec=ensure(job/'spec.json',SPEC)
    begin=read(job/'begin.json')
    a=read(prep/'start.json')
    assert a['reg']==spec['registration']==REG and not a['guessed_parameters']
    assert not a['held_access'] and a['val_in_guest']==a['val_train_ancestor_overlap']==0
    assert a['train']==old['receipt']['training_data_sha256'] and a['synth']==old['augmented']['sha256']
    assert a['added_fields']==m['fields'] and a['rows']==2584 and a['count']==6973
    assert a['script']==filehash(src/'code/jaminput63.py')
    assert spec['driver']==filehash(src/'code/jamrun63.py')
    fixed={n:h for n,h in m['sources'].items() if not n.endswith('.txt')}
    fixed.update({'start.json':filehash(prep/'start.json'),'train.json':a['sha256'],
        'arithmetic63.py':m['checks']['code/arithmetic63.py'],'parity63.py':m['checks']['code/parity63.py'],
        'tools/detector_augmentation.py':m['aug'],'entry.py':filehash(src/'code/jamguest63.py'),
        'fixed.json':spec['files']['fixed.json']})
    assert fixed==spec['files'] and len(fixed)==24
    assert begin['args']==ARGS and begin['system']==LAB and begin['qemu']==QEMU and begin['timeout']==46400
    assert begin['program']==m['checks']['code/jammy63.py']
    sat([m['utc'],a['utc'],begin['utc']])
    env=get_record(lines,b'RECORD_ENV')
    train=get_record(lines,b'RECORD_TRAIN')
    assert env['registration']==REG and env['source']==SPEC and env['packages']==PINS and env['python']=='3.11.18'
    assert env['seed']==env['hash_seed']==env['network_devices']==0
    assert env['libc']==['glibc','2.35'] and env['kernel']=='5.15.0-217-generic' and env['host']=='x86_64'
    assert [t['architecture'] for t in env['libraries'] if t['internal_api']=='openblas']==['Haswell','Haswell']
    assert all(t['num_threads']==1 for t in env['libraries'])
    assert train['generation']==a['synth'] and train['training']==a['train'] and train['counts']==[2584,6973]
    assert train['val']==train['acceptance']==0
    assert train['parameters']==dict(max_iter=140,max_leaf_nodes=31,learning_rate=.08,l2_regularization=5.0,min_samples_leaf=25)
    return old
def transcript(lines):
    assert lines[0]==b'LAB_LAUNCH' and len(lines) in (8,9)
    assert lines[6:8]==[b'LAB_OK',b'LAB_DONE 0']
    if len(lines)==9:assert re.fullmatch(rb'\[ *[0-9.]+\] reboot: Power down',lines[-1])
    assert [line.split(b' ',1)[0] for line in lines[1:6]]==[b'RECORD_'+key.encode() for key in ORDER]
    fields={key:get_record(lines,b'RECORD_'+key.encode()) for key in ORDER}
    def safe(z):
        if type(z) is dict:
            for k,v in z.items():
                assert k not in ('document_text','model_output','pair_id','spans','source_dataset')
                safe(v)
        elif type(z) is list:
            for v in z:safe(v)
        elif type(z) is str:
            assert len(z)<128 and z.isascii()
        else:assert z is None or type(z) in (int,float,bool) and math.isfinite(z)
    safe(fields)
    return fields
def linux(ev,src):
    root=ev/'jammy'
    job=root/'fit01'
    lines=session(job,src)
    record=transcript(lines)
    old=anchors(ev,src,root,root,job,lines)
    complete=read(job/'complete.json')
    assert complete['reg']==REG and complete['spec']==SPEC and complete['program']==filehash(src/'code/jamrun63.py')
    assert complete['begin']==filehash(job/'begin.json') and complete['end']==filehash(job/'exit.json')
    sat([read(job/'exit.json')['utc'],complete['utc']])
    assert set(complete['summary'])==set(ORDER)
    for key,value in record.items():assert ensure(job/(key+'.json'),complete['summary'][key])==value
    matrix=record['MATRIX']
    assert matrix['shape']==[130587,57] and matrix['positives']==18527
    assert matrix['dtypes']==['float64','int64','float64'] and len(matrix['columns'])==57
    # train_rows reports counts by origin and by class. The archive instead summarizes weight by class.
    for k in ('negative','positive'):assert matrix['counts'][k+'_rows']==old['counts'][k]
    assert matrix['counts']['frozen_rows']+matrix['counts']['synthetic_rows']==matrix['shape'][0]
    assert matrix['counts']['negative_rows']+matrix['counts']['positive_rows']==matrix['shape'][0]
    assert matrix['counts']['positive_rows']==matrix['positives']
    # Full row weights are compared bitwise to all Windows matches below.
    out=record['RESULT']
    rec=out['receipt']
    assert record['FOREST']==dict(hash=rec['forest'],trees=140)
    assert len(rec['pair_columns'])==70
    verify_difference(out)
    assert out['goal']==ARCHIVED
    assert not out['exact_bytes'] or (out['exact_parameters'] and out['exact_gate'] and out['exact_forest'])
    for v in [*rec['pair_columns'],*matrix['columns'],matrix['full'],matrix['standard'],rec['pair_design'],rec['pair_design_int32']]:
        assert re.fullmatch('[0-9a-f]{64}',v)
    peers=[]
    for name in ['W','V','N','D','W311','V311']:
        target=('python311' if name.endswith('311') else 'arithmetic')+'/'+name+'.json'
        win=ensure(ev/target,EXPECTED[name])
        m=win['matrix']
        assert m['size']==matrix['shape'] and m['positives']==matrix['positives']
        assert all(m[k]==matrix[k] for k in ['row_weight','target_hash'])
        different=[str(i) for i,(a,b) in enumerate(zip(m['columns'],matrix['columns'],strict=True)) if a!=b]
        assert (m['input_hash']==matrix['standard'])==(not different)
        peers.append(dict(platform='Ubuntu 22.04 amd64',python='3.11.18',peer=name,
            changed_columns=len(different),column_ids=' '.join(different),raw_matrix_equal=m['input_hash']==matrix['standard'],
            pair_matrix_equal=win['receipt']['pair_design']==rec['pair_design_int32'],
            forest_equal=win['receipt']['forest']==rec['forest'],gate_equal=win['receipt']['gate']==rec['gate'],
            serialized_equal=win['receipt']['assembled']==rec['assembled'],linux_candidates=matrix['standard'],
            windows_candidates=m['input_hash'],linux_pairs=rec['pair_design_int32'],windows_pairs=win['receipt']['pair_design'],
            source='jammy/fit01/complete.json',windows_source=target))
    data=out['comparison']
    det=out['details']
    overview=dict(platform='Ubuntu 22.04 amd64',python='3.11.18',TRAIN=2584,derived=6973,val=0,protected=0,
        matrix_n=130587,matrix_k=57,pair_n=9557,pair_k=70,trees=140,base=data['base_equal'],
        structure=data['structure'],identical_trees=data['exact_trees'],leaf_or_cut=data['split_leaf_max'],
        cut_diffs=det['changed_thresholds'] if det else None,leaf_diffs=det['changed_leaves'] if det else None)
    for key in ['mu','sd','w','b']:
        overview[key+'_changes']=det['gate'][key]['changed'] if det else None
        overview[key+'_maximum']=data['intercept'] if key=='b' else data['gate_max'][key]
    for k in ['forest','gate','parameters','bytes']:overview[k+'_equal']=out['exact_'+k]
    for k in ['forest','gate','assembled']:overview[k+'_sha256']=rec[k]
    overview.update(parity=out['exact_parameters'] and out['exact_bytes'],evidence='jammy/fit01/RESULT.json')
    return {'archive-linux.csv':[overview],'archive-linux-relations.csv':peers}
def issue(check=False):
    from collect63 import w,k,ev,copy,put,forbidden
    root=w.parents[1]/'resources/linux-matrix'
    src=w/'publication/jammy'
    prep=root/'audit01'
    job=root/'lab01/fit01'
    lines=(job/'console.txt').read_bytes().splitlines()
    anchors(ev,w,src,prep,job,lines)
    if check:
        print('Environment and train receipts authenticated')
        return
    transcript(lines)
    assert (job/'complete.json').is_file()
    target=ev/'jammy'
    for n in ('registration.json','plan.md'):copy(src/n,target/n)
    copy(prep/'start.json',target/'start.json')
    for name in ('spec.json','begin.json','exit.json','console.txt','complete.json',*[key+'.json' for key in ORDER]):
        data=(job/name).read_bytes()
        assert not any(t in data for t in forbidden) and b'Users' not in data
        copy(job/name,target/job.name/name)
    for name,table in linux(ev,w).items():
        put(k/'tables'/name,csvbytes(table))
        print(name,len(table),table[0].get('parity'))
    copy(w/'code/linuxproof63.py',k/'tools/linuxproof63.py')
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['anchors'],['install'])
    issue(sys.argv[1:] == ['anchors'])
