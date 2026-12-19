# SPDX-License-Identifier: MIT
"""C-only selector using frozen native grids and an explicit answer-gate axis.

Raw ungated per-policy/per-pair seven-count matrices and answer gate masks are
retained. Multiplication by a mask represents WHOLE-ANSWER abstention, never
candidate dropping or a changed evaluator. No T/A rows enter this function.
"""
from pathlib import Path

from spanver import v7_selection_repair as repair
from spanver.v7_budget_selection import expand_specs,select_policy
from spanver.v7_inputs import digest
from tools.protocol_common import sha256,write_json


def specs():
    return expand_specs({source+'__'+objective:{'source':source,'geometry':'native','objective':objective,
        'category':'targeted-own-A-selection-repair','decoder_family':'no_unit_merge',
        'eligible_for_final_ensemble':objective=='fpr_budget'}
        for source in repair.SOURCES for objective in ('fpr_budget','max_span_f1')})


def expanded(base, counts, empty, gate, *, gated):
    import numpy as np
    counts,empty,gate=np.asarray(counts),np.asarray(empty),np.asarray(gate)
    if counts.shape!=(len(base),len(gate),7) or empty.shape!=(len(gate),7) or not np.isfinite(gate).all() or ((gate<0)|(gate>1)).any():
        raise ValueError('complete original C matrix, empty counts and excluded answer scores required')
    thresholds=repair.GATE_THRESHOLDS if gated else (None,)
    masks=np.asarray([np.ones(len(gate),dtype=bool) if t is None else gate>=t for t in thresholds])
    candidates=[{**p,'gate_threshold':t} for t in thresholds for p in base]
    totals=np.concatenate([(np.where(mask[None,:,None],counts,empty[None,:,:])).sum(axis=1) for mask in masks])
    return candidates,totals,masks


def calibrate(rows,scores,gate,chain,directory):
    import numpy as np
    from tools.v7_wave2 import native_choose
    from tools.v7_wave3_budget40 import cached_grid
    from tools.v7_diagnostics import fast_counts
    from spanver.v7_candidate_stacking import CONFIGS
    ids=[r['pair_id'] for r in rows]
    if ids!=chain['C_calibration_ids'] or len(set(ids))!=len(ids) or set(scores)!={'ranker','frozen'} or any(not set(ids)<=set(v) for v in scores.values()) or not set(ids)<=set(gate):
        raise ValueError('exact complete original own-C ONLY policy selection required')
    directory=Path(directory);empty=np.asarray([fast_counts(r,[]) for r in rows],dtype=np.int64)
    gate_values=np.asarray([gate[pid] for pid in ids]);write_json(directory/'C-row-order.json',ids)
    np.savez_compressed(directory/'C-answer-gate-and-empty-counts.npz',gate=gate_values,empty=empty)
    receipts={};policies={};descriptions=specs()
    grids={}
    for key in ('ranker','frozen'):
        # Historical .35 return value is deliberately ignored: the unchanged
        # helper materializes the complete fixed grid, not a new default.
        native_choose(rows,scores[key],directory/'calibration'/key,configs=CONFIGS)
        base,_,order,hashes=cached_grid(directory,key,'native')
        if order!=ids:raise ValueError('exact saved original C order required')
        with np.load(directory/'calibration'/key/'C-counts.npz',allow_pickle=False) as data:counts=data['counts']
        for source in repair.SOURCES:
            if (source=='frozen-plus-clean-gate')!=(key=='frozen'):continue
            candidates,totals,masks=expanded(base,counts,empty,gate_values,gated=source!='pairwise-localization')
            _save(directory/source,totals,masks)
            write_json(directory/source/'C-grid.json',candidates)
            grids[source]=(candidates,totals)
            receipts[source]={'base_grid_hashes':hashes,'base_source':key,'expanded_grid_sha256':digest(candidates),
                'expanded_totals_file_sha256':sha256(directory/source/'C-expanded-totals-and-masks.npz'),
                'factorization':'base counts or whole-answer empty counts according to the retained gate masks',
                'grid_size':len(candidates),'answer_gate_thresholds':list(repair.GATE_THRESHOLDS) if source!='pairwise-localization' else [None]}
    for arm,spec in descriptions.items():
        policies[arm]=select_policy(*grids[spec['source']],geometry='native',family='no_unit_merge',budget=spec['calibration_budget'])
        # Independently check chosen factorized totals against real frozen
        # matcher/decoder output, not just a numerical matrix identity.
        policy=policies[arm];key='frozen' if spec['source']=='frozen-plus-clean-gate' else 'ranker'
        actual=np.asarray([fast_counts(row,repair.decode(row['model_output'],scores[key][row['pair_id']],gate[row['pair_id']],policy)) for row in rows]).sum(axis=0)
        if not np.array_equal(actual,grids[spec['source']][1][policy['grid_index']]):raise ValueError('gate factorization/frozen evaluator parity failed')
    write_json(directory/'C-selected-policies.json',policies)
    write_json(directory/'C-grid-bindings.json',receipts)
    return descriptions,policies,receipts


