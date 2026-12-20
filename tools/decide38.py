"""Convert a recorded development decision to a read-only trial specification."""
from pathlib import Path
import argparse,json
from spanver.fact38 import checksum
from tools.scoreboard38 import REPORT
from tools.exam38 import create
from tools.build38 import main as build


def prepare(tag,family,study,arm,reason):
    if family=='pool':
        file=REPORT/('pool-'+study+'.json')
        doc=json.loads(file.read_bytes())
        selection=REPORT/('pool-'+study+'-selection.json')
        assert checksum(selection)==doc['selection']
        fit=json.loads(selection.read_bytes())
        params=fit['selected'][arm]['params']
        params['calibration']=fit['calibration']
        required=set(params['design']['pair'])|set(params['design']['claim'])
        names=[k for k in fit['experts']if k in required]
        config=dict(mode='pooled',view=fit['view'],guard=fit['guard'],experts=names,policy=params)
        path=['report',arm,'val','M','total']
    elif family=='geometry':
        file=REPORT/('geometry-'+study+'.json')
        doc=json.loads(file.read_bytes())
        selection=REPORT/('geometry-'+study+'-selection.json')
        assert checksum(selection)==doc['lock']
        fit=json.loads(selection.read_bytes())
        config=dict(mode='region',view=fit['view'],guard=fit['guard'],regions=fit['fits'],blend=fit.get('weights'),
            policy=fit['arms'][arm]['params'])
        path=['results',arm,'val','M','total']
    elif family=='scope':
        file=REPORT/('scope-'+study+'.json')
        doc=json.loads(file.read_bytes())
        selection=REPORT/('scope-'+study+'-selection.json')
        assert checksum(selection)==doc['selection']
        fit=json.loads(selection.read_bytes())
        assert arm in doc['selected'].values()
        assert checksum(REPORT/(fit['study']+'-selection.json'))==fit['base_selection']
        original=prepare(tag,'mixed',fit['study'],fit['base_arm'],reason)
        config=dict(original['settings'])
        assert config.pop('encoder')=='native'
        config['view']='top-224n'
        config['regions']=fit['detectors']
        config['refine']=dict(heads=fit['detectors'],**fit['arms'][arm]['settings']['M'])
        path=['results',arm,'val','M','total']
    elif family=='mixed':
        file=REPORT/(study+'.json')
        selection=REPORT/(study+'-selection.json')
        doc=json.loads(file.read_bytes())
        assert checksum(selection)==doc['selection']
        fit=json.loads(selection.read_bytes())
        assert arm in fit['selected'].values()
        policy=fit['options'][arm]['params']['M']
        definitions=fit['readouts'] or {}
        engine=fit.get('engine','mixed')
        if engine=='mixed' and not (policy['response']['gate'] in ('fit','blend','confirm','dual','both') or
                policy['units']['score'] in ('specialist','weighted','guided','hybrid_fit','votes')):
            definitions={}
        heads=sorted(set().union(*(set(g)for g in definitions.values())))
        config=dict(mode=engine,view='top-224n',guard=True,advanced=True,policy=policy,readouts=definitions,heads=heads)
        from tools.probeworld38 import needed,masked
        if needed(definitions):config['alignment']=True
        if masked(definitions):config['masked']=True
        path=['results',arm,'val','M','total']
    elif family=='statements':
        file=REPORT/(study+'.json')
        selection=REPORT/(study+'-selection.json')
        doc=json.loads(file.read_bytes())
        assert checksum(selection)==doc['selection']
        fit=json.loads(selection.read_bytes())
        policy=fit['policies'][arm]['policy']
        assert arm in fit['selected'].values()
        definitions=fit['heads'] or {}
        heads=sorted(set().union(*(set(g)for g in definitions.values())))
        config=dict(mode='statements',view='top-224n',guard=True,advanced=True,policy=policy,readouts=definitions,heads=heads)
        path=['results',arm,'val','M','total']
    elif family=='stable':
        file=REPORT/(study+'.json')
        selection=REPORT/(study+'-selection.json')
        doc=json.loads(file.read_bytes())
        assert checksum(selection)==doc['selection']
        fit=json.loads(selection.read_bytes())
        policy=fit['choices'][arm+'/M/5']['policy']
        config=dict(mode='anchors',view='top-224n',guard=True,experts=[],policy=policy)
        path=['profiles',arm,'M','val','total']
    elif family=='anchors':
        file=REPORT/(study+'.json')
        selection=REPORT/(study+'-selection.json')
        doc=json.loads(file.read_bytes())
        assert checksum(selection)==doc['lock']
        fit=json.loads(selection.read_bytes())
        policy=fit['arms'][arm]['policy']
        heads=fit['experts']if policy['gate']=='linguistic'else []
        config=dict(mode='anchors',view='top-224n',guard=True,experts=heads,policy=policy)
        path=['results',arm,'val','M','total']
    elif family=='independent':
        file=REPORT/('independent-'+study+'-val.json')
        kind,strategy=arm.split('/')
        config=dict(mode='independent',view=study,guard=True,policy=dict(kind=kind,strategy=strategy,threshold=.5))
        path=['channels',kind,strategy,'total']
    else:raise ValueError('family')
    view=config.pop('view')
    config.update(encoder={'top-224n':'native','top-224f':'embed8','top-224':'signed'}[view],
                  threads=3 if view=='top-224n'else 4)
    decision=dict(id=tag,development=dict(family=family,study=study,arm=arm),reason=reason,
        validation_file=file.name,validation_digest=checksum(file),validation_keys=path,
        settings=config)
    return decision


def main():
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('family')
    p.add_argument('study')
    p.add_argument('arm')
    p.add_argument('reason')
    opt=p.parse_args()
    if len(opt.reason)<25:raise ValueError('specify rationale before opening the gate')
    value=prepare(**vars(opt))
    create(REPORT/'decisions'/(opt.tag+'.json'),value)
    build(opt.tag)
if __name__=='__main__':main()
