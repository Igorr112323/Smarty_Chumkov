"""Static, in-memory negative controls. No controller starts a client."""
from lock48 import *
def alter(b):
    return b[:-1]+bytes([b[-1]^1])
def matrix(a,e,tech,report,products,c,page):
    refusals=[]
    def fail(subject,case,reason,fn):
        try:fn()
        except ValueError as exc:
            need(str(exc)==reason,subject+'_'+case+': '+str(exc))
            refusals.append(dict(subject=subject,case=case,expected=reason,observed=str(exc),rejected=True))
        else:raise AssertionError('unexpected acceptance '+case)
    def replaced(files,key,value):
        return {**files,key:value}
    for tag in ('L46','L48'):
        files,rec,pin,ancestor,note=products[tag]
        name=note['model']['name']
        path=W/note['folder']/'spanver-0.4.1.zip'
        blob=read(path,note['zip'])
        guard=lambda case,reason,fn:fail(tag,case,reason,fn)
        guard('unknown_archive','technical_sha',lambda:expected(alter(blob),note['zip'],'technical_sha'))
        guard('large_archive','zip_limit',lambda:unpack(bytes(600001),a))
        guard('alien_path','member_path',lambda:safe_names([*files,'../other.py'],a['names']))
        guard('duplicate','duplicate',lambda:safe_names([*files,PROD.upper()],a['names']))
        guard('missing_member','members',lambda:safe_names(set(files)-{TREE},a['names']))
        guard('stale_index','index',lambda:check_index(replaced(files,TREE,alter(files[TREE]))))
        key='spanver/api.py'
        guard('api','client_files',lambda:check_ui(a,c,page,replaced(files,key,alter(files[key]))))
        guard('changed_design','web',lambda:check_ui(a,c,page,replaced(files,WEB,alter(files[WEB]))))
        guard('renamed','method',lambda:model(a,files,name+'-X',pin))
        guard('packing','packed',lambda:model(a,replaced(files,MODEL,alter(files[MODEL])),name,pin))
        guard('wrong_active','weights',lambda:model(a,files,name,dict(pin,active='0'*64)))
        guard('substituted_curve','calibration',lambda:model(a,replaced(files,CAL,alter(files[CAL])),name,pin))
        guard('substituted_runtime','runtime',lambda:model(a,replaced(files,TABLE,alter(files[TABLE])),name,pin))
        for cache in PYC:
            bad=bytes(4)+files[cache][4:]
            guard('cache_magic_'+cache.split('-')[-1][:3],'cache_format',lambda:check_cache(replaced(files,cache,bad)))
        guard('unknown_delta','issue_files',lambda:changed(a,files,replaced(files,PLUG,alter(files[PLUG]))))
        guard('code_append','issue_product',lambda:release_text(files,replaced(files,PROD,files[PROD]+b'\n')))
        guard('wrong_method','issue_method',lambda:release_form(a,products[tag],files,name))
    old,rec=products['L47'][:2]
    files,record=products['L48'][:2]
    z=report['lexical']
    raw=maps48.restore(files[PROD],z,e['original'],prefix=True)
    h=maps48.hot50(a,old[PROD])
    hp=maps48.hp49(a,old[PLUG])
    fail('L48','h50_output','h50_output',lambda:maps48.hot50(a,old[PROD]+b'\n'))
    fail('L48','hp49_output','hp49_output',lambda:maps48.hp49(a,old[PLUG]+b'\n'))
    fail('L48','implementation','link_implementation',lambda:maps48.linkage(a,h,hp+b'\n',raw,files[PLUG]))
    fail('L48','facade','link_bridge',lambda:maps48.linkage(a,h,hp,raw,alter(files[PLUG])))
    fail('L48','unapproved_entry','shared_full',lambda:maps48.share51(a,old[ENTRY],alter(files[ENTRY]),old[PROD],raw))
    fail('L48','missing_map_row','spaces_size',lambda:maps48.restore(files[PROD],dict(z,gaps=z['gaps']-1),e['original'],prefix=True))
    fail('L48','origin_substitution','spaces_endpoints',lambda:maps48.restore(files[PROD],z,'0'*64,prefix=True))
    fail('L48','sv26_container','sv26_container',lambda:maps48.recover_asset(a,old[V26],old[TREE],alter(files[V26]),files[TREE]))
    fail('L48','sv26_decoder','sv26_decoder',lambda:maps48.recover_asset(a,old[V26],old[TREE],files[V26],alter(files[TREE])))
    sv=inflated(files[V26])
    fail('L48','sv26_version','sv26_header',lambda:maps48.inverse_sv26(sv[:4]+b'\1'+sv[5:]))
    fail('L48','sv26_mask','sv26_mask',lambda:maps48.inverse_sv26(sv[:16243]+b'\2'+sv[16244:]))
    fail('L48','sv26_index','sv26_key',lambda:maps48.inverse_sv26(sv[:25779]+b'\xff\xff'+sv[25781:]))
    fail('L48','sv26_raw','sv26_mismatch',lambda:expected(maps48.inverse_sv26(alter(sv)),sha(inflated(old[V26])),'sv26_mismatch'))
    fail('L48','undeclared_file','parent_delta',lambda:maps48.new_delta(a,old,replaced(files,CAL,alter(files[CAL])),report))
    fail('L48','substituted_file','member_precommit',lambda:maps48.new_delta(a,old,replaced(files,TREE,alter(files[TREE])),report))
    # Binding failures only. There is no qualifying key, lock file or releasable package here.
    p=dict(role='primary',name=PRIMARY,exe='stub',exe_sha256='example')
    q=dict(role='comparison',name=SECOND)
    fail('binding','swap','roles_order',lambda:pairs([q,p]))
    fail('binding','rename','roles_name',lambda:pairs([dict(p,name='other'),q]))
    fail('binding','extra_exe','roles_exe',lambda:pairs([p,dict(q,exe='stub')]))
    fail('binding','missing_row','roles_count',lambda:pairs([p]))
    fail('binding','unsigned','freeze_state',lambda:frozen({}))
    fail('binding','input_path','freeze_path',lambda:safe_release('work/w64/../other.zip','.zip'))
    fail('binding','missing_pin','required_pin',lambda:map_pins({'pinned':{}},{NEXT+'manifest.json':C64}))
    fail('binding','wrong_input','issuer_binding',lambda:source({'pinned':{}},p,e['proposal'],'0'*64))
    previous=a['pins']['runtime/release45/control-b/inputs/XGP-196.json']
    fail('binding','old_input','issuer_previous',lambda:registered_issuer(a,e,{'pinned':{}},p,previous))
    sizes={tag:sum(x['subject']==tag for x in refusals) for tag in ('L46','L48','binding')}
    need(len(refusals)==len({(r['subject'],r['case']) for r in refusals}) and sizes=={'L46':18,'L48':33,'binding':9},'control_counts')
    return refusals,sizes
