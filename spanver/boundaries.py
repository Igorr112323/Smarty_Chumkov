"""Val-selected product boundary operations; never the evaluator universe.

Merge only inside a sentence, keep at least one original whitespace token,
and use inclusive offsets throughout. No external NLP or normalized offsets.
"""
import json
from pathlib import Path
import re

from . import snap

TOKEN_RE = re.compile(r'\S+')
HARD_BREAK = re.compile(r'[.!?\n]')
_CONFIG = None


def config():
    global _CONFIG
    if _CONFIG is None:
        path = Path(__file__).resolve().with_name('boundary_config.json')
        payload = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
        _CONFIG = payload.get('parameters', payload)
    return _CONFIG


def apply(spans, answer, *, snap_mode='none', merge_gap_tokens=2, min_tokens=1):
    if snap_mode not in ('none', 'nearest', 'expand', 'shrink') or merge_gap_tokens < 0 or min_tokens < 1:
        raise ValueError('invalid boundary parameters')
    text = answer or ''
    if not text:
        return []
    proposed = [dict(span) for span in spans] if snap_mode == 'none' else snap.snapped(spans, text, snap_mode)
    valid = []
    for span in proposed:
        left, right = max(0, span['start']), min(len(text)-1, span['end'])
        while left <= right and text[left].isspace():
            left += 1
        while right >= left and text[right].isspace():
            right -= 1
        if len(TOKEN_RE.findall(text[left:right+1])) >= min_tokens:
            valid.append(dict(span, start=left, end=right))
    valid.sort(key=lambda span: (span['start'], span['end'], -span['risk']))
    merged = []
    for span in valid:
        previous = merged[-1] if merged else None
        gap = text[previous['end']+1:span['start']] if previous else ''
        # A period inside the previous flag is a sentence edge too. Otherwise
        # two adjacent false sentences would be incorrectly made one claim.
        edge = text[max(previous['start'], previous['end']):span['start']] if previous else ''
        overlap = previous is not None and span['start'] <= previous['end']
        adjacent = previous is not None and merge_gap_tokens > 0 and not HARD_BREAK.search(edge) and len(TOKEN_RE.findall(gap)) <= merge_gap_tokens
        if overlap or adjacent:
            strongest = previous if previous['risk'] >= span['risk'] else span
            merged[-1] = dict(strongest, start=min(previous['start'], span['start']), end=max(previous['end'], span['end']))
        else:
            merged.append(span)
    # Preserve the product's risk-first prediction order (protocol matching is
    # order sensitive), with deterministic raw-coordinate tie breaks.
    return sorted(merged, key=lambda span: (-span['risk'], span['start'], span['end']))
