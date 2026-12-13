# SPDX-License-Identifier: MIT
"""Explicit input-only quarantine; NEVER relax the frozen tokenizer coverage.

The sole class is a nonspace source character absent from an otherwise valid
native fast-pair offset map. Keep original bytes, parent rows and every exclusion
reason. Do not catch invalid templates, offsets, empty streams or other errors.
No corpus IO, model inference, training or tokenizer/model loading on import.
"""
from collections import Counter
from hashlib import sha256

from spanver.v7_inputs import digest
from spanver.v7_windows import native_pair_streams, TokenStream

CLASS = 'QC_NATIVE_TOKENIZER_UNMAPPED_NONSPACE'
ERROR = 'unmapped nonspace source characters; no silent truncation/normalization'
POLICY = {'schema': 'v7-wave6-self-input-admissibility-v1', 'class': CLASS,
    'predicate': 'otherwise-valid frozen native fast-pair has uncovered original nonspace Unicode codepoints for either fixed teacher tokenizer',
    'action': 'quarantine whole original row before either teacher; never normalize, truncate, relabel or fabricate scores',
    'selection_uses_labels_model_scores_C_or_T': False,
    'original_pool_and_all16_shard_parent_membership_preserved': True,
    'confidence_agreement_distribution_and_quota_minima_unchanged': True,
    'frozen_TokenStream_windows_decoder_evaluator_or_checkpoint_readers_changed': False}


class Capture:
    def __init__(self, tokenizer):
        self.tokenizer, self.encoded = tokenizer, None

    def __getattr__(self, name):
        return getattr(self.tokenizer, name)

    def __call__(self, *args, **kwargs):
        self.encoded = self.tokenizer(*args, **kwargs)
        return self.encoded


def missing_characters(text, ids, offsets):
    """Validate with the same frozen TokenStream; diagnose ONLY its exact gap error."""
    try:
        TokenStream(text, ids, offsets)
        return []
    except ValueError as error:
        if str(error) != ERROR:
            raise
    cursor, missing = 0, []
    for a, b in offsets:
        missing.extend(i for i in range(cursor, a) if not text[i].isspace())
        cursor = max(cursor, b)
    missing.extend(i for i in range(cursor, len(text)) if not text[i].isspace())
    if not missing:
        raise ValueError('unambiguous diagnosed nonspace omission required for quarantine')
    return [{'position': i, 'codepoint': f'U+{ord(text[i]):04X}', 'utf8_hex': text[i].encode('utf-8').hex(),
             'utf8_sha256': sha256(text[i].encode('utf-8')).hexdigest()} for i in missing]


def diagnose(tokenizer, row):
    captured = Capture(tokenizer)
    try:
        native_pair_streams(captured, row['document_text'], row['model_output'])
        return []
    except ValueError as error:
        if str(error) != ERROR or captured.encoded is None:
            raise
    encoded = captured.encoded
    seq = encoded.sequence_ids()
    result = []
    # Also validate the other side: a malformed answer is never concealed by
    # an earlier, known document gap. Only the exact known gap class is allowed.
    for index, field in enumerate(('document_text', 'model_output')):
        values = missing_characters(row[field], [i for i, s in zip(encoded['input_ids'], seq) if s == index],
            [offset for offset, s in zip(encoded['offset_mapping'], seq) if s == index])
        result.extend({'field': field, **value} for value in values)
    if not result:
        raise ValueError('known gap error must have exact diagnosed source bytes')
    return result


def quarantine(rows, tokenizers):
    if set(tokenizers) != {'small', 'base'} or not rows or len({r['pair_id'] for r in rows}) != len(rows):
        raise ValueError('both fixed teacher tokenizers and the whole unique isolated pool required')
    retained, decisions, counts = [], [], Counter()
    for row in rows:
        if row.get('split') != 'train' or row.get('label_source') != 'unlabeled':
            raise ValueError('input-only original unlabeled TRAIN pool; no gold exclusions authorized')
        diagnosis = {slot: diagnose(tokenizer, row) for slot, tokenizer in tokenizers.items()}
        rejected = any(diagnosis.values())
        for slot, omissions in diagnosis.items():
            counts.update(slot + '/' + x['field'] + '/' + x['codepoint'] for x in omissions)
        decisions.append({'input_id': row['pair_id'], 'input_sha256': digest(row),
            'decision': CLASS if rejected else 'eligible_unchanged_original_input', 'diagnosis': diagnosis})
        if not rejected:
            retained.append(row)
    report = {'schema': 'v7-wave6-self-native-coverage-QC-aggregate-v1', 'policy': POLICY,
        'original_isolated_rows': len(rows), 'eligible_rows': len(retained), 'quarantined_rows': len(rows)-len(retained),
        'quarantine_class_counts': {CLASS: len(rows)-len(retained)}, 'omitted_codepoint_occurrence_counts': dict(sorted(counts.items())),
        'original_pool_sha256': digest(rows), 'eligible_unchanged_rows_sha256': digest(retained),
        'complete_decision_journal_sha256': digest(decisions), 'diagnosis_before_either_teacher_inference': True,
        'rows_rewritten_or_normalized': 0, 'gold_or_C_T_used_for_exclusion': False,
        'frozen_coverage_check_unchanged_and_still_required': True}
    return retained, decisions, report
