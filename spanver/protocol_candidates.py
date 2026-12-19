"""Frozen audit candidate universe for M6, independent of detector development.

Protocol 1.0.0: copied unchanged from the audited baseline before any detector
or threshold work. A detector may add candidates without changing this metric.
"""
import re

CANDIDATE_UNIVERSE_VERSION = "audit-candidates-v1"
MIN_FRAGMENT = 10
LONG_ANSWER = 20000
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]*")
CLAUSE_RE = re.compile(r"[^,;:]+[,;:]?")


def candidate_spans(answer):
    text = answer or ""
    raw = []
    for match in SENTENCE_RE.finditer(text):
        raw.append((match.start(), match.end()))
    clauses = []
    for start, end in raw:
        piece = text[start:end]
        for match in CLAUSE_RE.finditer(piece):
            if match.group(0).strip():
                clauses.append((start + match.start(), start + match.end()))
    if len(text) > LONG_ANSWER:
        everything = raw + clauses
    else:
        merged = []
        for index in range(len(clauses) - 1):
            merged.append((clauses[index][0], clauses[index + 1][1]))
        everything = raw + clauses + merged + [(0, len(text))]
    seen = set()
    result = []
    for start, end in sorted(everything):
        piece = text[start:end]
        stripped = piece.strip()
        if len(stripped) < MIN_FRAGMENT:
            continue
        offset = piece.find(stripped)
        begin = start + (offset if offset >= 0 else 0)
        finish = begin + len(stripped)
        if (begin, finish) in seen:
            continue
        seen.add((begin, finish))
        result.append((begin, finish - 1, stripped))
    return result
