"""Proof-only V6 label QC. Pure helpers; corpus orchestration is manual CI.

Independent supplied text or an exactly regenerated controlled proposition is
required. Model disagreement is a review queue, NEVER evidence of label truth.
No corpus, predictions or model is opened on import.
"""
from collections import Counter
import copy
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def label_signature(row):
    return [(s['start'], s['end'], s.get('type'), s.get('text')) for s in row['spans']]


def minimal(span):
    return {k: span.get(k) for k in ('start', 'end', 'text', 'type')}


def repair_supplied(row):
    """No whole-document find, punctuation/word expansion, spelling or type guess.

    R1: independent annotation matches AT THE ORIGINAL START; its exact length
    proves the inclusive endpoint, not the semantic truth of the annotation.
    R2: trim only outer Unicode whitespace from an already exact nonempty span.
    R3: remove exactly identical typed spans, never clean/positive conflicts.
    Ambiguous overlaps/types/empty or unanchored strings are retained and logged.
    """
    own = copy.deepcopy(row)
    answer = own['model_output']
    if not isinstance(answer, str) or not isinstance(own.get('spans'), list):
        raise ValueError('explicit answer and span list required')
    if own.get('clean') is not (not own['spans']):
        raise ValueError('clean/positive conflict must not be silently repaired')
    edits, unresolved, seen, fixed = [], [], set(), []
    for i, span in enumerate(own['spans']):
        if not isinstance(span, dict): raise ValueError('span must be an object')
        before = minimal(span)
        start, end, text = span.get('start'), span.get('end'), span.get('text')
        reasons = []
        if type(start) is not int or type(end) is not int or not isinstance(text, str) or not text:
            unresolved.append({'pair_id': row['pair_id'], 'span_index': i,
                               'reason': 'missing_independent_text_or_invalid_offset_type', 'before': before})
            fixed.append(span)
            continue
        exact = 0 <= start <= end < len(answer) and answer[start:end+1] == text
        anchored_end = start + len(text) - 1
        if not exact and 0 <= start <= anchored_end < len(answer) and answer[start:anchored_end+1] == text:
            span['end'] = end = anchored_end
            exact = True
            reasons.append('R1_exact_independent_text_at_original_start')
        if not exact:
            unresolved.append({'pair_id': row['pair_id'], 'span_index': i,
                               'reason': 'unproven_text_offset_mismatch_UNCHANGED', 'before': before})
            fixed.append(span)
            continue
        if not text.strip():
            unresolved.append({'pair_id': row['pair_id'], 'span_index': i,
                               'reason': 'all_whitespace_target_UNCHANGED_not_clean', 'before': before})
        elif text != text.strip():
            left = len(text)-len(text.lstrip())
            right = len(text)-len(text.rstrip())
            span.update(start=start+left, end=end-right, text=text.strip())
            reasons.append('R2_outer_whitespace_only_exact_slice')
        key = tuple(span.get(k) for k in ('start', 'end', 'text', 'type'))
        if key in seen:
            reasons.append('R3_exact_typed_duplicate_removed')
            after = None
        else:
            seen.add(key)
            fixed.append(span)
            after = minimal(span)
        if reasons:
            edits.append({'pair_id': row['pair_id'], 'span_index': i, 'before': before,
                          'after': after, 'reason_codes': reasons,
                          'proof': 'exact supplied source string at unchanged start; only whitespace trim or exact typed duplicate',
                          'answer_sha256': hashlib.sha256(answer.encode()).hexdigest(),
                          'input_changed': False, 'human_semantics_certified': False})
    own['spans'] = fixed
    for i, a in enumerate(fixed):
        for b in fixed[:i]:
            if (type(a.get('start')) is int and type(a.get('end')) is int
                    and type(b.get('start')) is int and type(b.get('end')) is int
                    and max(a['start'], b['start']) <= min(a['end'], b['end'])):
                unresolved.append({'pair_id': row['pair_id'], 'reason': 'overlap_or_type_conflict_NOT_resolved_by_vote',
                                   'before': [minimal(b), minimal(a)]})
    if 'clean' in own: own['clean'] = not fixed
    return own, edits, unresolved


