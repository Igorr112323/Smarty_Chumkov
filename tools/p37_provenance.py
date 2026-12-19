"""P37 source-only SHA audit. Never open dataset/cache/score members.

20 pre-published model archives, one fixed policy archive and one recipe
archive are downloaded opaquely; ZIP member reads are explicit allowlists.
"""
import hashlib, json, os, subprocess, tempfile, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPO='repos/Igorr112323/Smarty_Chumkov/actions/artifacts/'
PINS={'tools/p26_paired.py':'e43ce8b2bc6946b60ce9724c2a6128102fa0dbca86b8e868e739f63792531524',
      'tools/p26_inference.py':'038566abaef96a748213459337c66ac0a779578ce753d0c2f5008919a646c332',
      'docs/reports/p26-c-reproduction.json':'24ad9109291b74e553777054f49a73a91d7b2b250dbed75015fa5ac71ab2909c',
      'docs/reports/p26-inference-c-check.json':'5f9e7a33ef07321a7140d19d4a7080712fc9eb2feb7b4ff3c834cb39e279b14c',
      'docs/reports/p26-val-profile.json':'d848b6829723bf6967bd867801e9a58cd75481074e25430c9bea3752280e2265',
      'docs/reports/p25-c-selection.json':'af8fb0cb69c3985480ab0ba0ef02395dbe2015ba12e2945a7e7aa42839195ffb'}

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def metadata(aid): return json.loads(subprocess.check_output(['gh','api',REPO+str(aid)]))

def inspect(record, names, folder):
    meta=metadata(record['artifact_id'])
    assert not meta['expired'] and meta['name']==record['name']
    assert meta['digest']=='sha256:'+record['artifact_sha256']
    assert meta['workflow_run']['id']==record['run_id']
    target=folder/'source.zip'
    with target.open('wb') as out: subprocess.run(['gh','api',REPO+str(record['artifact_id'])+'/zip'],stdout=out,check=True)
    assert sha(target)==record['artifact_sha256']
    got={}
    with zipfile.ZipFile(target) as archive:
        for name in names:
            assert archive.namelist().count(name)==1
            h=hashlib.sha256()
            with archive.open(name) as member:
                for block in iter(lambda:member.read(1024*1024),b''):h.update(block)
            got[name]=h.hexdigest()
    target.unlink()
    return got

def run():
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
    for path,expected in PINS.items(): assert sha(ROOT/path)==expected, ('source-pin',path)
    inventory=json.loads((ROOT/'docs/reports/p26-source-preflight.json').read_text())
    ccheck=json.loads((ROOT/'docs/reports/p26-c-reproduction.json').read_text())
    sample=json.loads((ROOT/'docs/reports/p26-inference-c-check.json').read_text())
    profile=json.loads((ROOT/'docs/reports/p26-val-profile.json').read_text())
    assert len(inventory['source_artifacts'])==20 and ccheck['status']=='C-reproduction: exact match' and sample['status']=='passed' and profile['threshold']==.65
    out={'scope':'source-only: model/config/decoder archive members and P26 local pins; no VAL/HELD/cache/score payloads',
         'source_pins':PINS,'source_inventory':'docs/reports/p26-source-preflight.json',
         'VAL_opened':False,'held_opened':False,'new_fits':0,'artifacts':[],
         'independence_note':'Source identity alone does not establish document-disjoint training lineage or a held-only inference path.'}
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for record in inventory['source_artifacts']:
            actual=inspect(record, list(record['members_sha256']),folder)
            assert actual==record['members_sha256'], ('model-member-mismatch',record['name'])
            if record['name'].startswith('v7-wave5-gbm-small-outer-'):
                fold=record['fold']; assert actual['C-selected-policies.json']==ccheck['access_journal'][fold]['gbm_policy_sha256']
            out['artifacts'].append({'fold':record['fold'],'name':record['name'],'artifact_id':record['artifact_id'],
                    'archive_sha256':record['artifact_sha256'],'members_sha256':actual,'status':'exact'})
            print('source artifact exact',record['fold'],record['name'],flush=True)
        auth=json.loads((ROOT/'docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json').read_text())
        policy,=[a for a in auth['artifacts'] if a['name']=='v7-wave8-fixed-policy-gate-FULL5']
        policyrec={'artifact_id':policy['id'],'name':policy['name'],'run_id':49266076106,'artifact_sha256':policy['digest'].removeprefix('sha256:')}
        names=[f'folds/{f}/original-frozen-policy.json' for f in range(5)]
        out['original_frozen_policies']={'source':'W8 immutable archive from saved authentication; member identity bound by full archive digest',
             'archive_sha256':policyrec['artifact_sha256'],'artifact_id':policyrec['artifact_id'],
             'members_sha256':inspect(policyrec,names,folder),'status':'archive-exact'}
        decisionmeta=metadata(16267347229)
        assert decisionmeta['workflow_run']['id']==48271491330 and decisionmeta['workflow_run']['head_sha']=='5a4afeb04b9553ed725e47fd10e68b3f59a0d09b'
        decision={'artifact_id':16267347229,'name':decisionmeta['name'],'run_id':48271491330,'artifact_sha256':decisionmeta['digest'].removeprefix('sha256:')}
        actual=inspect(decision,['result.json'],folder)
        assert actual['result.json']==sample['recipe_sha256'], 'recipe-result-sha-mismatch'
        out['recipe']={'artifact_id':decision['artifact_id'],'archive_sha256':decision['artifact_sha256'],'result_json_sha256':actual['result.json'],'status':'exact'}
    out['arms']={'frozen-TV0-e6':'exact source/member hashes', 'P26-t065':'exact shared sources/profile and decoder pins', 'GBM-plus-small':'exact source/member hashes'}
    out['status']='source-member-exact';return out

if __name__=='__main__':
    result={'status':'preflight-failed','VAL_opened':False,'held_opened':False}
    try: result=run()
    except Exception as e:
        result.update(error_type=type(e).__name__,error=str(e)[:500])
    Path('out/p37').mkdir(parents=True,exist_ok=True)
    Path('out/p37/held-provenance.json').write_text(json.dumps(result,ensure_ascii=True,indent=2)+'\n')
    print('::notice title=P37-Provenance::'+json.dumps(result,ensure_ascii=True,separators=(',',':')).replace('%','%25'))
    if result['status']!='source-member-exact':raise SystemExit(1)
