"""Explicit fact operators and directed causal support, not wording distance.

Only aligned negation/antonym/quantifier/modality or argument inversion is a
contradiction. Orthographic/morphological differences alone prove nothing.
"""
import re

from .claim_evidence import SCOPES
from .claims import NEGATION_RE
from .russian_stem import russian_stem
from .module import TOKEN_RE, normalize

DECREASE = re.compile(r'^(?:сниж|сниз|пониж|пониз|уменьш|убыв|спад)')
INCREASE = re.compile(r'^(?:повыш|повыс|увелич|возраст|подним|подня|подъем)')
GROWTH = re.compile(r'^рост(?:а|у|ом|е)?$')
PERMIT = re.compile(r'^(?:разреш|дозвол)')
FORBID = re.compile(r'^(?:запрещ|запрет)')
CAUSAL = re.compile(r'\b(?:прив[её]л(?:а|о|и)?\s+к|привод\w*\s+к|вызв\w*|вызыв\w*|повл[её]к\w*|обуслов\w*)\b', re.I)
CAUSAL_PREFIX = re.compile(r'^\s*(?:из-за|вследствие|по причине|в результате)\s+', re.I)


def canonical_word(value):
    value = normalize(value).replace('ё', 'е')
    if DECREASE.search(value):
        return '@decrease'
    if INCREASE.search(value) or GROWTH.search(value):
        return '@increase'
    if PERMIT.search(value) or FORBID.search(value):
        return '@permission'
    # Productive event/verb families, not relations about any named fact.
    if re.match(r'^(?:нагрев|нагрел|нагреет|нагреют)', value):
        return '@heating'
    if re.match(r'^(?:охлажд|охлад)', value):
        return '@cooling'
    return russian_stem(value)


def profile(text, content):
    raw = normalize(text).replace('ё', 'е')
    # Composite quantifiers are NOT ordinary propositional negation.
    raw = re.sub(r'\bне только\b', 'также', raw)
    raw = re.sub(r'\bне более\b', 'менее', raw)
    raw = re.sub(r'\bне менее\b', 'более', raw)
    negation = bool(NEGATION_RE.search(raw))
    scopes = {name for name, pattern in SCOPES.items() if pattern.search(raw)}
    core_text = raw
    for pattern in SCOPES.values():
        core_text = pattern.sub(' ', core_text)
    signs = set()
    for token in TOKEN_RE.findall(raw):
        if PERMIT.search(token):
            signs.add(('permission', 1))
        if FORBID.search(token):
            signs.add(('permission', -1))
        if DECREASE.search(token):
            signs.add(('change', -1))
        if INCREASE.search(token) or GROWTH.search(token):
            signs.add(('change', 1))
    core = set(content(core_text))
    alignment_core = {'@change' if value in ('@increase', '@decrease') else value for value in core}
    return {'negation': negation, 'scopes': scopes, 'signs': signs, 'core': core, 'alignment_core': alignment_core}


def direct_cause(text, content):
    match = CAUSAL.search(text)
    if not match:
        return None
    left, right = set(content(text[:match.start()])), set(content(text[match.end():]))
    return (left, right) if left and right else None


def prefix_support(text, cause, effect, content):
    match = CAUSAL_PREFIX.search(text)
    if not match or not cause or not effect or cause & effect:
        return False
    words = []
    for token in TOKEN_RE.finditer(text, match.end()):
        words.extend(content(token.group()))
    found = set()
    for i, value in enumerate(words):
        found.add(value)
        if cause <= found:
            return effect <= set(words[i+1:])
        # An effect before any proposed cause is not that causal direction.
        if value in effect:
            return False
    return False


def causal_comparison(answer, document, content):
    a, d = direct_cause(answer, content), direct_cause(document, content)
    if a and d:
        supported = a[0] <= d[0] and a[1] <= d[1]
        inverted = a[0] <= d[1] and a[1] <= d[0] and not supported
        return supported, inverted
    if a and CAUSAL_PREFIX.search(document):
        return prefix_support(document, a[0], a[1], content), prefix_support(document, a[1], a[0], content)
    if d and CAUSAL_PREFIX.search(answer):
        return prefix_support(answer, d[0], d[1], content), prefix_support(answer, d[1], d[0], content)
    return False, False


def compare(answer, document, content, *, minimum_alignment=.8, role_difference=False):
    own, other = profile(answer, content), profile(document, content)
    common = own['alignment_core'] & other['alignment_core']
    aligned = bool(len(common) >= 2 and len(common)/max(1, len(own['alignment_core'] | other['alignment_core'])) >= minimum_alignment)
    causal_support, causal_inversion = causal_comparison(answer, document, content)
    explicit = None
    if role_difference or causal_inversion:
        explicit = 'contradiction'
    elif aligned:
        if own['negation'] != other['negation']:
            explicit = 'contradiction'
        elif any((group, -sign) in other['signs'] for group, sign in own['signs']):
            explicit = 'contradiction'
        else:
            a, d = own['scopes'], other['scopes']
            if (('lower' in a and 'upper' in d) or ('upper' in a and 'lower' in d)
                    or ('uncertain' in d and 'uncertain' not in a)
                    or ('exclusive' in a and 'exclusive' not in d)
                    or ('universal' in a and 'universal' not in d)
                    or ('completed' in a and 'planned' in d)):
                explicit = 'scope'
    same_operators = (own['negation'] == other['negation'] and own['scopes'] == other['scopes']
                      and own['signs'] == other['signs'])
    # This stage proves preserved NEGATION or directed CAUSALITY. Ordinary
    # positive subset claims remain the preceding stage's responsibility;
    # morphology is not a general entailment/NLI model.
    supported = bool(not explicit and same_operators and own['core'] and
                     ((own['negation'] and own['core'] <= other['core']) or causal_support))
    return {'explicit_kind': explicit, 'logical_support': supported, 'aligned_fact': aligned,
            'causal_support': causal_support, 'causal_inversion': causal_inversion}
