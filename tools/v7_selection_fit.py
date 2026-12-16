# SPDX-License-Identifier: MIT
"""Small new selection-head fits, with durable per-update crash checkpoints.

No encoder, tokenizer, legacy fit/checkpoint reader or corpus loader. Completed
heads are never fitted again. Every atomic update packet contains the exact
optimizer, tensor state, cursor and chained journal event. A partial packet is
not a completed update; adopting committed packets is explicitly journalled.
"""
import hashlib
import os
from pathlib import Path
import shutil

from spanver import v7_selection_repair as repair
from spanver.v7_inputs import canonical,digest
from tools.protocol_common import write_json,sha256,_append_access_record


def tensor_digest(state):
    import torch
    h=hashlib.sha256()
    for key,value in sorted(state.items()):
        if not isinstance(value,torch.Tensor):raise ValueError('tensor model state required')
        value=value.detach().cpu().contiguous()
        h.update(canonical([key,str(value.dtype),list(value.shape)]));h.update(value.numpy().tobytes())
    return h.hexdigest()


def _sync(directory):
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def audit(directory, *, binding=None, require_complete=True):
    import torch
    from tools.v7_legal_prepare import read,regular
    directory=Path(directory);report=read(directory/'fit.json')
    if binding is not None and report['binding']!=binding:raise ValueError('exact own-A/new-head binding required')
    if sha256(regular(directory/'head.json'))!=report['head_file_sha256']:raise ValueError('actual portable head file differs from committed fit')
    identity={k:report[k] for k in ('kind','configuration_sha256','initial_tensor_sha256')}
    events=[];previous=None
    dirs=sorted((directory/'updates').glob('[0-9]*'))
    for update,path in enumerate(dirs,1):
        if path.name!=f'{update:06d}':raise ValueError('all contiguous actual update commits required')
        commit=read(path/'COMMITTED.json');event=read(path/'event.json')
        if (commit['state_sha256']!=sha256(regular(path/'state.pt')) or commit['event_sha256']!=sha256(regular(path/'event.json'))
                or event['binding_sha256']!=digest(report['binding']) or event['update']!=update
                or any(event.get(k)!=v for k,v in identity.items())
                or event['parent_event_sha256']!=previous):raise ValueError('unaltered state/event/optimizer commit chain required')
        previous=digest(event);events.append(event)
    if not events or report['actual_updates']!=len(events) or report['last_event_sha256']!=previous:
        raise ValueError('real update packets, not scheduled update counters, required')
    state=torch.load(directory/'updates'/f'{len(events):06d}'/'state.pt',map_location='cpu',weights_only=True)
    if (state['cursor']!=len(events) or state['binding']!=report['binding'] or not state['optimizer']['state']
            or any(state.get(k)!=v for k,v in identity.items())
            or any(not torch.isfinite(v).all() for v in state['model'].values())
            or tensor_digest(state['model'])!=report['final_tensor_sha256'] or events[-1]['model_tensor_sha256']!=report['final_tensor_sha256']):
        raise ValueError('actual final parameters/Adam state must match raw fit journal')
    head=read(directory/'head.json')
    if (head['kind']!=report['kind'] or head['configuration_sha256']!=report['configuration_sha256']
            or head['standardization']!=state['statistics'] or head['features']!=list(repair.FEATURES)
            or head['state']!={k:v.tolist() for k,v in state['model'].items()}):
        raise ValueError('portable head must be the actual committed tensors and own-A statistics')
    if require_complete and (not report['complete_schedule'] or len(events)!=report['scheduled_updates']):
        raise ValueError('complete scheduled new-head fit required')
    return report,events


