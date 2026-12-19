"""Deterministic micro-claim supervision derived ONLY from approved train text.

These are declared synthetic labels, not additional human gold. No fixture,
val, held, pretrained weight or external corpus is read here. Full-answer and
local insertions use exact raw slices and can be regenerated from the train SHA.
"""
from collections import Counter
import hashlib
import json
import re

from spanver.claims import NUMBER_RE
from spanver.module import STOPWORDS, TOKEN_RE, sentence_spans, tokens

LIMIT = 1400
SEED = 0
FINITE = re.compile(r'(?:ет|ёт|ит|ут|ют|ать|ять|ить|али|или|ала|ило|лся|лась|ется|ится|ются|утся)$', re.I)
SCOPE_SWAPS = {'более': 'менее', 'менее': 'более', 'больше': 'меньше', 'меньше': 'больше',
               'выше': 'ниже', 'ниже': 'выше', 'около': 'ровно', 'примерно': 'ровно',
               'некоторые': 'все', 'иногда': 'всегда', 'вероятно': 'точно', 'возможно': 'точно'}


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def generate(train, limit=LIMIT):
    units = {}
    for pair in train:
        doc = pair.get('document_text') or ''
        for left, right in sentence_spans(doc):
            text = doc[left:right+1]
            count = len(tokens(text))
            if 5 <= count <= 32 and 35 <= len(text) <= 240 and not any(char in text for char in '?[]\n'):
                units.setdefault(text, pair['pair_id'])
    ordered = sorted(units, key=digest)[:limit]
    names = sorted({match.group() for text in ordered for match in TOKEN_RE.finditer(text)
                    if match.group()[:1].isupper() and len(match.group()) >= 4 and match.group().lower() not in STOPWORDS})
    content = sorted({word for text in ordered for word in tokens(text) if len(word) >= 6 and word not in STOPWORDS and not any(c.isdigit() for c in word)})
    generated, mutations = [], Counter()

    def add(source, doc, answer, gold, kind):
        pid = 'train-derived-' + digest(source + '\0' + kind + '\0' + answer)[:24]
        generated.append({'pair_id': pid, 'split': 'train', 'document_text': doc, 'model_output': answer,
                          'spans': gold, 'source_dataset': 'approved-train-derived-microclaims',
                          'derived_from_pair_id': source, 'synthetic_label_rule': kind})
        mutations[kind] += 1

    for index, doc in enumerate(ordered):
        source = units[doc]
        add(source, doc, doc, [], 'exact_clean')
        changes = []
        number = NUMBER_RE.search(doc)
        if number:
            raw = number.group()
            digit = re.search(r'\d+', raw)
            new = str(int(digit.group()) + 7)
            while new in doc:
                new = str(int(new) + 7)
            replacement = raw[:digit.start()] + new + raw[digit.end():]
            changes.append(('number_date_amount', doc[:number.start()] + replacement + doc[number.end():]))
        name = next((m for m in TOKEN_RE.finditer(doc) if len(m.group()) >= 4 and m.group()[:1].isupper() and m.group().lower() not in STOPWORDS), None)
        alternatives = [word for word in names if word.lower() not in doc.lower()]
        if name and alternatives:
            replacement = alternatives[index % len(alternatives)]
            changes.append(('entity', doc[:name.start()] + replacement + doc[name.end():]))
        negations = list(re.finditer(r'(?<!\w)не\s+(?!только\b|менее\b|более\b)', doc, re.I))
        if len(negations) == 1:
            m = negations[0]
            changes.append(('negation', doc[:m.start()] + doc[m.end():]))
        elif not re.search(r'(?<!\w)(?:не|нет|никогда|без)(?!\w)', doc, re.I):
            verb = next((m for m in TOKEN_RE.finditer(doc) if m.start() > 0 and FINITE.search(m.group())), None)
            if verb:
                changes.append(('negation', doc[:verb.start()] + 'не ' + doc[verb.start():]))
        for match in TOKEN_RE.finditer(doc):
            if match.group().lower() in SCOPE_SWAPS:
                replacement = SCOPE_SWAPS[match.group().lower()]
                if match.group()[:1].isupper():
                    replacement = replacement.capitalize()
                changes.append(('scope_comparison', doc[:match.start()] + replacement + doc[match.end():]))
                break
        word = next((m for m in TOKEN_RE.finditer(doc) if m.group().islower() and len(m.group()) >= 6 and m.group() not in STOPWORDS), None)
        alternatives = [item for item in content if item not in doc.lower()]
        if word and alternatives:
            replacement = alternatives[(index * 17) % len(alternatives)]
            changes.append(('unsupported_content', doc[:word.start()] + replacement + doc[word.end():]))
        for kind, changed in changes:
            span = {'start': 0, 'end': len(changed)-1, 'text': changed, 'type': 'unsupported_addition'}
            add(source, doc, changed, [span], kind)
            if index % 2 == 0:
                answer = doc + ' ' + changed
                local = dict(span, start=len(doc)+1, end=len(answer)-1)
                add(source, doc, answer, [local], 'local_' + kind)
    raw = json.dumps(generated, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return generated, {'scope': 'Declared synthetic training augmentation from approved TRAIN documents only; not human gold',
                       'seed': SEED, 'unit_limit': limit, 'units': len(ordered), 'pairs': len(generated),
                       'rules': dict(sorted(mutations.items())), 'sha256': hashlib.sha256(raw).hexdigest(),
                       'val_or_semantic_or_held_used': False}
