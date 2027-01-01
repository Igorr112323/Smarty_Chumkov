"""Describe every non-whitespace token without changing any detector decision.

Coordinates in iter_tokens count Unicode code points in the original answer.
The first and last positions are both included. iter_words exposes the original
compact_claims.align records. In particular, its word lengths are normalized
lengths, which must not be used to recover original token end positions.
"""
from .evidence34 import (
    exp, fsum, log, contextmanager, ContextVar, _active65, _Frame65, alignment_scope, _bound65, _aligned65, re, stem, _HEADER, _WORD, SCHEMA, FEATURE_NAMES, _TOKEN, _Document, _Mean, iter_words, iter_tokens, summary
)