def fit(matrix,anchors,kind,directory,*,binding,outer=0,config=repair.CONFIG,stop_after=None):
    import numpy as np
    import torch
    import torch.nn.functional as F
    from tools.v7_legal_prepare import read
    if kind not in ('ranker','gate') or any(binding.get(k) is not False for k in ('C_or_T_used_for_fit','encoder_updated')):
        raise ValueError('explicit own-A-only new head scope required')
    if config['early_stopping'] is not False or stop_after is not None and (type(stop_after) is not int or stop_after<1):
        raise ValueError('fixed schedule; partial stop only for authored crash fixtures')
    directory=Path(directory)
    if (directory/'fit.json').is_file() and read(directory/'fit.json')['complete_schedule']:
        raise ValueError('completed new head exists; adopt it without another fit')
    directory.mkdir(parents=True,exist_ok=True)
    if directory.is_symlink() or any(p.is_symlink() for p in directory.parents):raise ValueError('regular fresh head output required')
    x=matrix['vectors'] if kind=='ranker' else repair.gate_features(matrix)
    z,statistics=repair.standardize(x,matrix['weights'] if kind=='ranker' else None)
    torch.manual_seed(config['seed']+outer+(1000 if kind=='gate' else 0))
    model=repair.make_model(kind,z.shape[1],config)
    initial=tensor_digest(model.state_dict());x_t=torch.as_tensor(z,dtype=torch.float64)
    identity={'kind':kind,'configuration_sha256':digest(config),'initial_tensor_sha256':initial}
    base=torch.as_tensor(repair.initial_logits(matrix['vectors']),dtype=torch.float64) if kind=='ranker' else None
    opt=config['optimizer'];spec=config[kind]
    optimizer=torch.optim.Adam(model.parameters(),lr=spec['learning_rate'],betas=tuple(opt['betas']),eps=opt['epsilon'],weight_decay=opt['weight_decay'])
    y=torch.as_tensor(matrix['answer_labels'],dtype=torch.float64)
    if kind=='gate' and set(y.tolist())!={0.,1.}:raise ValueError('both actual own-A answer classes required')
    gate_weights=None if kind=='ranker' else torch.where(y>0,.5/(y>0).sum(),.5/(y==0).sum())
    updates=directory/'updates';updates.mkdir(exist_ok=True);cursor=0;previous=None
    for path in sorted(updates.glob('[0-9]*')):
        if path.name!=f'{cursor+1:06d}':raise ValueError('missing prefix is not permission to restart a fit')
        commit=read(path/'COMMITTED.json');event=read(path/'event.json')
        if (sha256(path/'state.pt')!=commit['state_sha256'] or sha256(path/'event.json')!=commit['event_sha256']
                or event['parent_event_sha256']!=previous or event['binding_sha256']!=digest(binding)
                or event['update']!=cursor+1 or any(event.get(k)!=v for k,v in identity.items())):
            raise ValueError('same actual committed head prefix/configuration/seed required for crash recovery')
        cursor+=1;previous=digest(event)
    if cursor:
        state=torch.load(updates/f'{cursor:06d}'/'state.pt',map_location='cpu',weights_only=True)
        if (state['binding']!=binding or state['cursor']!=cursor or state['statistics']!=statistics
                or any(state.get(k)!=v for k,v in identity.items())
                or tensor_digest(state['model'])!=event['model_tensor_sha256']):
            raise ValueError('same original own-A statistics/configuration/seed and unfinished fit only')
        model.load_state_dict(state['model'],strict=True);optimizer.load_state_dict(state['optimizer']);torch.set_rng_state(state['rng'])
        _append_access_record(directory/'recovery.jsonl',{'phase':'adopt_exact_committed_new_head_prefix_no_completed_step_replay',
            'cursor':cursor,'event_sha256':previous,'state_sha256':sha256(updates/f'{cursor:06d}'/'state.pt'),'new_optimizer':False})
    elif any(updates.iterdir()):
        _append_access_record(directory/'recovery.jsonl',{'phase':'unfinished_noncommitted_packet_NOT_completed_fit','actual_committed_updates':0})
    scheduled=spec['updates'];limit=scheduled if stop_after is None else min(scheduled,cursor+stop_after)
    if cursor>scheduled:raise ValueError('committed cursor exceeds the registered new-head schedule')
    if cursor==scheduled:
        _append_access_record(directory/'recovery.jsonl',{'phase':'finalize_existing_complete_commit_packets_without_optimizer_step','cursor':cursor,'completed_step_replayed':False})
    for update in range(cursor+1,limit+1):
        optimizer.zero_grad(set_to_none=True);logits=model(x_t).reshape(-1)
        if kind=='ranker':loss,terms=repair.rank_loss(logits+base,matrix,anchors,config=config)
        else:
            loss=(F.binary_cross_entropy_with_logits(logits,y,reduction='none')*gate_weights).sum()
            terms={'answer_BCE':float(loss.detach()),'positive_answers':int(y.sum()),'clean_answers':int((y==0).sum())}
        penalty=spec['L2']*sum((p*p).sum() for p in model.parameters())
        total=loss+penalty
        if not torch.isfinite(total):raise ValueError('nonfinite new-head objective; no favorable reset')
        total.backward()
        if any(p.grad is None or not torch.isfinite(p.grad).all() for p in model.parameters()):raise ValueError('finite actual head gradients required')
        norm=float(torch.sqrt(sum((p.grad*p.grad).sum() for p in model.parameters())))
        optimizer.step()
        event={'schema':'v7-selection-head-actual-Adam-commit-v1',**identity,'binding_sha256':digest(binding),'update':update,
               'parent_event_sha256':previous,'objective':float(total.detach()),'L2_penalty':float(penalty.detach()),
               'gradient_norm':norm,'terms':terms,'model_tensor_sha256':tensor_digest(model.state_dict())}
        temp=updates/f'.pending-{update:06d}'
        if temp.exists():
            _append_access_record(directory/'recovery.jsonl',{'phase':'replace_uncommitted_partial_packet','update':update,'completed_step_replayed':False})
            shutil.rmtree(temp)
        temp.mkdir()
        with (temp/'state.pt').open('xb') as h:
            torch.save({'model':model.state_dict(),'optimizer':optimizer.state_dict(),'rng':torch.get_rng_state(),
                        'cursor':update,'binding':binding,'statistics':statistics,**identity},h);h.flush();os.fsync(h.fileno())
        write_json(temp/'event.json',event)
        write_json(temp/'COMMITTED.json',{'state_sha256':sha256(temp/'state.pt'),'event_sha256':sha256(temp/'event.json')})
        for file in ('event.json','COMMITTED.json'):
            with (temp/file).open('rb') as h:os.fsync(h.fileno())
        _sync(temp);os.replace(temp,updates/f'{update:06d}');_sync(updates)
        previous=digest(event)
    head=repair.export_model(model,kind,statistics,config=config)
    with torch.inference_mode():
        z=model(x_t).reshape(-1)+(base if base is not None else 0)
        exact=torch.sigmoid(z).numpy()
    if not np.allclose(exact,repair.probabilities(matrix,head,config=config),rtol=0,atol=1e-12):raise ValueError('actual fitted/portable scorer parity failed')
    write_json(directory/'head.json',head)
    report={'schema':'v7-selection-head-actual-fit-v1','kind':kind,'binding':binding,'scheduled_updates':scheduled,
            'actual_updates':limit,'complete_schedule':limit==scheduled,'initial_tensor_sha256':initial,
            'final_tensor_sha256':tensor_digest(model.state_dict()),'last_event_sha256':previous,
            'configuration_sha256':digest(config),'head_file_sha256':sha256(directory/'head.json'),
            'positive_anchors':sum(len(a) for a in anchors) if kind=='ranker' else None,
            'exact_anchors':sum(a['exact'] for row in anchors for a in row) if kind=='ranker' else None,
            'all_supplied_own_A_rows_retained':len(matrix['answer_labels']),'portable_score_parity_max_abs':float(np.max(np.abs(exact-repair.probabilities(matrix,head,config=config)))),
            'new_encoder_lexical_IDF_teacher_or_old_meta_fits':0,'C_or_T_used_for_fit':False}
    write_json(directory/'fit.json',report);audit(directory,binding=binding,require_complete=limit==scheduled)
    return head,report


