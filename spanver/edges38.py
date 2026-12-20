"""Evaluate evidence for candidate regions and differences to adjacent claims."""
from __future__ import annotations
import numpy as np
from .lattice38 import semantic
from .grounds38 import within
from .readout38 import predict

KEYS=('guard','semantic','contradiction','grounded','agree','asserted_fact','asserted',
    'hybrid','modifier','slot_gap','slot_missing','disc_ungrounded','slot_conflict','detail_mass',
    'disc_nonassertion','disc_contrast','disc_introduced_example','lift_adjective','grounding',
    'content_claim','disc_introduced_view')
KEEP={'proof_here','proof_shift','proof_diff','proof_peak','proof_high','proof_low','proof_all'}
AVOID=('relative_start','relative_end','left_missing','right_missing','r_list','r_attribution',
       'start','end','quoted','qmark','doc_','total_units','global_terms','breaks','chars','digits')

def design(m,z,L,D,K,names,variant,activation=None):
    names=list(map(str,names))
    if variant!='wide':
        idx=[j for j,key in enumerate(names)if not any(k in key for k in AVOID)and key not in ('terms','length')]
        names=[names[j]for j in idx]
        L=L[:,idx]
    if variant=='content':
        idx=[j for j,key in enumerate(names)if key not in ('whole','portion','sentence','fraction','coverage','contained','head_fraction','begins','finishes','touch','column','terminal','proportional_terms','colon')]
        names=[names[j]for j in idx]
        L=L[:,idx]
    blocks=[L]
    semantic_features,cols=semantic(m,D,K,z,KEYS)
    idx=[j for j,key in enumerate(cols)if '_'.join(key.split('_')[:2])in KEEP]
    blocks.append(semantic_features[:,idx])
    names.extend(cols[j]for j in idx)
    if activation is not None:
        A=activation.astype('f4')
        assert A.shape==(len(D),96)
        blocks.append(A)
        names.extend('match_'+str(i)for i in range(96))
    # Confidence and local deficit when a candidate is unsupported but the
    # rest of a response has high token overlap and a low NLI risk.
    features={key:semantic_features[:,j] for j,key in enumerate(cols)}
    anchor=np.maximum(0,1.-features['proof_otherlow_hybrid'])
    high=features['proof_high_asserted_fact']
    doubt=np.maximum(features['proof_high_contradiction'],features['proof_high_slot_missing'])
    clear=features['proof_here_content_claim']
    high_gap=np.maximum(0,high-features['proof_otherhigh_asserted_fact'])
    modifiers=features['proof_high_modifier']
    active=features['proof_here_agree']
    q=np.column_stack([high*clear*anchor,doubt*clear*active,high_gap*anchor,
        high*modifiers*anchor,np.maximum(doubt,modifiers)*active*clear,
        high*features['proof_here_disc_ungrounded']*clear,
        features['proof_high_disc_contrast']*high,high*active,active*anchor])
    blocks.append(q.astype('f4'));names.extend('anchored_'+str(i) for i in range(q.shape[1]))
    return np.column_stack(blocks),names

def estimate(x,model,names):
    if list(names)!=model['names']:raise ValueError('unexpected region representation')
    return predict(model['model'],x)
