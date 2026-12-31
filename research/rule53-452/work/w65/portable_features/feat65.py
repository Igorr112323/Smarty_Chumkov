"""Describe every non-whitespace token without changing any detector decision.

Coordinates in iter_tokens count Unicode code points in the original answer.
The first and last positions are both included. iter_words exposes the original
compact_claims.align records. In particular, its word lengths are normalized
lengths, which must not be used to recover original token end positions.
"""
from math import exp, fsum, log
import re

from .module import stem
from .support_windows import _HEADER, _WORD

SCHEMA = 'compact-align65-whitespace-v1'
FEATURE_NAMES = ('entropy', 'attention', 'cosine', 'novelty', 'paired')
_TOKEN = re.compile(r'\S+')


class _Document:
    """One request. Stream source terms and retain counts and ordered pairs."""

    __slots__ = ('size', 'exact', 'roots', 'prefixes', 'pairs', 'weights')

    def __init__(self, document):
        text = _HEADER.sub('', document).casefold().replace('ё', 'е')
        exact = {}
        pairs = set()
        prev = None
        n = 0
        for m in _WORD.finditer(text):
            term = m[0]
            entry = exact.get(term)
            if entry is None:
                entry = exact[term] = [0, stem(term)]
            entry[0] += 1
            root = entry[1]
            if prev is not None:
                pairs.add((prev, root))
            prev = root
            n += 1
        roots, prefixes = {}, {}
        for frequency, root in exact.values():
            prefix = root[:4]
            roots[root] = roots.get(root, 0) + frequency
            prefixes[prefix] = prefixes.get(prefix, 0) + frequency
        self.size = n
        self.exact, self.roots, self.prefixes = exact, roots, prefixes
        self.pairs = pairs
        self.weights = exp(9), exp(6), exp(3)

    def _vector(self, u, v, z):
        # Preserve the arithmetic and operand order in compact_claims.align.
        exact, outside, prefix = self.weights
        a, c, d, e = u * exact, (v-u) * outside, (z-v) * prefix, self.size-z
        total = a+c+d+e+outside
        entropy = log(total)-(9*a+6*c+3*d+6*outside)/total
        return (entropy, 1-outside/total, 1. if u else 2/3 if v else 1/3 if z else 0.,
                int(v == 0))

    def words(self, answer, detailed):
        last = None
        cached = {}
        pairs = self.pairs
        for m in _WORD.finditer(answer):
            original = m[0]
            word = original.casefold().replace('ё', 'е')
            known = cached.get(word)
            if known is None:
                entry = self.exact.get(word)
                u, root = (0, stem(word)) if entry is None else entry
                v, z = self.roots.get(root, 0), self.prefixes.get(root[:4], 0)
                four = self._vector(u, v, z)
                if len(cached) < 8192 and len(word) <= 512:
                    cached[word] = (root, four)
            else:
                root, four = known
            values = (*four, int((last, root) in pairs))
            last = root
            if detailed:
                yield m.start(), values, len(word), word[0].isdigit(), original[0].isupper()
            else:
                yield m.start(), values


class _Mean:
    """Bound each transposition to 256 rows, retain one partial per block."""

    __slots__ = ('block', 'parts', 'count')

    def __init__(self):
        self.block, self.parts, self.count = [], [], 0

    def _flush(self):
        self.parts.append(tuple(map(fsum, zip(*self.block))))
        self.block.clear()

    def add(self, vector):
        self.block.append(vector)
        self.count += 1
        if len(self.block) == 256:
            self._flush()

    def value(self):
        if not self.count:
            return (0., 0., 0., 0., 0.)
        if self.block:
            self._flush()
        return tuple(fsum(row[i] for row in self.parts) / self.count for i in range(5))


def iter_words(answer: str, document: str):
    """Yield (answer_start, vector, normalized_length, is_digit, is_upper)."""
    yield from _Document(document).words(answer, True)


def iter_tokens(answer: str, document: str):
    """Yield (start, end_inclusive, five_features) for each original whitespace token.

    A token containing several lexical words has the mean of their vectors.
    A token without lexical words is an absent key (u=v=z=0, paired=0).
    It neither consumes nor resets the previous lexical word.
    """
    index = _Document(document)
    words = index.words(answer, False)
    active = next(words, None)
    absent = None
    for token in _TOKEN.finditer(answer):
        stop = token.end()
        if active is None or active[0] >= stop:
            if absent is None:
                absent = (*index._vector(0, 0, 0), 0)
            vector = absent
        else:
            vector = active[1]
            active = next(words, None)
            if active is not None and active[0] < stop:
                aggregate = _Mean()
                aggregate.add(vector)
                while active is not None and active[0] < stop:
                    aggregate.add(active[1])
                    active = next(words, None)
                vector = aggregate.value()
        yield token.start(), stop-1, vector


def summary(answer: str, document: str) -> dict:
    """One equally weighted row per token, no rounding and no stored input text."""
    aggregate = _Mean()
    for _, _, values in iter_tokens(answer, document):
        aggregate.add(values)
    return {
        'tokens': aggregate.count,
        'token_feature_means': list(aggregate.value()),
        'token_feature_schema': SCHEMA,
    }
