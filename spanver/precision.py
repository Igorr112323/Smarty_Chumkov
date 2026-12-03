"""Document-conditioned precision evidence AFTER the frozen scratch ranker.

No gold, IDs, questions, acceptance fixtures, model weights or network here.
The raw ranker and its independently reproduced operating point stay intact.
Proofs only remove candidates; the frozen evaluator/universe is never changed.
"""
from bisect import bisect_right
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

from .claims import NUMBER_RE
from .claim_evidence import describe
from .entity_support import canonical_text as entity_text, names as entity_names, compatible_roles
from .assertions import support_sentences, is_refusal_only, meaningful, role_order_changed
from .module import STOPWORDS, TOKEN_RE, normalize, sentence_spans, stem

_CONFIG = None
CLAUSE = re.compile(r'(?<!\d)[,;:](?!\d)')
# General predicate equivalences, not facts about entities or acceptance texts.
VERBS = (
    (re.compile(r'^(?:изготов|произв[её]|производ|выпуст|выпуск)'), '@manufacture'),
    (re.compile(r'^(?:вызв|вызыв)'), '@cause'),
)


def config():
    global _CONFIG
    if _CONFIG is None:
        path = Path(__file__).with_name('precision_config.json')
        _CONFIG = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    return _CONFIG


def word(value):
    value = normalize(value).replace('ё', 'е')
    for pattern, name in VERBS:
        if pattern.search(value):
            return name
    return stem(value)


def number(value):
    value = re.sub(r'[\s\u00a0]', '', value).replace(',', '.')
    try:
        return str(Decimal(value).normalize())
    except InvalidOperation:
        return value


def content(text):
    masked = NUMBER_RE.sub(' ', text)
    return [word(m.group()) for m in TOKEN_RE.finditer(normalize(masked))
            if m.group() not in STOPWORDS and len(m.group()) > 1]


def operators(text):
    info = describe(text)
    return (bool(info['negation']), frozenset(info['scopes']))


def numeric_windows(text, width):
    matches = list(TOKEN_RE.finditer(text))
    result = []
    for match in NUMBER_RE.finditer(text):
        left = bisect_right([item.end() for item in matches], match.start())
        right = bisect_right([item.start() for item in matches], match.end()-1)
        window = text[matches[max(0, left-width)].start():matches[min(len(matches)-1, right+width-1)].end()] if matches else ''
        result.append((number(match.group()), set(content(window))))
    return result


