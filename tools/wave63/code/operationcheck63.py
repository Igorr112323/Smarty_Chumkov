"""Verify actual service and Windows artifacts, independent of the launch side."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from timecheck63 import *
def examine(ev,source,name):
    op=ev/'function/operations'
    z=read(op/'identity.json')
    meta=read(op/name/'start.json')
    assert meta['binary']==z['exe'] and meta['release']==z['zip'] and meta['runtime']==z['runtime']
    assert meta['native_freeze']==filehash(op/'identity.json')
    assert meta['operations']==filehash(source/'plans/operations/plan.md')
    assert meta['hardware']==filehash(ev/'audit/hardware.json')
    assert meta['env']==filehash(ev/'audit/environmentF.json')
    return op/name,z,meta
def interfaces(ev,src):
    area,identity,marker=examine(ev,src,'service')
    code=src/'code'
    assert marker['script']==filehash(code/'service63.py')
    complete=read(area/'complete.json')
    assert complete['proof']==filehash(area/'start.json') and all(complete['same'].values())
    details=[]
    for key in ('zip310','zip312','exe'):
        rec=ensure(area/(key+'.json'),complete['receipts'][key])
        assert rec['arm']==key and rec['source']==complete['proof']
        cli=rec['cli'];http=rec['http'];dom=http['dom']
        assert cli['version']=='spanver '+identity['version']
        calls=cli['calls']
        assert len(calls)==12 and [a[1] for a in calls]==[0,0,0,0,2,2,2,0,2,0,2,2]
        assert all(cli[k] for k in ('bom_crlf_equal','empty','invalid_utf8','lexical','missing_model_rejected','null_byte'))
        assert cli['max_chars']==2000000 and cli['too_long_rejected']==[2000001,2000001]
        assert http['origin']=='http://localhost:8765' and http['port']==8765
        assert http['health']=={'status':'ok','backend':'compact','service':'spanver'}
        assert http['invalid']==[400]*6+[415,403] and http['rejections']==[413,413] and http['missing_route']==404
        assert http['max_lengths']==[2000000,2000000] and http['mixed_parallel_calls']==12
        assert http['headers'] and http['repeat_equal'] and http['same_page']
        assert dom['script']==filehash(code/'ui63.cjs') and dom['actual_marks']==cli['spans']
        assert not dom['layout_tested'] and dom['simulated_controls'] and not dom['network']
        assert all(dom[k] for k in ('file_utf8','inclusive_unicode','invalid_file','length_check','server_error','stale_ignored','unchanged_app_script'))
        assert http['response']==cli['full_response'] and http['boundary']==cli['boundary']
        details.append(dict(format=key,cli_expected=len(calls),cli_valid=sum(v[1]==0 for v in calls),cli_rejected=sum(v[1]==2 for v in calls),
            values_equal=http['response']==cli['full_response'],endpoint=http['origin'],web_sha256=http['page_sha'],
            status=http['health']['status'],spans=cli['spans'],http_rejections=' '.join(map(str,http['invalid']+http['rejections'])),
            missing=http['missing_route'],simultaneous=http['mixed_parallel_calls'],threads=http['threads'],limit=cli['max_chars'],
            response=cli['full_response'],boundary=http['boundary']))
    for k in ('web_sha256','response','boundary'):assert len({d[k] for d in details})==1
    return details
def portable(ev,source):
    op=ev/'function/operations'
    info=read(op/'identity.json')
    table=[]
    for mode in ('validation','runtime'):
        d=read(op/'portability'/mode/'done.json')
        assert d['driver']==filehash(source/'code/portability63.py') and d['test']==filehash(source/'code/portable63.py')
        assert d['authority']['native_freeze']==filehash(op/'identity.json')
        assert all(d['agreement'].values()) and len(d['versions'])==2
        a,b=d['versions']
        assert (a['python'],b['python'])==PY
        for key in d['agreement']:assert a[key]==b[key]
        for row in d['versions']:
            assert row['zip']==info['original' if mode=='validation' else 'zip']
            assert row['model']==info['model'] and row['calibration']==CAL and row['web']==WEB
            assert row['no_site'] and row['no_network']
            assert row['integrity_negative_tests']==2 and row['invalid_inputs']==23
            assert row['synthetic_pairs']==137 and row['tokens']==16347 and row['calls']==274
            table.append(dict(assembly=mode,**row))
    for key in d['agreement']:assert len({q[key] for q in table})==1
    return table
def extras(ev,source):
    area,z,r=examine(ev,source,'optional')
    done=read(area/'completed.json')
    assert r['script']==filehash(source/'code/features63.py')
    assert done['start']==filehash(area/'start.json')
    installed=ensure(ev/'optional/release.json',done['control'])
    libraries=ensure(ev/'optional/runtime.json',r['runtime_deps'])
    assert r['resources']==libraries['files'] and installed['runtime']==r['runtime_deps']
    m=installed['result']
    assert m['offline'] and m['inputs']==2 and m['weights']=='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
    assert done['calls']['backend']==m['backend']=='ensemble'
    calls=done['calls']
    assert calls['bundle']==m['weights'][:16] and calls['cli']==calls['http']
    assert all(calls[k] for k in ('spans_equal','risk_equal','ai_share_equal','all_except_elapsed'))
    amounts=ensure(area/'size.json',done['size'])
    sizes=amounts['parts']
    assert sizes['model']['count']==6 and sizes['runtime']['count']==16733
    assert sizes['model']['logical']==libraries['model_bytes'] and sizes['runtime']['logical']==libraries['deployed_bytes']
    assert sum(v['logical'] for v in sizes.values())==amounts['logical_with_weights']==z['plus_optional']
    assert sum(v['cluster_roundup'] for v in sizes.values())==amounts['cluster_roundup_excluding_metadata']
    assert amounts['logical_compact']==z['base_all_bytes']
    assert amounts['basic_under_100000000']==(amounts['compact_roundup']<=100000000)
    assert amounts['with_weights_under_1500000000']==(amounts['cluster_roundup_excluding_metadata']<=1500000000)
    return [dict(component=n,**v) for n,v in sizes.items()]
def rollback(ev,source):
    area,z,start=examine(ev,source,'updates')
    done=read(area/'completed.json')
    assert done['proof']==filehash(area/'start.json') and done['all_verified'] and len(done['results'])==5
    assert start['script']==filehash(source/'code/restore63.py')
    rows=[]
    for sha_,key in zip(done['results'],('python-ok','python-bad','native-ok','native-bad','with_weights-ok')):
        rec=ensure(area/(key+'.json'),sha_)
        assert rec['begin']==done['proof'] and rec['invalid']==key.endswith('bad')
        assert rec['initial']!=rec['new'] and rec['distinct'] and rec['manifest_by_application'] and rec['before_verified']
        if rec['invalid']:assert rec['update_exit']==2 and rec['active_untouched'] and rec['refused']
        else:
            assert all(rec[k] for k in ('rollback','restored_all_hashes','kept_new','verified_active'))
            assert rec['rollback_exit']==rec['update_exit']==0
            assert rec['previous']=='spanver 0.3.0' and rec['version']=='spanver 0.4.0'
        rows.append(dict(scenario=key,**{k:rec.get(k) for k in ('mode','invalid','prior_count','new_count','before_verified',
            'manifest_by_application','update_exit','refused','active_untouched','verified_active','rollback','previous',
            'rollback_exit','restored_all_hashes','kept_new','initial','new')}))
    return rows
def browser(ev,source,kit):
    area,z,start=examine(ev,source,'browser')
    end=read(area/'complete.json')
    assert start['script']==filehash(source/'code/page63.py') and start['js']==filehash(source/'code/page63.cjs')
    assert start['service']==filehash(ev/'function/operations/service/complete.json')
    assert end['start']==filehash(area/'start.json')
    assert end['requests']==2 and end['onlyLocal'] and not end['mock']
    assert end['browser']=='151.0.7922.34' and end['playwright']=='1.62.1'
    web=read(ev/'function/operations/service/exe.json')['http']['page_sha']
    assert start['browser']=='ce4635cd0e5dc0e21494542a701f347e91c1f1d821970578d97ed8df4ced50ef'
    data=[]
    for row,vp in zip(end['observations'],(1440,390),strict=True):
        p=kit/'illustrations'/('check-'+str(vp)+'.png')
        assert row['screen_sha']==filehash(p) and row['method']==z['method'] and row['page']==web
        assert row['marks']==2 and row['request']==200 and row['exceptions']==0
        assert all(row[k] for k in ('unicode','dialog','bom','invalid_file','keyboard_span','replaced','no_overflow'))
        assert all(row[s]['width']<=row[s]['view']==vp for s in ('entry','report'))
        data.append(dict(width=vp,browser=end['browser'],engine=start['browser'],test=end['playwright'],
               action=row['op'],marks=row['marks'],http=row['request'],no_overflow=row['no_overflow'],local=end['onlyLocal'],
               page=row['page'],proof_file=p.relative_to(kit).as_posix(),sha256=row['screen_sha']))
    return data
def suite(ev,source):
    rows=[]
    base=ev/'unit'
    expected={'regression':('3.10.11',285,0,0),'children':('3.10.11',9,0,0),'runtime':('3.12.14',75,1,1)}
    for n,(v,p,f,s) in expected.items():
        rec=read(base/(n+'.json'))
        assert rec['python']==v and rec['suite']==n
        stats=rec['summary']
        assert stats==dict(tests=p+f+s,errors=0,skipped=s,failures=f,passed=p)
        rows.append(dict(suite=n,python=v,pytest=rec['pytest'],**stats,exit=rec['exit'],report=rec['xml'],
              receipt=filehash(base/(n+'.json'))))
    earlier=read(base/'children-attempt-1.json')
    assert earlier['summary']['passed']==4 and earlier['summary']['tests']==9
    special=read(base/'junction.json')
    assert special['code']==filehash(source/'code/junction63.py') and not special['original_symlink_test_passed']
    assert special['no_source_reads'] and special['targets_still_empty'] and len(special['results'])==4
    return rows
def operational(ev,source,kit):
    return {'interfaces.csv':interfaces(ev,source),'portability.csv':portable(ev,source),'storage.csv':extras(ev,source),
            'updates.csv':rollback(ev,source),'browser.csv':browser(ev,source,kit),'units.csv':suite(ev,source)}

