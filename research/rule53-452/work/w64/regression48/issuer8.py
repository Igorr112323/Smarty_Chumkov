"""R52 control-a plus R45 control-b for the comparison. Only technical input records."""
from trust8 import W,BASE,sha,checked,need,NATIVE,BUILDER,ORIGIN,js
import json,zlib
from pathlib import Path
SOURCES={
  "runtime/release52/control-a/summary.json": "b4ad2f03c16ae1954b74f1efbbafa1c923f86ec892b8d36b175d11605d769820",
  "runtime/release52/control-a/inputs/XGP-196.json": "e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8",
  "runtime/release52/control-a/inputs/XGO-5.json": "67490193babd43324b2d517ae40a4fbcb88646108dd7fc55a25c4bad21a14661",
  "runtime/release52/registration.json": "392a63c549c4b48b628cbe3419386fe7cfbdd437675b5c20e24e437957899056",
  "runtime/release52/release52b.py": "adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e",
  "runtime/light48/HANDOFF.md": "c12273d5626cd33a3660810895af63c10764d7f8178286b0a329f8113f51d830",
  "runtime/release52/control-a/XGP-196-existing.json": "68f6d6b5b8b11ce914c5039596df387754eff981e72d09f7ffae92a6aa48cb3a",
  "runtime/release52/control-a/XGO-5-existing.json": "9acc06dc760b9504319b05c22277d21ae6511201571677f173457ea769cdf69f",
  "runtime/release45/control-b/inputs/XGO-5.json": "3db89f9df09104756988f2b03b08ab92b71015e47777eb60ed6a14b8be0f5c82"
}
A='runtime/release52/control-a/'
PRIMARY=A+'inputs/XGP-196.json'
COMPARISON='runtime/release45/control-b/inputs/XGO-5.json'
PREPARED={'L48':SOURCES[PRIMARY],'L46':SOURCES[COMPARISON]}
def sources():
    reports={key:json.loads(checked(W/key,h)) for key,h in SOURCES.items() if key.endswith('.json')}
    for path,h in SOURCES.items():checked(W/path,h)
    control=reports['runtime/release52/registration.json']
    need(control['schema']=='technical-plans.1' and control['authorized']==['control','check'] and
         not control['official'] and not control['executed'] and control['stage']=='control-a','issuer_stage')
    need(Path(control['root'])==W/'runtime' and len(control['files'])==32,'issuer_tools')
    for entry,h in control['files'].items():
        need(entry.startswith(('release52/','release45/','light48/')) and '..' not in entry,'issuer_path')
        checked(W/'runtime'/entry,h)
    return reports
