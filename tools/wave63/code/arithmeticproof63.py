"""Evidence for the historical full TRAIN export and Windows diagnostics, using only recorded aggregates."""
from pathlib import Path
import sys,os,struct,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import filehash,read,csvbytes,listed,ensure,sat,ORIGIN
from exact63 import fractions,check_totals
from tables63 import add_labels
REG='44a3f7408db8193511ea18a7e40c8fdb0f9f10e4b7329fae338635091ec946e0'
PY311='e233afccab92b38a7afef136542a5a87f73aed224831b099173ab3b369fc2735'
EXPECTED={'W':'8e38af4cbc9d5a30eb6a9cc66089f4da118a44ffe4564a0cebdb7dc8102432be',
          'V':'38e4f0ebda635b325737de970274da0257db0a2fb1784a48ce057408227299ff',
          'N':'aa9c2ce845b3012f1299fd051a3364689a58a8f10a4108432d8adfd63d3a2474',
          'D':'6d91ce1012e6d954bb432418272b91024e95947e5bbf4484e184d4d811d55fb8',
          'W311':'f20ab600b967f3a1df8643731a7f05d6ed6d9f6bb86a71addf813fc6e2aaaeb9',
          'V311':'582bd9c49fa69fed9f04ec6b6f2feaf5a8ace272f452fc5364dbcce990c8e816'}
ARCHIVED={'forest':'ff6abe1a8b23d808461ba7453464d6ee98771260f6295ae6bbd1c94e2b5c979e',
   'assembled':'372691ae7d7a32cb4dd977f67388621450d71bd81b8757397034a44e80dd474d',
   'gate':'2ad43c11c77a74248e283ccbb12dfdb2e7ab7acce812f0d074ab69beefbeabb9'}
PINS=['1.26.4','1.14.1','1.5.2','1.4.2','3.5.0']
def as_vector(record):
    assert record['n_pairs']==record['predictor_calls']==150 and record['protocol_version']=='1.0.0'
    fields=('span_coverage','span_coverage_1to1','span_strict','token_level','pair_existence','fragment_candidate_level')
    values=[]
    for k,field in enumerate(fields):
        ref=record[field]
        t,p,n=[ref[z] for z in ('tp','fp','fn')]
        z=ref.get('tn')
        assert (z is None)==(k<3)
        values.extend((t,p,n,z or 0))
    values.append(record[fields[-1]]['out_of_universe_predictions'])
    check_totals(values,150)
    computed=fractions(values)
    for key,field in zip(('coverage','one','iou','tokens','answers','audit'),fields):
        for fn in ('precision','recall','f1','fpr'):
            f=computed[key+'.'+fn]
            v=record[field].get(fn)
            if f is None:assert v is None
            else:assert abs(v-float(f))<=1e-15
    assert abs(record['type_correct']/values[8]-record['type_accuracy'])<=1e-15
    return values
def numeric(ev,src):
    ref=read(ev/'certificates/open150_previous.json')['metrics']
    z=ev/'numeric'
    test=ensure(z/'comparison.json','391865294570d0a32929dda47bf44a4ecb0b523e06b383a75539b457571d6e75')
    assert test['package']==ORIGIN and test['source']==filehash(src/'code/numcompare63.py')
    plan=filehash(src/'plans/numeric/plan.md')
    assert test['plan']==plan
    cases=test['variants']
    rows=[]
    for mode in ('original','pinned','current','control61'):
        entry=cases[mode]
        if mode=='original':assert not entry['edits']
        else:
            training=read(z/(mode+'.json'))
            assert training['plan']==plan and training['source']==filehash(src/'code/numfit63.py')
            assert entry['edits']['spanver/ranker_weights.json']==[ARCHIVED['assembled'],training['weights']]
            assert len(entry['edits'])==6
            if mode in ('pinned','current'):
                origin=ensure(ev/f'parity/{mode}_archive.json',training['receipt'])
                assert training['weights']==origin['repeat'][0]['assembled'] and training['input_equivalent']
            sat([training['utc'],test['utc']])
        for app in ('compact','rule53'):
            record=entry[app]
            nums=as_vector(record['metrics'])
            if mode in ('original','pinned'):
                assert nums==ref[app]['total'] and record['coord_hash']==ref[app]['coords']
                assert record['metrics']['type_correct']==ref[app]['type_correct']
                assert record['coords_changed']==record['all_changed']==record['with_types']==entry['risk_changes']==0
                assert entry['outputs']==cases['original']['outputs']
            assert entry['mixtures_changed']==0
            add_labels(rows,'earlier open val 150',mode+' '+app,nums,'numeric/comparison.json',
                 dict(coordinates_changed=record['coords_changed'],changed_with_types=record['with_types'],
                      all_changed=record['all_changed'],risk_changes=entry['risk_changes'],
                      mixtures_changed=entry['mixtures_changed'],type_correct=record['metrics']['type_correct'],
                      coord_sha=record['coord_hash'],outputs_sha=entry['outputs']))
    assert len(rows)==48
    return rows
