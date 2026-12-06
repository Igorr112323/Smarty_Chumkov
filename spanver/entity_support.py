"""Conservative lexical entity equivalence, never a world-knowledge fact table.

Aliases name the SAME referent; they do not assert relations between entities.
A matching name alone cannot license a whole claim. Offsets always remain raw.
"""
import re

from .module import STOPWORDS, TOKEN_RE, normalize, sentence_spans, stem

# Public orthographic/abbreviation equivalences, declared independently of gold.
# No city/country/capital or person/fact relations are encoded here.
ALIASES = (
    (re.compile(r'(?<!\w)(?:российск(?:ая|ой|ую) федераци(?:я|и|ю)|росси(?:я|и|ю|ей)|рф)(?!\w)'), 'entityaliasru'),
    (re.compile(r'(?<!\w)(?:санкт[- ]петербург(?:а|е|у|ом)?|спб)(?!\w)'), 'entityaliasspb'),
    (re.compile(r'(?<!\w)(?:соединенн(?:ые|ых|ым|ыми) штат(?:ы|ов|ам|ами)(?: америки)?|сша)(?!\w)'), 'entityaliasusa'),
    (re.compile(r'(?<!\w)(?:организаци(?:я|и|ю) объединенных наций|оон)(?!\w)'), 'entityaliasun'),
)
SURNAME = re.compile(r'(?:ов|ев|ин|ын|ова|ева|ина|ына|ский|цкий|ская|цкая)$', re.I)
COPULAS = frozenset(('является', 'являются', 'был', 'была', 'было', 'были', 'есть'))
# This is only a conservative role-order veto, not a morphological parser.
FINITE = re.compile(r'(?:л(?:а|о|и)?|[её]т|[ую]т|[аи]т|[ая]т|ется|ются|ится|атся|лся|лась|лись|лось)$')


def canonical_text(text):
    text = normalize(text).replace('ё', 'е')
    for pattern, replacement in ALIASES:
        text = pattern.sub(replacement, text)
    return text


def key(token):
    return stem(canonical_text(token))


def names(text, *, include_initial=False):
    result = set()
    for left, right in sentence_spans(text):
        words = list(TOKEN_RE.finditer(text, left, right + 1))
        for i, match in enumerate(words):
            raw = match.group()
            if not raw[:1].isupper() or normalize(raw) in STOPWORDS:
                continue
            next_capital = i+1 < len(words) and words[i+1].group()[:1].isupper()
            previous_capital = i > 0 and words[i-1].group()[:1].isupper() and normalize(words[i-1].group()) not in STOPWORDS
            if include_initial or i > 0 or raw.isupper() or next_capital or previous_capital or SURNAME.search(raw):
                result.add(key(raw))
    # Multiword aliases are single referents, including at sentence start.
    normalized = normalize(text).replace('ё', 'е')
    result.update(replacement for pattern, replacement in ALIASES if pattern.search(normalized))
    return result


def compatible_roles(answer, evidence):
    """Do not turn bag-of-name equality into action/argument entailment.

    Nominal/copular restatements may invert their word order. For finite action
    clauses with multiple common names, retain the relative order. Lowercase
    occurrences exclude ordinary sentence-initial nouns from this name veto.
    """
    if not any(FINITE.search(token) and token not in COPULAS
               for token in TOKEN_RE.findall(normalize(answer))):
        return True
    shared = names(answer, include_initial=True) & names(evidence, include_initial=True)
    lowercase = {key(m.group()) for text in (answer, evidence) for m in TOKEN_RE.finditer(text)
                 if m.group()[:1].islower()}
    shared -= lowercase
    if len(shared) < 2:
        return True

    def order(text):
        return [key(m.group()) for m in TOKEN_RE.finditer(text) if key(m.group()) in shared]

    return order(answer) == order(evidence)