def controlled_world_truth(row):
    """Independent OFFSETS from uniquely aligned known false propositions.

    The existing world generator supplies facts, not its join_facts offsets.
    Full immutable document/answer reconstruction is checked first. This is
    restricted to authored closed worlds, NOT natural MT or a missing-word test.
    """
    from tools.synthetic_front_v6 import world, FAMILIES, SLOT, STYLES, SOURCE
    if row.get('source_dataset') != SOURCE:
        raise ValueError('only exact registered authored fact worlds have this oracle')
    code = row.get('synthetic_world_id')
    if not isinstance(code, str) or not code.isdigit(): raise ValueError('controlled world identity required')
    i = int(code)-10001
    if i < 0: raise ValueError('controlled world index invalid')
    domain, document, clean, easy, hard, expected_code = world(i)
    style = STYLES[(i//4) % len(STYLES)]
    regime = row.get('synthetic_regime')
    if regime not in {'clean', 'easy_single', 'near_boundary_single', 'multi_error'}:
        raise ValueError('unregistered controlled regime')
    if (code != expected_code or row.get('synthetic_domain') != domain or row.get('synthetic_style') != style
            or row['document_text'] != document or row.get('split') != 'train'
            or row['pair_id'] != f'v6syn-{code}-{regime}'):
        raise ValueError('controlled immutable input/provenance mismatch')
    facts = list(clean)
    kinds = [None]*len(clean)
    family = FAMILIES[(i//20) % len(FAMILIES)]
    changed = []
    if regime in {'easy_single', 'near_boundary_single'}:
        if regime == 'near_boundary_single': family = FAMILIES[((i//20)+1) % len(FAMILIES)]
        changed = [family]
    elif regime == 'multi_error':
        changed = [family, FAMILIES[(FAMILIES.index(family)+2) % 5]]
        if i % 3 == 0: changed.append(FAMILIES[(FAMILIES.index(family)+4) % 5])
    for kind in changed:
        facts[SLOT[kind]] = (easy if regime == 'easy_single' else hard)[kind]
        kinds[SLOT[kind]] = kind
    # A separate reconstruction and unique proposition alignment: never reuse
    # join_facts(), from_start_and_text() or the stored annotation coordinates.
    if style == 'paragraph': answer = ' '.join(facts)
    elif style == 'bullets': answer = '\n'.join('— '+x for x in facts)
    elif style == 'numbered': answer = '\n'.join(f'{j+1}) '+x for j,x in enumerate(facts))
    else: answer = ('Краткая справка.\n' if style == 'briefing' else 'Что установлено документом?\n')+'\n'.join(facts)
    if row['model_output'] != answer: raise ValueError('controlled answer is not the registered corruption')
    truth = []
    for fact, kind in zip(facts, kinds):
        if kind:
            if answer.count(fact) != 1: raise ValueError('generated proposition is not uniquely alignable')
            target = fact
            if kind == 'entity':
                # The generator originally marks TWO conjuncts although only
                # the first is changed. The second is verbatim supported by
                # the closed-world document. This is a template-bound proof,
                # not a heuristic that clips arbitrary natural sentences.
                marker = ', а проект '
                if fact.count(marker) != 1 or clean[1].count(marker) != 1:
                    raise ValueError('controlled entity conjunct grammar differs')
                target, unchanged = fact.split(marker)
                if unchanged != clean[1].split(marker)[1] or target == clean[1].split(marker)[0]:
                    raise ValueError('controlled second-conjunct support not proven')
            start = answer.index(fact)
            truth.append({'start': start, 'end': start+len(target)-1, 'text': target, 'type': kind})
    return truth


def repair_controlled(row):
    """R4 is limited to the exact registered closed fact-world inputs.

    R4b narrows ENTITY's first false conjunct, excluding the unchanged supported
    second conjunct. R4a recovers an otherwise corrupted intended label set from
    the formal world and unique statement alignment. It never edits source text
    or claims that donor-word-overlap heuristics prove natural-language falsity.
    """
    own = copy.deepcopy(row)
    after = controlled_world_truth(row)
    before = [minimal(s) for s in row['spans']]
    if before == after and row.get('clean') is (not after): return own, []
    reasons = []
    if any(s['type'] == 'entity' for s in after):
        reasons.append('R4b_controlled_entity_false_first_conjunct_only')
    if (len(before) != len(after) or row.get('clean') is not (not after)
            or any(b.get('type') != a['type'] or b.get('start') != a['start']
                   or (a['type'] != 'entity' and b != a) for b,a in zip(before,after))):
        reasons.append('R4a_registered_closed_world_label_reconstruction')
    if not reasons: reasons.append('R4a_registered_closed_world_label_reconstruction')
    own['spans'] = copy.deepcopy(after)
    own['clean'] = not after
    return own, [{'pair_id':row['pair_id'], 'before':before, 'after':after,
        'before_clean':row.get('clean'), 'after_clean':own['clean'], 'reason_codes':reasons,
        'proof':'exact registered world/input reconstruction; unique false-clause alignment; unchanged entity second conjunct matches document',
        'input_changed':False, 'natural_language_truth_beyond_closed_world_claimed':False}]


def review_disagreement(gold, predictions, expected_arms):
    """All registered OUTER OOF arms, never majority-vote automatic relabeling."""
    from spanver.evaluate import iou
    arms = tuple(expected_arms)
    ids = {p['pair_id'] for p in gold}
    if not arms or set(predictions) != set(arms) or len(arms) != len(set(arms)):
        raise ValueError('complete unique registered OOF arm set required')
    if any(set(predictions[a]) != ids for a in arms): raise ValueError('all OOF arms need the exact gold cohort')
    review = []
    for p in gold:
        pid = p['pair_id']
        lists = [predictions[a][pid] for a in arms]
        for spans in lists:
            for s in spans:
                if (type(s.get('start')) is not int or type(s.get('end')) is not int
                        or not 0 <= s['start'] <= s['end'] < len(p['model_output'])):
                    raise ValueError('invalid OOF span geometry')
        for j,g in enumerate(p['spans']):
            if all(not any(iou(g['start'],g['end'],s['start'],s['end']) >= .5 for s in spans) for spans in lists):
                review.append({'pair_id':pid,'kind':'all_arms_miss_existing_label','gold_span_index':j,
                               'span':minimal(g),'action':'review_candidate_only_NO_label_change'})
        if not p['spans'] and all(spans for spans in lists):
            review.append({'pair_id':pid,'kind':'all_arms_flag_a_clean_pair','action':'review_candidate_only_NO_label_change'})
        common = set.intersection(*({(s['start'],s['end']) for s in spans} for spans in lists))
        for a,b in sorted(common):
            if not any(iou(a,b,g['start'],g['end']) >= .5 for g in p['spans']):
                review.append({'pair_id':pid,'kind':'all_arms_same_unmatched_interval','start':a,'end':b,
                               'action':'review_candidate_only_NO_label_change'})
    return {'schema':'v6-all-arm-OOF-disagreement-review-queue-v1','arms':list(arms),
            'pairs':len(gold),'candidate_counts':dict(Counter(r['kind'] for r in review)), 'records':review,
            'labels_changed':0,'model_consensus_is_truth':False,'independent_model_votes_claimed':False,
            'human_error_or_noise_rate_identifiable':False,
            'warning':'Correlated model failures may reflect shared bias or ambiguous labels. Consensus alone never proves a correction.'}
