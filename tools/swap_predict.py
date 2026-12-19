"""Offline inference for the validation-locked models in study 21."""
import argparse,json
from pathlib import Path
from statistics import median
from tools.prec_predict import Predictor as Previous,DIR
from spanver.prec_meta import evaluate,matrix
from spanver.prec_policy import produce
from spanver.prec_evidence import Bilingual
from spanver.compact_claims import result
from spanver.swap_committee import source_views,vote,consensus,bid,decode
from spanver import swap_exchange as exchange,swap_joint as joint
from spanver.swap_units import units,localize
from spanver.swap_cover import alternatives,decide
from spanver.claim_policy import overlap

def locks():
    groups={}
    for tag in ('first','guard','transfer','curve','budget','committee'):
        book=json.loads((DIR/f'swap_{tag}_lock.json').read_text('utf8'))
        plans={}
        for key,obs in book['validation'].items():
            cfg=obs['cfg']
            if 'cuts' in cfg:
                cfg['cuts']=[median(cfg['cuts'])]
            plans[key]=cfg
        groups[tag]=plans
    return groups

class Predictor(Previous):
    def __init__(self,plan):
        super().__init__('f/cost-long')
        self.plan=plan
        self.family,name=plan.split('/',1)
        self.rules=locks()
        if self.family in ('units','cover','joint','reserve'):
            self.swap_cfg=json.loads((DIR/f'swap_{self.family}_lock.json').read_text('utf8'))['validation'][name]['cfg']
        elif self.family=='exchange':
            self.exchange_heads=json.loads((DIR/'swap_exchange_heads.json').read_text('utf8'))
            self.swap_cfg=json.loads((DIR/'swap_exchange_lock.json').read_text('utf8'))['validation'][name]['cfg']
        else:
            self.swap_cfg=self.rules[self.family][name]
        del self.rules['committee']
        need={'long','tydi'}
        if self.family=='committee':
            need.update(v['head'] for v in self.rules['transfer'].values())
        elif self.family=='transfer':
            need.add(self.swap_cfg['head'])
        for key in sorted(need):
            if key not in self.heads:
                self.heads[key]=json.loads((DIR/f'prec-{key}.json').read_text('utf8'))
        self.alt=json.loads((DIR/'prec-meta-1.json').read_text('utf8'))
        self.load()
        self.checker=Bilingual()

    def refine_swaps(self,a,d,ctx,p,raw,view,sem,lex):
        u=[evaluate(x,self.second) for x in matrix(a,raw,view,sem,lex,[None]*len(lex))]
        evidence=self.checker(a,d)
        v=[evaluate(x,self.alt) for x in matrix(a,raw,view,sem,lex,evidence)]
        heads=set(p)-{'tydi'}
        views=source_views(a,ctx,p,u,v,median(self.choice['cuts']),heads)
        c,base,opts=views['long']
        cfg=self.swap_cfg
        if self.family in ('joint','reserve'):
            item=joint.context(a,d,evidence,ctx,c,base,opts,self.rules['budget'],0)
            if self.family=='reserve':
                pred=decode(base,joint.reserve(item,cfg),median(cfg['cuts']))
            else:
                pred=decode(base,joint.offer(item,cfg),cfg['threshold'])
        elif self.family in ('units','cover'):
            parent=cfg['parent']
            pred=base if parent=='initial' else vote('budget',self.rules['budget'][parent],0,ctx,c,base,opts,views)
            seq=units(a,d,c,evidence) if opts else []
            if self.family=='cover':
                pred=decide(alternatives(a,seq,c,pred),pred,cfg)
            else:
                item=localize(seq,pred,cfg['mode'],cfg['depth'])
                if item and item[0]>=cfg['min']:
                    pred=item[1]
        elif self.family=='exchange':
            example=exchange.example(ctx,c,base,opts)
            proposals=[exchange.proposal(example,heads,cfg['kind'],cfg['penalty']) for heads in self.exchange_heads]
            decision=None if not example else (median(x[0] for x in proposals),proposals[0][1])
            pred=decode(base,decision,cfg['cut'])
        elif self.family=='committee':
            point=consensus(self.rules,0,ctx,views)
            pred=decode(base,bid(point,cfg['mode'],cfg['price']),cfg['cut'])
        else:
            pred=vote(self.family,cfg,0,ctx,c,base,opts,views)
        if self.family=='transfer':
            c=views[cfg['head']][0]
        by={r['lr']:r for r in c}
        def format_span(lr):
            if lr in by:
                return produce(by[lr])
            nearest=max(c,key=lambda cell:overlap(lr,cell['lr']))
            return produce(dict(nearest,l=lr[0],h=lr[1]))
        out=[format_span(pair) for pair in pred] if opts else ctx['base']
        return result(a,d,out,'study21-'+self.plan)

def main():
    par=argparse.ArgumentParser()
    par.add_argument('--plan',required=True)
    par.add_argument('--document-file',type=Path,required=True)
    par.add_argument('--answer-file',type=Path,required=True)
    p=par.parse_args()
    print(json.dumps(Predictor(p.plan)(p.answer_file.read_text('utf8'),
                                      p.document_file.read_text('utf8')),ensure_ascii=False))
if __name__=='__main__':
    main()
