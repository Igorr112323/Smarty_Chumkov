"""Local, alignment-sensitive lexical evidence for the fresh D1 ranker.

These are lexical features, NOT the five mandatory transformer token channels.
No scores, tuned constants, external NLP, case IDs or gold labels live here.
Retrieval uses all matching sentence/clause postings, without dropping text.
"""
from collections import Counter, defaultdict
import math
import re

from .claims import CLAUSE_BREAK_RE, NAME_RE, NEGATION_RE, NUMBER_RE
from .module import NUMBER_WORDS_DIGITS, STOPWORDS, TOKEN_RE, normalize, sentence_spans, stem, tokens

FEATURE_NAMES = (
    'aligned_content_recall', 'aligned_content_precision', 'aligned_content_jaccard',
    'aligned_word_recall', 'aligned_bigram_recall', 'aligned_order_inversions',
    'aligned_number_missing', 'aligned_number_changed', 'has_number',
    'aligned_name_missing', 'global_name_missing',
    'aligned_negation_changed', 'aligned_negation_delta',
    'aligned_scope_changed', 'scope_strengthening', 'certainty_strengthening',
    'aligned_common_content', 'aligned_content_missing', 'global_content_missing',
    'exact_normalized_fragment', 'aligned_length_ratio', 'aligned_log_tokens',
    'aligned_quantifier_opposition', 'aligned_temporal_change',
    'answer_sentence_fraction', 'candidate_sentence_count',
)

# General semantic operators, not entity/fact tables. Values are unweighted
# categorical indicators; their effects are learned ONLY from train examples.
SCOPES = {
    'universal': re.compile(r'(?<!\w)(?:все|всё|кажд\w*|всегда|никто|никогда)(?!\w)'),
    'exclusive': re.compile(r'(?<!\w)(?:только|лишь|исключительно|единствен\w*)(?!\w)'),
    'lower': re.compile(r'(?<!\w)(?:более|больше|свыше|выше|быстрее|превыш\w*)(?!\w)'),
    'upper': re.compile(r'(?<!\w)(?:менее|меньше|ниже|медленнее|не превыш\w*)(?!\w)'),
    'approx': re.compile(r'(?<!\w)(?:около|примерно|приблизительно|порядка)(?!\w)'),
    'exact': re.compile(r'(?<!\w)(?:ровно|точно|в точности)(?!\w)'),
    'uncertain': re.compile(r'(?<!\w)(?:возможно|вероятно|предположительно|может|неизвест\w*)(?!\w)'),
    'planned': re.compile(r'(?<!\w)(?:план\w*|заплан\w*|предстоит|будет|будут|состоится)(?!\w)'),
    'completed': re.compile(r'(?<!\w)(?:заверш\w*|состоял\w*|выполн\w*|закончил\w*)(?!\w)'),
}


def canonical(word):
    return stem(normalize(word).replace('ё', 'е'))


def describe(text):
    words = tokens(text)
    sequence = [canonical(word) for word in words]
    content = {value for word, value in zip(words, sequence) if word not in STOPWORDS and len(value) > 1}
    numbers = {re.sub(r'[\s\u00a0]', '', match.group()).replace(',', '.') for match in NUMBER_RE.finditer(text)}
    numbers.update(NUMBER_WORDS_DIGITS[word] for word in words if word in NUMBER_WORDS_DIGITS)
    names = {canonical(match.group()) for match in TOKEN_RE.finditer(text) if match.group()[:1].isupper() and normalize(match.group()) not in STOPWORDS}
    normalized = normalize(text).replace('ё', 'е').strip()
    return {'words': sequence, 'content': content, 'numbers': numbers, 'names': names,
            'negation': len(NEGATION_RE.findall(text)), 'scopes': {key for key, pattern in SCOPES.items() if pattern.search(normalized)},
            'normalized': normalized, 'sentences': len(sentence_spans(text))}


def fraction_missing(left, right):
    return len(left - right) / len(left) if left else 0.0


