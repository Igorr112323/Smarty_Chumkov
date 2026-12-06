"""Substance checks for unsupported additions, not a truth classifier.

Generic discourse/refusal language is not an affirmative world claim. A
substantive assertion after such a sentence/connective remains independently
checkable. This module never consults labels, fixture IDs or external facts.
"""
import re

from .entity_support import FINITE, COPULAS, compatible_roles
from .module import TOKEN_RE, normalize

REFUSAL = re.compile(
    r'(?:нет (?:прямого )?(?:ответа|информации|данных|сведений)|'
    r'не (?:содержится|указано|упоминается|представлено|удалось найти)|'
    r'невозможно (?:определить|ответить|установить)|'
    r'отсутству[ею]т (?:информация|информации|сведения|данные)|'
    r'не хватает (?:информации|данных))', re.I)
CONTRAST = re.compile(r'(?:[,;.]\s*|\s+)(?:но|однако|зато|при этом|тем не менее)\b', re.I)
# These are discourse operators, not topic nouns or world predicates.
DISCOURSE_WORDS = frozenset('таким образом итак следовательно например вероятно возможно предположительно кстати'.split())


def support_sentences(text):
    """Internal evidence units, with raw coordinates and protected decimals.

    The evaluator, its whitespace tokenization, candidates and output boundary
    decoder are NOT touched. Only the internal document-support index avoids
    treating the dot inside 1.25 as an evidence sentence boundary.
    """
    from .module import sentence_spans
    masked = re.sub(r'(?<=\d)\.(?=\d)', '\u00b7', text)
    return sentence_spans(masked)


def is_refusal_only(text):
    units = support_sentences(text)
    if not units:
        return False
    for left, right in units:
        piece = text[left:right+1]
        refusal = REFUSAL.search(piece)
        if refusal is None:
            return False
        # A following positive assertion must not disappear with the prefix.
        if CONTRAST.search(piece, refusal.end()):
            return False
    return True


def meaningful(text, word):
    from .precision import content
    ignored = {word(value) for value in DISCOURSE_WORDS}
    return set(content(text)) - ignored


def role_order_changed(answer, document, word):
    """Veto support when the same finite predicate swaps explicit arguments.

    This is not 'any reordering is a contradiction': there must be nonempty
    lexical arguments on BOTH sides of the same predicate, aligned crosswise.
    """
    a, d = list(TOKEN_RE.finditer(answer)), list(TOKEN_RE.finditer(document))

    def values(matches):
        from .precision import content
        return set(content(' '.join(m.group() for m in matches)))

    positions = {}
    for j, match in enumerate(d):
        positions.setdefault(word(match.group()), []).append(j)
    sides = {}
    for i, match in enumerate(a):
        raw = normalize(match.group())
        # Reflexive/passive and prepositional-adjunct reorderings do not
        # establish an explicit subject/object swap.
        if raw in COPULAS or raw.endswith(('ся', 'сь')) or not FINITE.search(raw):
            continue
        matches = positions.get(word(raw), ())
        if not matches:
            continue
        al, ar = values(a[:i]), values(a[i+1:])
        if not al or not ar:
            continue
        for j in matches:
            if j not in sides:
                sides[j] = values(d[:j]), values(d[j+1:])
            dl, dr = sides[j]
            if dl and dr and al <= dr and ar <= dl and not (al <= dl and ar <= dr):
                return True
    return False