def archive(ev,src):
    prior=read(ev/'audit/open.json')
    raw=read(ev/'parity/matrix_standardized.json')
    result=[]
    for mode in ('pinned_archive','current_archive','pinned_control'):
        env=mode.split('_')[0]
        label=mode.endswith('control')
        rec=read(ev/f'parity/{mode}.json')
        assert rec['opaque']==prior['isolation'] and rec['receipt']==prior['receipt'] and rec['validation_crossings']==0
        assert rec['config_fixed'] and not rec['augmented']['val_or_semantic_or_held_used']
        assert rec['n_train']==(1366 if label else 2584)
        assert rec['augmented']['pairs']==(6834 if label else 6973)
        assert rec['matrix']==([86947,57] if label else [130587,57])
        assert rec['registration']==read(ev/f'parity/{env}_start.json')
        start=rec['registration']
        assert start['python']=='3.12.14' and start['source']==filehash(src/'code/parity63.py')
        assert start['plan']==filehash(src/'plans/parity/plan.md')
        if env=='pinned':assert start['versions']==PINS
        else:assert start['versions']==['2.5.5','1.18.1','1.10.0','1.6.0','3.8.0']
        if not label:assert rec['matrix_sha']==raw['y_int32' if env=='pinned' else 'y_int64']
        assert len(rec['repeat'])==2 and rec['repeat'][0]==rec['repeat'][1]
        assert all(x['num_threads']==1 for x in rec['threads'])
        assert rec['exact_bytes']==(rec['repeat'][0]['assembled']==ARCHIVED['assembled'])
        sat([start['utc'],rec['utc']])
        result.append(dict(mode=mode,versions=' '.join(start['versions']),training=rec['n_train'],augmentation=rec['augmented']['pairs'],
            rows=rec['matrix'][0],features=rec['matrix'][1],positive=rec['counts']['positive'],matrix=rec['matrix_sha'],
            identical_repeated_fits=True,trees_equal=rec['comparison']['exact_trees'],gate_equal=rec['comparison']['exact_gate'],
            all_bytes=rec['exact_bytes'],training_max=rec['historical_max_gap'],training_mean=rec['historical_mean_gap'],
            export_max=rec['export_error'],**rec['repeat'][0]))
    return result
def spacing(x):
    h=lambda v:struct.unpack('>Q',struct.pack('>d',v))[0]
    a,b=map(float.fromhex,(x['archive'],x['replay']))
    assert x['spacing']==abs(h(a)-h(b))>0
    return abs(a-b)
def verify_difference(entry):
    a,b=entry['goal'],entry['receipt']
    assert a==ARCHIVED
    assert (a['gate']==b['gate'])==entry['exact_gate']
    assert (a['forest']==b['forest'])==entry['exact_forest']
    assert (a['assembled']==b['assembled'])==entry['exact_bytes']
    cmp,details=entry['comparison'],entry['details']
    assert cmp['exact_gate']==entry['exact_gate'] and cmp['identical']==entry['exact_bytes']
    if not cmp['structure']:
        assert not entry['exact_forest'] and details is None
        return
    assert cmp['base_equal'] and cmp['exact_trees']<=140
    assert details['nodes']==4200 and details['leaves']==4340
    for part in ('mu','sd','w','b'):
        d=details['gate'][part]
        assert d['items']==(1 if part=='b' else 70) and 0<=d['changed']<=d['items']
        assert (d['maximum']==0)==(d['changed']==0)
        assert d['maximum']==(cmp['intercept'] if part=='b' else cmp['gate_max'][part])
    assert entry['exact_gate']==all(c['changed']==0 for c in details['gate'].values())
    assert entry['exact_forest']==(cmp['exact_trees']==140)==(not (details['changed_leaves'] or details['changed_thresholds']))
    changes=details['feature_diff']
    assert sum(f['count'] for f in changes)==details['changed_thresholds']
    assert max((f['spacing'] for f in changes),default=0)==details['largest_step']
    threshold_step=max((spacing(f) for f in changes),default=0)
    if not details['changed_leaves']:assert threshold_step==details['maximum']==cmp['split_leaf_max']
