# SPDX-License-Identifier: MIT
"""New selection heads on frozen excluded emissions; no encoder/model/data IO.

Gold is used only by the caller's original own-A. Outer-T error identities never
enter the loss. No historical scorer/encoder is refitted. A new residual scorer
uses pairwise hard negatives, exact-boundary localization and clean negatives;
a separate answer gate sees only pooled input/base-emission features.
"""
from copy import deepcopy
import math

from spanver.v7_inputs import digest
from spanver import v7_candidate_stacking as native

FEATURES = tuple(native.BASE_FEATURES + native.DL_FEATURES)
CONFIG = {
    'schema': 'v7-own-A-pairwise-localization-selection-repair-v1',
    'ranker': {'hidden': 24, 'updates': 400, 'learning_rate': .01,
               'candidate_BCE_weight': 1., 'pairwise_weight': 1.,
               'exact_localization_weight': .5, 'clean_hard_negative_weight': 1.,
               'positive_candidate_weight': 4., 'pairwise_margin': .5,
               'exact_localization_margin': .25, 'hard_negatives_per_anchor': 4,
               'hard_clean_candidates_per_answer': 8, 'L2': .001},
    'gate': {'updates': 400, 'learning_rate': .01, 'L2': .01,
             'objective': 'answer-balanced binary cross entropy',
             'features': 'candidate-feature mean/max/min/std plus log candidate count and log answer length',
             'fitted_ranker_output_used_as_gate_training_feature': False},
    'optimizer': {'name': 'Adam', 'betas': [.9, .999], 'epsilon': 1e-8, 'weight_decay': 0.},
    'seed': 20261203, 'dtype': 'CPU-float64', 'early_stopping': False,
    'candidate_universe_changed': False, 'gold_coordinates_normalized': False,
    'feature_standardization': 'own-A pair-balanced mean and standard deviation; zero variance scale=1',
    'hard_mining': 'highest current logit; original candidate index tie break; own answer only',
    'positive_anchor': 'one highest-IoU original candidate per supplied own-A gold span; original index tie break',
    'unrepresentable_gold': 'retain row and all candidates; no invented positive anchor',
    'initial_risk': 'half original lexical logit plus half original DL-mean logit',
    'completed_encoder_lexical_IDF_teacher_or_GBM_fits_replayed': False,
}
GATE_THRESHOLDS = (None, .1, .2, .3, .4, .5, .6, .7, .8, .9)
SOURCES = ('pairwise-localization', 'frozen-plus-clean-gate', 'pairwise-plus-clean-gate')


def design(rows, records):
    """Rebuild input features and own-A targets from complete excluded records."""
    import numpy as np
    from spanver.v7_system_fusion import indexed_records
    from spanver.evaluate import iou
    if not rows or len({r['pair_id'] for r in rows}) != len(rows) or any(r.get('split') != 'train' for r in rows):
        raise ValueError('unique nonempty own-A TRAIN population required')
    index = indexed_records(records)
    if set(index) != {r['pair_id'] for r in rows}:
        raise ValueError('all and only own-A excluded inner emissions required')
    vectors, labels, weights, coords, offsets, qualities, exact, anchors = [], [], [], [], [0], [], [], []
    for row in rows:
        pid = row['pair_id']; record = index[pid]; lexical = record['native_lexical'][pid]
        x = native.candidate_features(row, record['scores']['encoder'][pid], lexical, include_DL=True)
        q = np.asarray([[iou(a,b,s['start'],s['end']) for s in row['spans']] for a,b in lexical['coordinates']], dtype=np.float64).reshape(len(x),len(row['spans']))
        best = q.max(axis=1) if row['spans'] else np.zeros(len(x))
        y = (best >= .5).astype(np.int64); w = np.where(y,4.,1.); w /= w.sum()
        local = []
        for j in range(q.shape[1]):
            winner = int(q[:,j].argmax())
            if q[winner,j] >= .5:
                # Negatives exclude ANY candidate that can match another gold span.
                negative = np.where(best < .5)[0].tolist()
                competitors = [k for k in range(len(x)) if k != winner and q[k,j] < q[winner,j]
                               and (best[k] < .5 or int(q[k].argmax()) == j)]
                local.append({'gold_index': j, 'candidate_index': winner,
                              'exact': bool(q[winner,j] == 1.), 'negative_indices': negative,
                              'localization_indices': competitors if q[winner,j] == 1. else []})
        anchors.append(local); qualities.extend(best.tolist()); exact.extend((best == 1.).tolist())
        vectors.append(x); labels.append(y); weights.append(w); coords.extend(lexical['coordinates']); offsets.append(offsets[-1]+len(x))
    matrix = {'vectors':np.concatenate(vectors),'labels':np.concatenate(labels),'weights':np.concatenate(weights),
              'coordinates':np.asarray(coords,dtype=np.int64),'pair_offsets':np.asarray(offsets,dtype=np.int64),
              'qualities':np.asarray(qualities),'exact':np.asarray(exact,dtype=np.int64),
              'answer_labels':np.asarray([int(bool(r['spans'])) for r in rows],dtype=np.int64),
              'answer_lengths':np.asarray([len(r['model_output']) for r in rows],dtype=np.int64)}
    return matrix, anchors


