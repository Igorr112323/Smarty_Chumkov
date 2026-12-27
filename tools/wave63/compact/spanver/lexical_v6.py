"""Research lexical features, separate from the SHA-bound baseline extractor.

All returned values are lexical evidence, NOT extra transformer token channels.
No labels, scores, corpus IDs, network or fact tables enter Context. TRAIN-only
IDF is fitted explicitly and serializable. Repeated-fragment reuse is bounded
and local to this one answer/document Context, never a cross-request cache.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import math
import re

from .claims import CLAUSE_BREAK_RE, NAME_RE, NUMBER_RE
from .module import STOPWORDS, TOKEN_RE, normalize, sentence_spans, stem
from .precision import number, numeric_windows, operators

SCHEMA = 'v6-research-lexical-four-families-v1'
FAMILIES = ('context_compatibility', 'fuzzy_entities', 'phrase_coverage', 'idf_overlap')
FEATURES = {
    'context_compatibility': ('number_count', 'number_global_missing', 'number_context_min',
        'number_context_mean', 'number_present_wrong_context', 'number_operator_conflict',
        'entity_count', 'entity_context_min', 'entity_context_mean', 'entity_present_wrong_context'),
    'fuzzy_entities': ('name_exact_fraction', 'name_stem_fraction', 'name_fuzzy_min',
        'name_fuzzy_mean', 'name_alias_fraction', 'name_orthographic_variant_fraction'),
    'phrase_coverage': ('clause_count', 'clause_content_min', 'clause_content_mean',
        'clause_bigram_min', 'clause_bigram_mean', 'clause_trigram_min',
        'clause_joint_support_fraction', 'global_minus_single_clause_support'),
    'idf_overlap': ('idf_global_recall', 'idf_aligned_recall', 'idf_aligned_precision',
        'idf_best_unit_jaccard', 'idf_bigram_coverage', 'idf_missing_fraction',
        'idf_global_minus_aligned', 'idf_max_missing_weight'),
}
FEATURE_NAMES = tuple(f'{family}:{name}' for family in FAMILIES for name in FEATURES[family])
ABBR = re.compile(r'([A-ZА-ЯЁ][\w-]+(?:[ \t]+[A-Za-zА-ЯЁа-яё-]+){1,6})\s*\(([A-ZА-ЯЁ]{2,10})\)')


def canonical(value):
    return stem(normalize(value).replace('ё', 'е'))


def sequence(text):
    return [canonical(m.group()) for m in TOKEN_RE.finditer(text)
            if normalize(m.group()) not in STOPWORDS and len(m.group()) > 1 and not any(c.isdigit() for c in m.group())]


def jaccard(left, right):
    return len(left & right) / max(1, len(left | right))


def ngrams(words, n):
    return set(zip(*(words[i:] for i in range(n))))


def name_words(text):
    return [m.group() for m in TOKEN_RE.finditer(text) if m.group()[:1].isupper()
            and normalize(m.group()) not in STOPWORDS and len(m.group()) > 1]


def fit_idf(train):
    """Document frequency only; no labels, VAL rows or synthetic answer targets."""
    counts, seen = Counter(), set()
    for pair in train:
        if pair.get('split') != 'train':
            raise ValueError('IDF must be fitted on registered TRAIN documents only')
        text = normalize(pair['document_text'])
        if text in seen:
            continue
        seen.add(text)
        counts.update(set(sequence(text)))
    n = len(seen)
    return {'schema': SCHEMA, 'fitted_on': 'registered_TRAIN_documents_only',
            'documents': n, 'unknown': math.log(n + 1.) + 1.,
            'idf': {word: math.log((n + 1.) / (count + 1.)) + 1. for word, count in sorted(counts.items())}}


def columns(families):
    if len(set(families)) != len(families) or any(f not in FAMILIES for f in families):
        raise ValueError('explicit nonduplicated registered lexical families required')
    return [i for i, name in enumerate(FEATURE_NAMES) if name.split(':', 1)[0] in families]


class Context:
    def __init__(self, answer, document, idf):
        if idf.get('schema') != SCHEMA or idf.get('fitted_on') != 'registered_TRAIN_documents_only':
            raise ValueError('explicit TRAIN IDF state required')
        self.answer, self.document, self.idf = answer, document, idf
        self.sentences = sentence_spans(answer)
        self.starts = [left for left, _ in self.sentences]
        self.units, self.postings, seen = [], defaultdict(set), set()
        for left, right in sentence_spans(document):
            parent = document[left:right + 1]
            for piece in [parent] + CLAUSE_BREAK_RE.split(parent):
                if not piece.strip() or piece in seen:
                    continue
                seen.add(piece)
                words = sequence(piece)
                unit = {'text': piece, 'words': words, 'content': set(words),
                        'bigrams': ngrams(words, 2), 'trigrams': ngrams(words, 3),
                        'numbers': numeric_windows(piece, 5), 'operators': operators(piece),
                        'names': {canonical(w) for w in name_words(piece)}}
                index = len(self.units)
                self.units.append(unit)
                for word in unit['content']:
                    self.postings[word].add(index)
        self.global_content = set(self.postings)
        self.number_units, self.name_units = defaultdict(set), defaultdict(set)
        for i, unit in enumerate(self.units):
            for value, _ in unit['numbers']:
                self.number_units[value].add(i)
            for value in unit['names']:
                self.name_units[value].add(i)
        self.doc_names = sorted({normalize(w).replace('ё', 'е') for w in name_words(document)})
        self.doc_name_stems = {canonical(w) for w in self.doc_names}
        self.aliases = set()
        for full, abbr in ABBR.findall(document):
            initials = ''.join(w[0] for w in TOKEN_RE.findall(full) if normalize(w) not in STOPWORDS)
            if normalize(initials) == normalize(abbr):
                self.aliases.add(normalize(abbr))
        for full in NAME_RE.findall(document):
            words = [w for w in TOKEN_RE.findall(full) if normalize(w) not in STOPWORDS]
            if 2 <= len(words) <= 8:
                self.aliases.add(normalize(''.join(w[0] for w in words)))
        self.cache, self.name_similarity = {}, {}

    def similarity(self, name):
        cached = self.name_similarity.get(name)
        if cached is None:
            cached = max((SequenceMatcher(None, name, other, autojunk=False).ratio() for other in self.doc_names), default=0.)
            if len(self.name_similarity) < 512 and len(name) <= 4096:
                self.name_similarity[name] = cached
        return cached

    def parent(self, start, end, fragment):
        i = bisect_right(self.starts, start) - 1
        if i >= 0 and self.sentences[i][1] >= end:
            left, right = self.sentences[i]
            return self.answer[left:right + 1]
        return fragment

    def candidates(self, content):
        return sorted({i for word in content for i in self.postings.get(word, ())})

    def weight(self, words):
        return sum(self.idf['idf'].get(w, self.idf['unknown']) for w in sorted(words))

    def coverage(self, words, evidence):
        return self.weight(words & evidence) / max(1e-12, self.weight(words)) if words else 0.

    def vector(self, fragment, start, end):
        parent = self.parent(start, end, fragment)
        key = fragment, parent
        if key in self.cache:
            return self.cache[key]
        pwords, nums = set(sequence(parent)), numeric_windows(parent, 5)
        number_compat, number_missing, number_conflict = [], [], []
        for value, window in nums:
            indices = sorted(self.number_units.get(value, ()))
            compat = max((jaccard(window, other_window) for i in indices
                          for other, other_window in self.units[i]['numbers'] if value == other), default=0.)
            number_compat.append(compat)
            number_missing.append(not indices)
            number_conflict.append(bool(indices) and all(operators(parent) != self.units[i]['operators'] for i in indices))
        own_names = sorted({canonical(w) for w in name_words(parent)})
        entity_compat, entity_global = [], []
        for name in own_names:
            indices = sorted(self.name_units.get(name, ()))
            entity_compat.append(max((jaccard(pwords - {name}, self.units[i]['content'] - {name})
                                      for i in indices), default=0.))
            entity_global.append(bool(indices))
        context = [math.log1p(len(nums)), sum(number_missing) / max(1, len(nums)),
                   min(number_compat, default=0.), sum(number_compat) / max(1, len(nums)),
                   sum(not miss and compat < 1. for miss, compat in zip(number_missing, number_compat)) / max(1, len(nums)),
                   sum(number_conflict) / max(1, len(nums)), math.log1p(len(own_names)),
                   min(entity_compat, default=0.), sum(entity_compat) / max(1, len(own_names)),
                   sum(glob and compat < 1. for glob, compat in zip(entity_global, entity_compat)) / max(1, len(own_names))]
        names = [normalize(w).replace('ё', 'е') for w in name_words(fragment)]
        similarities = [self.similarity(w) for w in names]
        fuzzy = [sum(w in self.doc_names for w in names) / max(1, len(names)),
                 sum(canonical(w) in self.doc_name_stems for w in names) / max(1, len(names)),
                 min(similarities, default=0.), sum(similarities) / max(1, len(names)),
                 sum(w in self.aliases for w in names) / max(1, len(names)),
                 sum(w not in self.doc_names and canonical(w) in self.doc_name_stems for w in names) / max(1, len(names))]
        clauses = [sequence(c) for c in CLAUSE_BREAK_RE.split(fragment)]
        clauses = [c for c in clauses if c]
        contents, bigram_scores, trigram_scores, globals_ = [], [], [], []
        for words in clauses:
            content = set(words)
            units = [self.units[i] for i in self.candidates(content)]
            contents.append(max((len(content & u['content']) / len(content) for u in units), default=0.))
            bigrams, trigrams = ngrams(words, 2), ngrams(words, 3)
            bigram_scores.append(max((len(bigrams & u['bigrams']) / max(1, len(bigrams)) for u in units), default=0.))
            trigram_scores.append(max((len(trigrams & u['trigrams']) / max(1, len(trigrams)) for u in units), default=0.))
            globals_.append(len(content & self.global_content) / len(content))
        phrase = [math.log1p(len(clauses)), min(contents, default=0.), sum(contents) / max(1, len(clauses)),
                  min(bigram_scores, default=0.), sum(bigram_scores) / max(1, len(clauses)),
                  min(trigram_scores, default=0.), sum(c == 1. and b == 1. for c, b in zip(contents, bigram_scores)) / max(1, len(clauses)),
                  max((g - c for g, c in zip(globals_, contents)), default=0.)]
        words = sequence(fragment)
        content = set(words)
        indices = self.candidates(content)
        best = max(indices, key=lambda i: (self.coverage(content, self.units[i]['content']), -i)) if indices else None
        aligned = self.units[best]['content'] if best is not None else set()
        overlap = content & aligned
        weighted_union = self.weight(content | aligned)
        bigrams = ngrams(words, 2)
        supported_bigrams = bigrams & self.units[best]['bigrams'] if best is not None else set()
        bigram_weight = lambda values: sum(sum(self.idf['idf'].get(w, self.idf['unknown']) for w in pair) / 2. for pair in sorted(values))
        global_cov, aligned_cov = self.coverage(content, self.global_content), self.coverage(content, aligned)
        weighted = [global_cov, aligned_cov, self.coverage(aligned, content),
                    self.weight(overlap) / max(1e-12, weighted_union),
                    bigram_weight(supported_bigrams) / max(1e-12, bigram_weight(bigrams)),
                    1. - global_cov if content else 0., global_cov - aligned_cov,
                    max((self.idf['idf'].get(w, self.idf['unknown']) for w in content - self.global_content), default=0.)]
        vector = context + fuzzy + phrase + weighted
        if len(vector) != len(FEATURE_NAMES) or not all(math.isfinite(v) for v in vector):
            raise ValueError('finite fixed-width research lexical vector required')
        if len(self.cache) < 512 and len(fragment) <= 4096:
            self.cache[key] = vector
        return vector