def verify_d1(ev,src):
    folder=ev/'arithmetic'
    sub=ev/'python311'
    reg=ensure(folder/'registration.json',REG)
    second=ensure(sub/'registration.json',PY311)
    assert reg['plan']==filehash(folder/'plan.md') and second['plan']==filehash(sub/'plan.md')
    assert second['reference']==REG
    assert reg['archive']==ORIGIN and reg['pins']['spanver/ranker_weights.json']==ARCHIVED['assembled']
    for name,h in reg['inputs'].items():
        if name=='audit/isolation.json':assert read(ev/'audit/open.json')['receipt_file']==h
        else:assert filehash(listed(src if name.split('/')[0] in ('code','plans') else ev,name))==h
    for name,h in second['scripts'].items():assert filehash(listed(src/'code',name))==h
    setup=read(folder/'setup.json')
    assert setup['registration']==REG and setup['driver']==filehash(src/'code/arithmetic63.py')
    assert setup['backend']==filehash(src/'code/integers63.cjs') and setup['node']==reg['node']
    assert setup['versions']==[reg['shell'],reg['v8']] and setup['points']==2000001
    assert setup['modes']==reg['expected']==['W','V','N','D']
    assert second['comparisons']['lengths.bin']==setup['table']
    assert second['comparisons']['setup.json']==filehash(folder/'setup.json')
    assert second['pin']==filehash(ev/'parity/pinned_start.json')
    begin311=read(sub/'start.json')
    assert begin311['script']==filehash(src/'code/win311b.py') and begin311['wheels']==second['wheels']
    assert begin311['plan']==PY311 and begin311['exe']==second['exe'] and begin311['python']=='3.11.9'
    assert begin311['exe']==read(ev/'minors/prepared.json')['versions']['3.11.9']['cli']
    prev=read(ev/'parity/pinned_archive.json')
    ctrl=read(ev/'parity/matrix_standardized.json')
    numeric_rec=read(ev/'numeric/pinned.json')
    times=[read(ev/'frozen.json')['utc'],reg['utc'],setup['utc']]
    rows=[]
    records={}
    for mode in reg['expected']+second['modes']:
        new=len(mode)>1
        dest=sub if new else folder
        entry=ensure(dest/(mode+'.json'),EXPECTED[mode])
        begin=ensure(dest/(mode+'-begin.json'),entry['begin'])
        assert begin['mode']==entry['mode']==mode
        if mode=='W311':times.extend([second['utc'],begin311['utc']])
        times.extend([begin['began'],begin['utc'],entry['utc']])
        assert begin['setup']==filehash(dest/('start.json' if new else 'setup.json'))
        assert begin['script']==(begin311['script'] if new else setup['driver'])
        assert begin['package']==ORIGIN and begin['record']==ARCHIVED['assembled']
        assert begin['versions']==PINS and begin['training_only'] and not begin['updated_hyperparameters']
        assert begin['shared_with_val']==begin['validation_calls']==begin['semantic_calls']==begin['acceptance_calls']==0
        assert begin['train']==2584 and begin['augmented']==6973 and begin['augmentation']==prev['augmented']['sha256']
        q=entry['matrix']
        assert q['size']==[130587,57] and q['positives']==18527 and len(q['columns'])==57
        assert q['row_weight']==ctrl['w']
        if mode=='W':
            assert q['input_hash']==prev['matrix_sha'] and entry['receipt']==prev['repeat'][0]
            assert entry['comparison']==prev['comparison']
            v=collections.Counter()
            for item in entry['details']['feature_diff']:v['split_on_'+item['channel']]+=item['count']
            dif=numeric_rec['differences']
            assert dif['threshold']==entry['details']['changed_thresholds']==45 and dif['row_node_changes']==93
            assert v=={k:x for k,x in dif.items() if k.startswith('split_on_')}
        if new:
            assert begin['seed']==0 and begin['isolated'] and begin['source']==EXPECTED[mode[0]]==second['comparisons'][mode[0]+'.json']
            assert begin['python']=='3.11.9' and all(t['num_threads']==1 for t in entry['threadpool'])
            assert all(t['architecture']=='Haswell' for t in entry['threadpool'] if t['internal_api']=='openblas')
            pair=records[mode[0]]
            assert q['diff_columns']==[i for i,h in enumerate(q['columns']) if h!=pair['matrix']['columns'][i]]
            assert entry['matched_candidates']==(q['input_hash']==pair['matrix']['input_hash'])
            assert entry['matched_pairs']==(entry['receipt']['pair_design']==pair['receipt']['pair_design'])
            assert entry['matched_candidates'] and not q['diff_columns']
            for name in ('mu','sd'):assert len(entry['differing'][name])==entry['details']['gate'][name]['changed']
            changes=pair['matrix']
            assert entry['numerical']==pair['numerical']
        else:
            changes=q
            assert sum(q['by_feature'])==q['changed_cells'] and 0<=q['changed_rows']<=q['changed_cells']
            if mode!='W':
                assert [v!=0 for v in q['by_feature']]==[s!=t for s,t in zip(q['columns'],records['W']['matrix']['columns'])]
                assert q['target_hash']==records['W']['matrix']['target_hash']
            if mode in ('N','D'):
                for key in ['matrix','receipt','numerical','comparison','details']:assert entry[key]==records['W'][key]
        verify_difference(entry)
        det,calc=entry['details'],entry['numerical']
        assert calc['calls']==1123278 and calc['distinct']==1827 and det['changed_leaves']==0
        meta=dict(mode=mode,python=begin.get('python','3.12.14'),train=2584,augmented=6973,rows=130587,
          log_calls=calc['calls'],log_diff_W=calc['changed'],log_largest_spacing=calc['maximum_ulp'],
          cells_diff_W=changes['changed_cells'],rows_diff_W=changes['changed_rows'],largest_cell=changes['cell_max'],
          design=q['input_hash'],trees_equal=entry['comparison']['exact_trees'],total_trees=140,
          nodes=det['nodes'],leaves=det['leaves'],changed_leaves=det['changed_leaves'],
          changed_thresholds=det['changed_thresholds'],max_float64_steps=det['largest_step'],max_delta=det['maximum'])
        for z,v in det['gate'].items():
            meta.update({z+'_length':v['items'],z+'_changed':v['changed'],z+'_max':v['maximum']})
        rows.append(dict(meta,exact_forest=entry['exact_forest'],exact_gate=entry['exact_gate'],
                     identical=entry['exact_bytes'],**entry['receipt'],evidence=EXPECTED[mode]))
        records[mode]=entry
    sat(times)
    assert len(rows)==6
    return {'archive-fit.csv':archive(ev,src),'archive-arithmetic.csv':rows,'archive-outputs.csv':numeric(ev,src)}
if __name__=='__main__':
    from collect63 import w,k,ev,copy,put,forbidden
    assert __debug__
    files=[]
    for name in ('parity','numeric'):
        files.extend((p,ev/name/p.name) for p in (w/name).glob('*.json'))
    for dirname,where in [('arithmetic','precision63-01'),('python311','win311-02')]:
        files.extend((p,ev/dirname/p.name) for p in (w.parent/where).glob('*.json'))
        for f in ['registration.json','plan.md']:files.append((w/'publication'/dirname/f,ev/dirname/f))
    assert len(files)==28
    for a,b in files:
        p=a.read_bytes()
        assert not any(s in p for s in forbidden) and b'Users' not in p
    for a,b in files:copy(a,b)
    found=verify_d1(ev,w)
    for n,q in found.items():
        put(k/'tables'/n,csvbytes(q))
        print('Archive',n,len(q))
    copy(w/'code/arithmeticproof63.py',k/'tools/arithmeticproof63.py')