def _save(directory,totals,masks):
    import numpy as np
    directory.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(directory/'C-expanded-totals-and-masks.npz',totals=totals,masks=masks)


def predict(rows,scores,gate,policies,descriptions):
    return {arm:{r['pair_id']:repair.decode(r['model_output'],scores['frozen' if descriptions[arm]['source']=='frozen-plus-clean-gate' else 'ranker'][r['pair_id']],gate[r['pair_id']],policy)
                 for r in rows} for arm,policy in policies.items()}


def audit(rows,scores,gate,chain,directory,policies,receipts):
    """Rebuild every saved C count/mask/choice without another fit or policy use.

    The authoritative policies must be the ones already saved in the fold.
    This audit has no write side effects and cannot choose a T fallback.
    """
    import numpy as np
    from tools import v7_learning as l,v7_legal_prepare as reader
    from tools.v7_wave3_budget40 import cached_grid
    from tools.v7_diagnostics import fast_counts
    from spanver.v7_candidate_stacking import CONFIGS,policy_candidates,decode_policy
    directory=Path(directory);ids=[r['pair_id'] for r in rows]
    if (ids!=chain['C_calibration_ids'] or reader.read(directory/'C-row-order.json')!=ids
            or reader.read(directory/'C-selected-policies.json')!=policies
            or reader.read(directory/'C-grid-bindings.json')!=receipts
            or set(policies)!=set(specs()) or set(scores)!={'ranker','frozen'}):
        raise ValueError('exact original saved own-C order/policies/source scope required')
    empty=np.asarray([fast_counts(row,[]) for row in rows],dtype=np.int64)
    gate_values=np.asarray([gate[pid] for pid in ids])
    with np.load(directory/'C-answer-gate-and-empty-counts.npz',allow_pickle=False) as packet:
        if set(packet.files)!={'gate','empty'} or not np.array_equal(packet['gate'],gate_values) or not np.array_equal(packet['empty'],empty):
            raise ValueError('saved C gate scores and whole-answer empty counts differ')
    grids={};audited_counts=0
    for key in ('ranker','frozen'):
        base,_,order,hashes=cached_grid(directory,key,'native')
        if order!=ids or base!=policy_candidates(l.THRESHOLDS,configs=CONFIGS):raise ValueError('fixed complete native C grid required')
        with np.load(directory/'calibration'/key/'C-counts.npz',allow_pickle=False) as packet:
            if set(packet.files)!={'counts'} or packet['counts'].shape!=(len(base),len(rows),7):raise ValueError('all original raw C per-pair seven-counts required')
            counts=packet['counts']
        for j,row in enumerate(rows):
            cache={}
            for i,policy in enumerate(base):
                predicted=decode_policy(row['model_output'],scores[key][row['pair_id']],policy)
                identity=tuple((s['start'],s['end']) for s in predicted)
                if identity not in cache:cache[identity]=fast_counts(row,predicted)
                if not np.array_equal(counts[i,j],cache[identity]):raise ValueError('saved raw C count differs from actual frozen decoder/evaluator')
                audited_counts+=1
        for source in repair.SOURCES:
            if (source=='frozen-plus-clean-gate')!=(key=='frozen'):continue
            candidates,totals,masks=expanded(base,counts,empty,gate_values,gated=source!='pairwise-localization')
            receipt=receipts[source]
            if (reader.read(directory/source/'C-grid.json')!=candidates or receipt['base_grid_hashes']!=hashes
                    or receipt['base_source']!=key or receipt['expanded_grid_sha256']!=digest(candidates)
                    or receipt['expanded_totals_file_sha256']!=sha256(directory/source/'C-expanded-totals-and-masks.npz')
                    or receipt['grid_size']!=len(candidates)):
                raise ValueError('same fixed C grid/base matrices and expanded-mask file bindings required')
            with np.load(directory/source/'C-expanded-totals-and-masks.npz',allow_pickle=False) as packet:
                if set(packet.files)!={'totals','masks'} or not np.array_equal(packet['totals'],totals) or not np.array_equal(packet['masks'],masks):
                    raise ValueError('saved whole-answer gating count factorization differs')
            grids[source]=(candidates,totals)
    for arm,spec in specs().items():
        chosen=select_policy(*grids[spec['source']],geometry='native',family='no_unit_merge',budget=spec['calibration_budget'])
        if chosen!=policies[arm]:raise ValueError('actual saved policy must be exact own-C-only primary/sensitivity/diagnostic choice')
    return {'all_original_C_counts_reconstructed':True,'raw_policy_pair_seven_count_vectors_audited':audited_counts,
            'own_C_pair_count':len(rows),'expanded_whole_answer_masks_and_policy_choices_exact':True,
            'T_used_for_policy':False,'new_fits_or_policy_replacement':0}