def inspect(assembled,products):
    inputs=sources()
    summary=inputs[A+'summary.json']
    need(summary['schema']=='release-control.2' and summary['generation']=='R52' and
        summary['plan']==NATIVE['work/w64/runtime/release52/plan.md'],'issuer_registration')
    need(summary['builder']==dict(old=ORIGIN,source=BUILDER,added=['--hidden-import','spanver.plugin64'],
        entry=NATIVE['work/repo/tools/exe_entry.py']),'issuer_tool_delta')
    need(all(summary[k] is False for k in ('accepted','executed','release_built','measured')),'issuer_status')
    methods=summary['methods']
    need(set(methods)=={'XGP-196','XGO-5'},'issuer_methods')
    companion=inputs[COMPARISON]
    prior=companion['environment']['native_flags']
    need(prior[8:10]==['--collect-data','spanver'],'issuer_legacy_flags')
    reports={}
    expected=set('builder edits entry63 flags generation graph hash legacy_edits method mode placement plugin program recipe resource template29 template41 template43 weight zip'.split())
    for tag,method in (('L48','XGP-196'),('L46','XGO-5')):
        files,rec,original,history,note=products[tag]
        record=methods[method]
        desc=inputs[A+'inputs/'+method+'.json']
        audit=inputs[A+method+'-existing.json']
        config=desc['configuration']
        meta=desc['engineering']
        ident=assembled['identity'][tag]
        need(desc['generation']=='R52' and desc['method']==method and desc['schema']=='release-input.2' and
             desc['procedure']==summary['plan'] and not desc['acceptance'] and not desc['approved_build'],'issuer_permission')
        need(desc['environment']['native_flags']==prior[:10]+['--hidden-import','spanver.plugin64']+prior[10:],'issuer_flags')
        need(record['unchanged'] is True and record['rejected']==audit['rejected'] and set(record['rejected'])==expected
             and all(v is True for v in record['rejected'].values()),'issuer_controls')
        need(record['source_count']=={k:len(v) for k,v in desc['sources'].items()},'issuer_counts')
        need(record['model_json']==config['model_json']==history['envelope'],'issuer_model')
        need(config['method']==method and config['mode']==tag and config['placement']==('full' if tag=='L48' else 'product'),'issuer_mode')
        need(config['recipe']==original['recipe'] and config['full']==original['full'] and
             config['active']==config['plugin_model']==original['active'],'issuer_projection')
        need(config['limits']==[4096,65536] and config['version']=='0.4.1' and
             all(config[k]==rec[k] for k in ('web','calibration','theta','entry63','long','reduction')),'issuer_config')
        need(meta['graph']==ident['graph'] and meta['resource']==original['runtime'] and
             meta['product']==rec['product'] and meta['model_packed']==rec['model_packed'] and
             meta['zip']==note['zip'] and config['plugin']==rec['plugin']['spanver/plugin64.py'],'issuer_assets')
        need(audit['shell']['success'] and audit['shell']['files_ok']==86,'issuer_export')
        tech=audit['technical']
        native=tech['predicted_native']
        need(tech['count']==86 and tech['checked_hash'] and tech['crc'] and tech['exact_rebuilt_caches'] and
             not tech['changed_from_technical'] and tech['receipt']['sha256']==note['receipt'],'issuer_existing')
        need(native['mode']==tag and native['name']==original['name'] and native['edits_owner']=='spanver.product' and
             native['mandatory']==['spanver.product','spanver.plugin64'] and native['source_only'] and
             not native['executable_built'] and native['paired_edits']==ident['edits'],'issuer_native')
        need(native['imports']==ident['bridge']['imports'],'issuer_bridge')
        for key,row in native['entries'].items():
            need(row['mandatory'] and row['f41']==(key=='spanver.product') and
                 row['detector']==(key==('spanver.product' if tag=='L48' else 'spanver.plugin64')) and
                 row['sha256']==sha(files[key.replace('.','/')+'.py']),'issuer_placement')
        need({k:d['sha256'] for k,d in tech['members'].items()}==ident['archive_sha'],'issuer_members')
        for name,info in tech['members'].items():
            need(info['bytes']==len(files[name]) and info['crc32']==format(zlib.crc32(files[name]),'08x'),'issuer_crc')
        need(tech['pep552']=={k:v[:16].hex() for k,v in files.items() if k.endswith('.pyc')},'issuer_pep552')
        for role,rel in [('audit',A+method+'-existing.json'),('input',A+'inputs/'+method+'.json'),
                         ('existing_zip',note['folder']+'/spanver-0.4.1.zip')]:
            item=record[role]
            need(W/rel==Path(item['path']) and (W/rel).stat().st_size==item['bytes'],'issuer_location')
            need(item['sha256']==(note['zip'] if role=='existing_zip' else SOURCES[rel]),'issuer_location_hash')
        if tag=='L46':
            need(config==companion['configuration'] and companion['generation']=='R45' and
                 companion['engineering']['zip']==note['zip'],'comparison_retained')
        reports[tag]=dict(technical_control='R52',method=method,audit=record['audit']['sha256'],
            release_generation='R52' if tag=='L48' else 'R45',release_input=PREPARED[tag],
            earlier_controls=len(expected),members=tech['count'],predicted=native['entries'],
            prescribed_flags=desc['environment']['native_flags'])
    return dict(pins=SOURCES,summary=SOURCES[A+'summary.json'],registration=SOURCES['runtime/release52/registration.json'],
       inputs=PREPARED,methods=reports,registered=32,release_built=False,client_run=False,product_run=False)