class Context:
    def __init__(self, answer, document, options):
        self.answer, self.document, self.options = answer, document, options
        self.sentences = support_sentences(answer)
        self.starts = [left for left, _ in self.sentences]
        self.units, self.postings, seen = [], defaultdict(list), set()
        self.entity_postings = defaultdict(list)
        self.document_names = entity_names(document)
        for left, right in support_sentences(document):
            parent = document[left:right+1]
            parts = [parent] + CLAUSE.split(parent)
            for text in parts:
                text = text.strip()
                if not text or (text, parent) in seen:
                    continue
                seen.add((text, parent))
                words = set(content(text))
                unit = {'text': text, 'parent': parent, 'content': words, 'operators': operators(parent),
                        'entity_content': set(content(entity_text(text))),
                        'numbers': numeric_windows(text, options.get('number_window', 5))}
                index = len(self.units)
                self.units.append(unit)
                for value in words:
                    self.postings[value].append(index)
                for value in unit['entity_content']:
                    self.entity_postings[value].append(index)
        self.cache = {}

    def parent(self, row):
        index = bisect_right(self.starts, row['start'])-1
        if index >= 0 and self.sentences[index][1] >= row['end']:
            left, right = self.sentences[index]
            return self.answer[left:right+1]
        return row['text']

    def analyse(self, row):
        parent = self.parent(row)
        key = (row['text'], parent)
        if key in self.cache:
            return self.cache[key]
        text = row['text']
        own = set(content(text))
        candidates = {index for value in own for index in self.postings.get(value, ())}
        best = max(candidates, key=lambda i: (len(own & self.units[i]['content'])/max(1, len(own | self.units[i]['content'])), -i)) if candidates else None
        unit = self.units[best] if best is not None else None
        nums = numeric_windows(parent, self.options.get('number_window', 5))
        numeric_supported = False
        if nums and unit and operators(parent) == unit['operators']:
            doc_windows = unit['numbers']
            numeric_supported = all(any(value == other and len(context & other_context)/max(1, len(context | other_context)) >= self.options.get('number_context_overlap', .5)
                                               for other, other_context in doc_windows)
                                    for value, context in nums)
            # Never clear an entire claim solely because its digits occur:
            # the nonnumeric predicate/arguments must also be supported.
            numeric_supported = numeric_supported and own <= unit['content']
        entity_own = set(content(entity_text(text)))
        named = entity_names(parent) | (entity_names(parent, include_initial=True) & self.document_names)
        entity_candidates = {i for value in entity_own for i in self.entity_postings.get(value, ())}
        entity_best = max(entity_candidates, key=lambda i: (len(entity_own & self.units[i]['entity_content'])/max(1, len(entity_own | self.units[i]['entity_content'])), -i)) if entity_candidates else None
        entity_unit = self.units[entity_best] if entity_best is not None else None
        entity_supported = bool(named and entity_own and entity_unit
                                and entity_own <= entity_unit['entity_content']
                                and named <= entity_unit['entity_content']
                                and operators(parent) == entity_unit['operators']
                                and compatible_roles(parent, entity_unit['parent'])
                                and (not nums or numeric_supported))
        meaningful_own = meaningful(entity_text(text), word)
        meaningful_doc = meaningful(entity_text(entity_unit['text']), word) if entity_unit else set()
        support_recall = len(meaningful_own & meaningful_doc)/max(1, len(meaningful_own))
        operator_difference = bool(entity_unit and operators(parent) != entity_unit['operators'])
        role_difference = bool(entity_unit and role_order_changed(parent, entity_unit['parent'], word))
        missing_names = {value for value in named if value not in self.entity_postings}
        result = {'family': 'number' if nums else 'entity' if missing_names else 'unsupported_addition',
                  'supported_numbers': numeric_supported, 'supported_entities': entity_supported,
                  'entity_mentions': sorted(named), 'missing_entities': sorted(missing_names),
                  'content_words': len(meaningful_own), 'refusal_only': is_refusal_only(parent),
                  'operator_difference': operator_difference, 'role_difference': role_difference,
                  'aligned_content_recall': support_recall}
        if len(self.cache) < 512 and len(text) <= 4096:
            self.cache[key] = result
        return result


def annotate(table, answer, document, options):
    context = Context(answer, document, options.get('parameters', {}))
    return dict(table, rows=[dict(row, precision_evidence=context.analyse(row)) for row in table['rows']])


def filter_annotated(table, options):
    stages = options.get('stages', [])
    parameters = options.get('parameters', {})
    rows = []
    for row in table['rows']:
        evidence = row['precision_evidence']
        if 'numbers' in stages and evidence['supported_numbers']:
            continue
        if 'entities' in stages and evidence['supported_entities']:
            continue
        if 'unsupported_additions' in stages:
            if evidence['refusal_only']:
                continue
            if evidence['family'] == 'unsupported_addition':
                if evidence['content_words'] < parameters.get('minimum_meaningful_words', 2):
                    continue
                if (evidence['aligned_content_recall'] >= parameters.get('unsupported_support_cutoff', 1.0)
                        and not evidence['operator_difference'] and not evidence['role_difference']):
                    continue
        rows.append(dict(row, precision_type=evidence['family']))
    return dict(table, rows=rows)


def apply(table, answer, document, options=None):
    options = config() if options is None else options
    if not options.get('stages'):
        return table
    return filter_annotated(annotate(table, answer, document, options), options)