def prediction_design(rows, encoder, lexical):
    import numpy as np
    ids = {r['pair_id'] for r in rows}
    if len(ids) != len(rows) or set(encoder) != ids or set(lexical) != ids:
        raise ValueError('complete unique original excluded C/T emissions required')
    xs, offsets, coords = [], [0], []
    for row in rows:
        pid=row['pair_id']; x=native.candidate_features(row,encoder[pid],lexical[pid],include_DL=True)
        xs.append(x); coords.extend(lexical[pid]['coordinates']); offsets.append(offsets[-1]+len(x))
    return {'vectors':np.concatenate(xs),'pair_offsets':np.asarray(offsets,dtype=np.int64),
            'coordinates':np.asarray(coords,dtype=np.int64),
            'answer_lengths':np.asarray([len(r['model_output']) for r in rows],dtype=np.int64)}


def standardize(x, weights=None):
    import numpy as np
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=2 or not np.isfinite(x).all() or not len(x):raise ValueError('finite nonempty feature matrix required')
    w=np.ones(len(x)) if weights is None else np.asarray(weights,dtype=np.float64)
    if w.shape!=(len(x),) or not np.isfinite(w).all() or (w<=0).any():raise ValueError('positive aligned own-A feature weights required')
    w=w/w.sum()
    mean=(x*w[:,None]).sum(axis=0); scale=np.sqrt(((x-mean)**2*w[:,None]).sum(axis=0)); scale[scale<1e-12]=1.
    return (x-mean)/scale, {'mean':mean.tolist(),'scale':scale.tolist()}


def transformed(x, statistics):
    import numpy as np
    mean,scale=np.asarray(statistics['mean']),np.asarray(statistics['scale']);x=np.asarray(x,dtype=np.float64)
    if x.ndim!=2 or x.shape[1:]!=mean.shape or scale.shape!=mean.shape or not np.isfinite(x).all() or not np.isfinite(mean).all() or not np.isfinite(scale).all() or (scale<=0).any():
        raise ValueError('same finite own-A feature statistics required')
    return (x-mean)/scale


def initial_logits(x):
    import numpy as np
    p=np.clip(np.asarray(x)[:,FEATURES.index('DL_mean')],1e-12,1-1e-12)
    return .5*(np.asarray(x)[:,FEATURES.index('lexical_logit')]+np.log(p)-np.log1p(-p))


def gate_features(matrix):
    import numpy as np
    x,offsets=np.asarray(matrix['vectors']),np.asarray(matrix['pair_offsets'])
    if offsets[0]!=0 or offsets[-1]!=len(x) or (np.diff(offsets)<=0).any():raise ValueError('all answer candidate groups required')
    return np.asarray([np.r_[x[a:b].mean(axis=0),x[a:b].max(axis=0),x[a:b].min(axis=0),x[a:b].std(axis=0),
                              math.log1p(b-a),math.log1p(matrix['answer_lengths'][i])]
                       for i,(a,b) in enumerate(zip(offsets,offsets[1:]))],dtype=np.float64)


def mined_pairs(logits, matrix, anchors, config=CONFIG):
    """Discrete deterministic mining is detached; gradients act on chosen scores."""
    import numpy as np
    z=np.asarray(logits,dtype=np.float64); pairs=[]; localization=[];clean=[]
    offsets=matrix['pair_offsets'];k=config['ranker']['hard_negatives_per_anchor']
    for i,(a,b) in enumerate(zip(offsets,offsets[1:])):
        local=z[a:b]
        top=lambda indices,n: sorted(indices,key=lambda j:(-local[j],j))[:n]
        for anchor in anchors[i]:
            p=int(a)+anchor['candidate_index']
            neg=top(anchor['negative_indices'],k)
            pairs.extend((p,int(a)+j,1/len(neg)/max(1,len(anchors[i]))) for j in neg)
            competitors=top(anchor['localization_indices'],k)
            localization.extend((p,int(a)+j,1/len(competitors)/max(1,len(anchors[i]))) for j in competitors)
        if not matrix['answer_labels'][i]:
            hard=top(range(int(b-a)),config['ranker']['hard_clean_candidates_per_answer'])
            clean.extend((int(a)+j,1/len(hard)) for j in hard)
    return pairs,localization,clean


