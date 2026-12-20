"""Boundary-extension decoder for contract 117812 (series 39).

The contract wording is "пересечение границ не ниже 0,5" (boundary intersection
>= 0.5). Two readings exist and BOTH are reported honestly:
  * coverage  : intersection / gold_length >= 0.5 (prediction covers >= 50% of gold)
  * strictIoU: intersection / union >= 0.5 (classic IoU)
This module only changes WHERE a flagged fragment's boundaries are placed; the
decision WHETHER an answer is flagged is taken from the existing frozen scorer.

Candidate blocks come from the answer text only (sentences, clauses, sentence
merges, whole answer). A flagged span is widened by a fixed, val-selected rule
so that it covers the full block; this uses only the two input strings.
"""
import re

SENT_RE = re.compile(r'[^.!?\n]+[.!?]*')
CLAUSE_RE = re.compile(r'[^,;:]+[,;:]?')
MIN_BLOCK = 10


def _trim(text, start, stop):
    while start < stop and text[start].isspace():
        start += 1
    while stop > start and text[stop - 1].isspace():
        stop -= 1
    return start, stop


def sentence_blocks(text):
    out = []
    for m in SENT_RE.finditer(text or ''):
        a, b = _trim(text, m.start(), m.end())
        if b - a >= 2:
            out.append((a, b - 1))
    return out


def clause_blocks(text):
    out = []
    for m in CLAUSE_RE.finditer(text or ''):
        a, b = _trim(text, m.start(), m.end())
        if b - a >= MIN_BLOCK:
            out.append((a, b - 1))
    return out


def blocks(text, mode='sentence'):
    n = len(text or '')
    if n == 0:
        return []
    s = sentence_blocks(text)
    if mode == 'sentence':
        cands = s
    elif mode == 'clause':
        cands = clause_blocks(text)
    elif mode == 'sentence_clause':
        cands = s + clause_blocks(text)
    elif mode == 'sentence_merge':
        cands = list(s)
        for i in range(len(s) - 1):
            cands.append((s[i][0], s[i + 1][1]))
    elif mode == 'paragraph':
        cands = []
        pos = 0
        for part in (text or '').split('\n'):
            a, b = _trim(text, pos, pos + len(part))
            if b - a >= 2:
                cands.append((a, b - 1))
            pos += len(part) + 1
        cands = cands or s
    elif mode == 'whole':
        cands = [(0, n - 1)]
    else:
        raise ValueError('unknown block mode ' + str(mode))
    seen, res = set(), []
    for a, b in sorted(cands):
        if (a, b) in seen or b < a or a < 0 or b >= n:
            continue
        seen.add((a, b))
        res.append((a, b))
    return res


def _overlap(a, b, c, d):
    return min(b, d) - max(a, c) + 1


def widen(spans, answer, mode='sentence', strategy='cover_center', ratio=0.5, max_blocks=None):
    """Widen predicted spans to blocks that cover at least `ratio` of the span.

    strategy:
      * cover_center: pick the smallest block whose coverage of the span >= ratio
      * cover_full  : pick the smallest block that contains >= ratio of the span
                      (same as cover_center but ties by block start)
      * union       : union of all blocks overlapping the span by >= ratio
    Only blocks from candidate modes are used, never gold data.
    """
    if not spans:
        return []
    text = answer or ''
    cands = blocks(text, mode)
    out = []
    for span in spans:
        a, d = span['start'], span['end']
        length = d - a + 1
        if length <= 0:
            continue
        chosen = None
        if strategy in ('cover_center', 'cover_full'):
            for x, y in cands:
                ov = _overlap(a, d, x, y)
                if ov > 0 and ov / length >= ratio:
                    key = (y - x, x)
                    if chosen is None or key < chosen[0]:
                        chosen = (key, x, y)
            if chosen is None:
                chosen = ((0, a), a, d)
            x, y = chosen[1], chosen[2]
        elif strategy == 'union':
            picked = [(x, y) for x, y in cands
                      if _overlap(a, d, x, y) > 0 and _overlap(a, d, x, y) / length >= ratio]
            if picked:
                x, y = min(p[0] for p in picked), max(p[1] for p in picked)
            else:
                x, y = a, d
        else:
            raise ValueError('unknown strategy')
        item = dict(span)
        item['start'], item['end'] = int(x), int(y)
        out.append(item)
        if max_blocks is not None and len(out) >= max_blocks:
            break
    # de-duplicate identical coordinates, keep highest risk
    best = {}
    for item in out:
        key = (item['start'], item['end'])
        if key not in best or item.get('risk', 0) > best[key].get('risk', 0):
            best[key] = item
    return sorted(best.values(), key=lambda s: (-s.get('risk', 0), s['start'], s['end']))