class EvidenceContext:
    def __init__(self, document, answer=''):
        self.document = document or ''
        self.normalized = normalize(self.document).replace('ё', 'е')
        self.answer_sentences = max(1, len(sentence_spans(answer)))
        self.units, seen, self.postings = [], set(), defaultdict(list)
        for left, right in sentence_spans(self.document):
            intervals = [(left, right + 1)]
            cursor = left
            for match in CLAUSE_BREAK_RE.finditer(self.document, left, right + 1):
                intervals.append((cursor, match.start()))
                cursor = match.end()
            intervals.append((cursor, right + 1))
            for start, stop in intervals:
                piece = self.document[start:stop].strip()
                if not piece or piece in seen:
                    continue
                seen.add(piece)
                unit = describe(piece)
                index = len(self.units)
                self.units.append(unit)
                for value in unit['content']:
                    self.postings[value].append(index)
        self.global_content = set(self.postings)
        self.global_names = set().union(*(unit['names'] for unit in self.units)) if self.units else set()
        self.cache = {}

    def features(self, fragment):
        if fragment in self.cache:
            return self.cache[fragment]
        own = describe(fragment)
        counts = Counter(index for value in own['content'] for index in self.postings.get(value, ()))
        if counts:
            # F1/Jaccard overlap retrieval avoids a single common word beating
            # the complete near-duplicate sentence carrying a contradiction.
            best = max(counts, key=lambda i: (counts[i] / max(1, len(own['content'] | self.units[i]['content'])), counts[i], -i))
            other = self.units[best]
        elif self.units:
            other = self.units[0]
        else:
            other = describe('')
        content, context = own['content'], other['content']
        common = content & context
        recall = len(common) / len(content) if content else 0.0
        precision = len(common) / len(context) if context else 0.0
        words, doc_words = own['words'], other['words']
        word_set, doc_set = set(words), set(doc_words)
        bigrams = set(zip(words, words[1:]))
        doc_bigrams = set(zip(doc_words, doc_words[1:]))
        positions = {}
        for index, word in enumerate(doc_words):
            positions.setdefault(word, index)
        ordered = [positions[word] for word in words if word in common]
        inversions = sum(a > b for a, b in zip(ordered, ordered[1:])) / max(1, len(ordered)-1)
        scopes, doc_scopes = own['scopes'], other['scopes']
        numbers, doc_numbers = own['numbers'], other['numbers']
        values = [
            recall, precision, len(common) / max(1, len(content | context)),
            len(word_set & doc_set) / max(1, len(word_set)),
            len(bigrams & doc_bigrams) / max(1, len(bigrams)), inversions,
            fraction_missing(numbers, doc_numbers), float(bool(numbers and doc_numbers and numbers != doc_numbers)), float(bool(numbers)),
            fraction_missing(own['names'], other['names']), fraction_missing(own['names'], self.global_names),
            float(bool(own['negation']) != bool(other['negation'])), abs(own['negation'] - other['negation']),
            len(scopes ^ doc_scopes) / max(1, len(scopes | doc_scopes)),
            float(bool((scopes - doc_scopes) & {'universal', 'exclusive', 'exact'})),
            float('uncertain' in doc_scopes and 'uncertain' not in scopes),
            math.log1p(len(common)), fraction_missing(content, context), fraction_missing(content, self.global_content),
            float(bool(own['normalized']) and own['normalized'] in self.normalized),
            len(words) / max(1, len(doc_words)), math.log1p(len(doc_words)),
            float(('lower' in scopes and 'upper' in doc_scopes) or ('upper' in scopes and 'lower' in doc_scopes)),
            float(('planned' in scopes and 'completed' in doc_scopes) or ('completed' in scopes and 'planned' in doc_scopes)),
            own['sentences'] / self.answer_sentences, math.log1p(own['sentences']),
        ]
        if len(self.cache) < 512 and len(fragment) <= 4096:
            self.cache[fragment] = values
        return values