def rank_loss(logits, matrix, anchors, *, config=CONFIG):
    import torch
    import torch.nn.functional as F
    n=len(matrix['answer_labels']);dtype=logits.dtype;device=logits.device
    labels=torch.as_tensor(matrix['labels'],dtype=dtype,device=device);weights=torch.as_tensor(matrix['weights'],dtype=dtype,device=device)
    candidate=(F.binary_cross_entropy_with_logits(logits,labels,reduction='none')*weights).sum()/n
    pairs,localization,clean=mined_pairs(logits.detach().cpu().numpy(),matrix,anchors,config)
    def pair_term(values,margin):
        if not values:return logits.sum()*0
        p,q,w=zip(*values)
        return (F.softplus(margin-(logits[list(p)]-logits[list(q)]))*torch.as_tensor(w,dtype=dtype,device=device)).sum()/n
    pairwise=pair_term(pairs,config['ranker']['pairwise_margin'])
    local=pair_term(localization,config['ranker']['exact_localization_margin'])
    hard=logits.sum()*0
    if clean:
        indices,w=zip(*clean);hard=(F.softplus(logits[list(indices)])*torch.as_tensor(w,dtype=dtype,device=device)).sum()/n
    c=config['ranker'];total=c['candidate_BCE_weight']*candidate+c['pairwise_weight']*pairwise+c['exact_localization_weight']*local+c['clean_hard_negative_weight']*hard
    return total, {'candidate_BCE':float(candidate.detach()),'pairwise':float(pairwise.detach()),
                   'exact_localization':float(local.detach()),'clean_hard_negative':float(hard.detach()),
                   'actual_mined_pairwise_comparisons':len(pairs),'actual_mined_localization_comparisons':len(localization),
                   'actual_mined_clean_candidates':len(clean)}


def make_model(kind, n_features, config=CONFIG):
    import torch
    from torch import nn
    if kind=='ranker':
        model=nn.Sequential(nn.Linear(n_features,config['ranker']['hidden']),nn.Tanh(),nn.Linear(config['ranker']['hidden'],1)).double()
        nn.init.zeros_(model[2].weight);nn.init.zeros_(model[2].bias)
    elif kind=='gate':
        model=nn.Linear(n_features,1).double();nn.init.zeros_(model.weight);nn.init.zeros_(model.bias)
    else:raise ValueError('only new ranker and answer gate fits are authorized')
    return model


def export_model(model, kind, statistics, *, config=CONFIG):
    return {'schema':'v7-selection-repair-portable-head-v1','kind':kind,'features':list(FEATURES),
            'configuration_sha256':digest(config),'standardization':deepcopy(statistics),
            'state':{k:v.detach().cpu().tolist() for k,v in model.state_dict().items()}}


def probabilities(matrix, head, *, config=CONFIG):
    import numpy as np
    if head['schema']!='v7-selection-repair-portable-head-v1' or head['kind'] not in ('ranker','gate') or head['features']!=list(FEATURES) or head['configuration_sha256']!=digest(config):
        raise ValueError('same fixed portable selection head required')
    x=matrix['vectors'] if head['kind']=='ranker' else gate_features(matrix)
    x=transformed(x,head['standardization']);s={k:np.asarray(v,dtype=np.float64) for k,v in head['state'].items()}
    if any(not np.isfinite(v).all() for v in s.values()):raise ValueError('finite actual fitted head weights required')
    if head['kind']=='ranker':
        if set(s)!={'0.weight','0.bias','2.weight','2.bias'}:raise ValueError('complete two-layer ranker state required')
        z=(np.tanh(x@s['0.weight'].T+s['0.bias'])@s['2.weight'].T+s['2.bias']).reshape(-1)+initial_logits(matrix['vectors'])
    else:
        if set(s)!={'weight','bias'}:raise ValueError('complete answer gate state required')
        z=(x@s['weight'].T+s['bias']).reshape(-1)
    if not np.isfinite(z).all():raise ValueError('finite head logits required')
    return np.exp(-np.logaddexp(0.,-z))


def scored(rows,matrix,ranker,gate):
    p,g=probabilities(matrix,ranker),probabilities(matrix,gate);offsets=matrix['pair_offsets']
    return ({row['pair_id']:{'coordinates':matrix['coordinates'][a:b].tolist(),'probabilities':p[a:b].tolist()}
             for row,a,b in zip(rows,offsets,offsets[1:])}, {row['pair_id']:float(value) for row,value in zip(rows,g)})


def decode(answer, scored, gate_probability, policy):
    threshold=policy.get('gate_threshold')
    if threshold is not None:
        if (type(threshold) not in (int,float) or threshold not in GATE_THRESHOLDS
                or type(gate_probability) not in (int,float) or not math.isfinite(gate_probability) or not 0<=gate_probability<=1):
            raise ValueError('fixed own-C gate threshold and finite excluded answer score required')
        if gate_probability<threshold:return []
    return native.decode_policy(answer,scored,policy)