def p5_twohead_fit(matrix, *, outer):
    """P5 preregistered own-A pair-normalized binary + best-IoU MLP.

    NumPy float64 Adam, one fixed seed/schedule. No data IO or policy selection.
    """
    import numpy as np
    x=np.asarray(matrix['vectors'],dtype=np.float64)
    y=np.asarray(matrix['labels'],dtype=np.float64)
    q=np.asarray(matrix['qualities'],dtype=np.float64)
    weights=np.asarray(matrix['weights'],dtype=np.float64)
    offsets=np.asarray(matrix['pair_offsets'],dtype=np.int64)
    if (x.ndim != 2 or x.shape[1] != 16 or any(v.shape != (len(x),) for v in (y,q,weights))
            or len(offsets)<2 or offsets[0]!=0 or offsets[-1]!=len(x)
            or (np.diff(offsets)<=0).any() or not np.isfinite(x).all()
            or not np.isfinite(q).all() or (q<0).any() or (q>1).any()
            or not np.array_equal(y,(q>=.5).astype(float)) or (weights<=0).any()
            or not np.allclose(np.add.reduceat(weights,offsets[:-1]),1.,rtol=0,atol=1e-12)
            or type(outer) is not int or outer not in range(5)):
        raise ValueError('P5 requires exact aligned pair-normalized own-A matrix')
    z,stats=repair.standardize(x,weights)
    rng=np.random.RandomState(20261203+outer)
    p=[rng.uniform(-.25,.25,(16,24)),np.zeros(24),
       rng.uniform(-1/np.sqrt(24),1/np.sqrt(24),(24,2)),np.zeros(2)]
    m=[np.zeros_like(v) for v in p];v=[np.zeros_like(v) for v in p]
    n=len(offsets)-1; w=weights/n
    for step in range(1,401):
        hidden=np.tanh(z@p[0]+p[1]); logits=hidden@p[2]+p[3]
        probability=np.exp(-np.logaddexp(0.,-logits))
        grad=np.empty_like(probability)
        grad[:,0]=w*(probability[:,0]-y)
        grad[:,1]=w*2*(probability[:,1]-q)*probability[:,1]*(1-probability[:,1])
        dh=(grad@p[2].T)*(1-hidden*hidden)
        grads=[z.T@dh,dh.sum(axis=0),hidden.T@grad,grad.sum(axis=0)]
        if any(not np.isfinite(g).all() for g in grads):raise ValueError('P5 nonfinite gradient')
        for i,g in enumerate(grads):
            m[i]=.9*m[i]+.1*g;v[i]=.999*v[i]+.001*g*g
            p[i]-=.01*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
    return {'schema':'p5-twohead-own-A-v1','outer':outer,'updates':400,
            'statistics':stats,'parameters':[v.tolist() for v in p],
            'pair_count':n,'candidate_count':len(x),'C_T_used_for_fit':False}


def p5_twohead_score(vectors, head):
    """Apply only the registered binary head; quality output is not used."""
    import numpy as np
    if head.get('schema')!='p5-twohead-own-A-v1' or head.get('updates')!=400:
        raise ValueError('complete P5 head required')
    z=repair.transformed(np.asarray(vectors,dtype=np.float64),head['statistics'])
    p=[np.asarray(v,dtype=np.float64) for v in head['parameters']]
    if [v.shape for v in p] != [(16,24),(24,),(24,2),(2,)]:
        raise ValueError('P5 architecture differs')
    logit=(np.tanh(z@p[0]+p[1])@p[2]+p[3])[:,0]
    result=np.exp(-np.logaddexp(0.,-logit))
    if not np.isfinite(result).all():raise ValueError('P5 nonfinite score')
    return result
