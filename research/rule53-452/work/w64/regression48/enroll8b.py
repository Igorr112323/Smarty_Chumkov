"""Register the reviewed technical identities. Never issue a release hash or a model selection."""
import hashlib,sys,os
from pathlib import Path
D=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and
        D==Path('F:/Smarty_Chumkov_work/work/w64/regression48') and
        hashlib.sha256((D/'trust8.py').read_bytes()).hexdigest()=='9eb0e34ea6e777fff9e2e2e90ae0154179319cf1120f66f97b39b01aca0557f7' and
        hashlib.sha256((D/'identity8.py').read_bytes()).hexdigest()=='3624cf778e2e9c5ea07c640fe6c1d5ef95a2bb7a4e49da9866e72bce5704c0b6'):
    raise RuntimeError('Initialization')
sys.path.insert(0,str(D))
import trust8 as trust
def compose(previous,controls):
    import identity8 as auth
    from identity4 import stamp,source_id
    from format3 import PROD,PLUGIN,MODEL,REPLACE,RUNTIME,uncompressed
    fixed,bundle,products=controls
    pins={}
    dags={}
    scopes={}
    approved={}
    known=previous['formats']['technical']
    for tag in ('L46','L48'):
        origin=auth.PRIOR[tag]
        files,meta,baseline,prior,note=products[tag]
        pin={k:baseline[k] for k in ('active','name','method','full','recipe','envelope','runtime','switch')}
        trust.need(baseline==known[origin],'registered_parent')
        if tag=='L48':
            raw=note['origin']['source']
            table=meta['l48']['lexical']
            trust.need(set(table)=={PROD} and stamp(table[PROD])==note['origin']['map'],'inner_map')
            lex=stamp(table)
            expected='74940eb4f00d07f28779085bfc262f5d89d7a644a8f818180d014ef3cbf7bf53'
            trust.need(meta['product']==expected and meta['training_graph']['graph_sha']==
                       '9559efa82eec0230ff0ce2064a4ba0a5cb2024ed74b9bcdbc9c9a838e31efe5f','target')
            trust.need(meta['code']=='c8bfed529b3e7ca95514a11751a542251c5b8362ea412e09cb142e7474e60579','target_sources')
        else:
            raw=prior['archive_sha'][PROD]
            lex=None
        name=pin['name']
        digits=uncompressed(files[MODEL],'model_stream')
        sid=source_id(files[PROD],name,trust.sha(files[MODEL]),trust.sha(digits))
        pin.update(zip=note['zip'],zip_bytes=note['bytes'],receipt=note['receipt'],folder=note['folder'][8:-9],
            graph=meta['training_graph']['graph_sha'],code=meta['code'],plugin=trust.sha(files[PLUGIN]),
            lexical=lex,uncompressed={PROD:raw,PLUGIN:trust.sha(files[PLUGIN])},source_id=sid,
            placement='full' if tag=='L48' else 'product',parent_dag=prior['dag'],ancestor=origin,
            input_path=auth.KEYS[tag],source=prior['archive_sha'][PROD])
        trust.need('runtime/'+pin['folder']+'/standard'==note['folder'],'archive_path')
        check=auth.ancestry(tag,pin,products[tag],fixed['references'],previous)
        fixed_names={k:h for k,h in check['archive_sha'].items() if k not in REPLACE}
        trust.need(len(fixed_names)==80 and pin['runtime']==trust.sha(files[RUNTIME]),'immutable_files')
        approved[tag]=stamp(fixed_names)
        scopes[tag]=stamp(check['legacy_routes'])
        dags[tag]=check['dag']
        pins[tag]=pin
    return dict(revision='R64.8',parent=trust.PREVIOUS,client=trust.CLIENT_M,
                client_admission=trust.CLIENT_A,technical=pins,dags=dags,scopes=scopes,fixed=approved,
                native_source=trust.NATIVE,release_constructed=False,confirmations=0,
                checks={'L46':66,'L48':75},classification=auth.classify(previous,pins)['counts'])
if __name__=='__main__':
    if sys.argv[1:] not in (['--register'],['--verify']):raise SystemExit('Choose --register or --verify')
    prior=trust.load()
    import identity8 as auth
    form=compose(prior,auth.client_identity())
    print('Lineage',form['dags'],form['classification'])
    if sys.argv[1:] == ['--register']:
        (D/'peptemp8').mkdir()
        print('binding8.json',trust.write('binding8.json',form))
    else:
        trust.checked(D/'binding8.json',trust.sha(trust.js(form)))
        print('Verified binding8.json',trust.sha(trust.js(form)))
