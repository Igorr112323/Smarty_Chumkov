"""Russian numerical, date and entity comparisons in local context.

The best different value competes with the best same value in its own
neighbourhood. This distinguishes new facts from reusing a known value
for the wrong event. No text or state is retained between requests.
"""
from dataclasses import dataclass
import re

from .fact38 import _STOP, segments, stem


_WORD = re.compile(
    r"\[\s*\d+(?:\s*[,;–-]\s*\d+)*\s*\]"
    r"|\d{4}[-./]\d{1,2}[-./]\d{1,2}(?!\d)"
    r"|\d{1,2}[-./]\d{1,2}[-./]\d{4}(?!\d)"
    r"|(?:(?<!\w)[−-])?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)|\d+)(?:[.,]\d+)?"
    r"|[^\W\d_]+|[%₽€$]"
)
_MONTH = {form: str(i) for i, forms in enumerate((
    "январь января январе январю", "февраль февраля феврале февралю",
    "март марта марте марту", "апрель апреля апреле апрелю",
    "май мая мае маю", "июнь июня июне июню", "июль июля июле июлю",
    "август августа августе августу", "сентябрь сентября сентябре сентябрю",
    "октябрь октября октябре октябрю", "ноябрь ноября ноябре ноябрю",
    "декабрь декабря декабре декабрю",
), 1) for form in forms.split()}
_YEAR = frozenset("г гг год года году годах годы годом".split())
_ROLE = frozenset("от до с по после перед для через к из на в за при около между".split())
_POWER = {
    word: exponent for exponent, words in (
        (3, "тыс тысяча тысячи тысяч тысячу"),
        (6, "млн миллион миллиона миллионов"),
        (9, "млрд миллиард миллиарда миллиардов"),
    ) for word in words.split()
}
_UNIT = {
    word: (key, exponent)
    for key, exponent, forms in (
        ("%", 0, "% процент процента процентов"),
        ("₽", 0, "руб р рубль рубля рублей ₽"), ("$", 0, "$ доллар доллара долларов"),
        ("€", 0, "евро €"), ("m", 0, "м метр метра метров"), ("m", 3, "км километр километра километров"),
        ("g", 0, "г грамм грамма граммов"), ("g", 3, "кг килограмм килограмма килограммов"),
        ("l", 0, "л литр литра литров"), ("day", 0, "день дня дней суток сутки"),
        ("hour", 0, "ч час часа часов"), ("person", 0, "человек человека чел людей"),
    ) for word in forms.split()
}
_KINDS = ("num", "date", "name")


@dataclass
class _Term:
    left: int
    right: int
    key: str
    kind: str = ""
    value: tuple = ()
    unit: str = ""
    confidence: float = 1.
    role: str = ""


def _decimal(raw, shift):
    """Canonical fixed point without floats or huge integer conversions."""
    number = "".join(raw.split()).replace(",", ".").replace("−", "-")
    a, _, b = number.lstrip("-").partition(".")
    if shift > 0:
        a += b[:shift].ljust(shift, "0")
        b = b[shift:]
    a = a.lstrip("0") or "0"
    b = b.rstrip("0")
    sign = "-" if number.startswith("-") and (a != "0" or b) else ""
    return sign + a + ("." + b if b else "")


def _date(word, following, third, role):
    # Dates are ordered by significance. The document may be more precise.
    parts = re.split(r"[-./]", word)
    if len(parts) == 3 and all(parts):
        y, m, d = parts if len(parts[0]) == 4 else reversed(parts)
        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31:
            return (y, str(int(m)), str(int(d))), 1
    if following in _MONTH and word.isdigit() and len(word) <= 2 and 1 <= int(word) <= 31:
        year = third if len(third) == 4 and third.isdigit() else ""
        return (year, _MONTH[following], str(int(word))), 2 + bool(year)
    if word in _MONTH:
        if len(following) == 4 and following.isdigit():
            return (following, _MONTH[word], ""), 2
        if role:
            return ("", _MONTH[word], ""), 1
    if word.isdigit() and len(word) == 4:
        if following in _YEAR or ("1000" <= word < "2200" and following not in _POWER and following not in _UNIT):
            return (word, "", ""), 1
    return None


def _terms(text, lo, hi, cache):
    tokens = [t for t in _WORD.finditer(text, lo, hi) if not t[0].startswith("[")]
    words = [t[0].casefold().replace("ё", "е") for t in tokens] + ["", "", ""]
    i = 0
    while i < len(tokens):
        token = tokens[i]
        w, following, third = words[i:i+3]
        role = words[i-1] if i and words[i-1] in _ROLE else ""
        left = token.start()
        if (i == 0 and len(tokens) > 1 and w.isdigit() and len(w) <= 2
                and text[token.end():token.end()+1] in (".", ")")):
            i += 1
            continue
        if w[0].isdigit() or w in _MONTH:
            date = _date(w, following, third, role)
            if date:
                value, step = date
                if words[i+step] in _YEAR:
                    step += 1
                yield _Term(left, tokens[i+step-1].end()-1, "@" + "/".join(value),
                            "date", value, role=role)
                i += step
                continue
        if w[-1].isdigit():
            exponent = _POWER.get(following, 0)
            step = 1 + bool(exponent)
            unit, scale = _UNIT.get(words[i+step], ("", 0))
            step += bool(unit)
            number = _decimal(w, exponent + scale)
            yield _Term(left, tokens[i+step-1].end()-1, "#" + number + unit,
                        "num", (number,), unit=unit, role=role)
            i += step
            continue
        i += 1
        if w in _STOP or len(w) < 2 or w in _YEAR:
            continue
        if w not in cache:
            # Keep surname suffixes that a generic plural stemmer can drop.
            cache[w] = w if w.endswith(("ов", "ев")) else stem(w)
        key = cache[w]
        if token[0][0].isupper():
            # A title-cased sentence opener alone is weak evidence for a name.
            strong = (i > 1 or token[0].isupper() or text[max(0, left-1):left] in ('"', "«", "“")
                      or (i < len(tokens) and tokens[i][0][0].isupper()))
            yield _Term(left, token.end()-1, key, "name", (key,),
                        confidence=.91 if strong else .29, role=role)
        else:
            yield _Term(left, token.end()-1, key)


def _facts(text, cache, vocabulary=None):
    for lo, hi in segments(text):
        sentence = list(_terms(text, lo, hi, cache))
        for i, term in enumerate(sentence):
            if vocabulary is not None:
                vocabulary.add(term.key)
            if not term.kind:
                continue
            context = {}
            for j in range(max(0, i-5), min(i+6, len(sentence))):
                anchor = sentence[j]
                if j == i or term.key == anchor.key:
                    continue
                if anchor.key not in context or abs(context[anchor.key][0]) > abs(j-i):
                    weight = 1.65 if anchor.kind and anchor.confidence > .5 else 1.
                    context[anchor.key] = (j-i, weight / (1 + .38 * (abs(j-i)-1)))
            yield term, context


def _alignment(query, context, ref, evidence):
    if not context:
        return 0.
    total = hit = 0.
    for key, (position, weight) in context.items():
        total += weight
        if key in evidence:
            other = evidence[key][0]
            directional = 1. if position * other > 0 else .65
            hit += weight * directional / (1 + .16 * abs(abs(position) - abs(other)))
    if query.role and ref.role:
        hit *= 1. if query.role == ref.role else .73
    return hit / total


def _same(query, ref):
    return (all(not v or v == u for v, u in zip(query.value, ref.value))
            and (not query.unit or query.unit == ref.unit))


def _compare(answer, document):
    cache = {}
    queries = list(_facts(answer, cache))
    if not queries:
        return []
    # Index answer facts. Compare document facts only where an anchor or
    # the value itself is shared. No document-sized list of contexts.
    index = {}
    for i, (term, context) in enumerate(queries):
        for key in context:
            index.setdefault((term.kind, key), set()).add(i)
        for j, value in enumerate(term.value):
            if value:
                index.setdefault((term.kind, j, value), set()).add(i)
    best = [-1.] * len(queries)
    rival = [0.] * len(queries)
    vocabulary = set()
    for ref, evidence in _facts(document, cache, vocabulary):
        active = set()
        for key in evidence:
            active.update(index.get((ref.kind, key), ()))
        for j, value in enumerate(ref.value):
            if value:
                active.update(index.get((ref.kind, j, value), ()))
        for i in active:
            query, context = queries[i]
            strength = _alignment(query, context, ref, evidence)
            if _same(query, ref):
                best[i] = max(best[i], strength)
            else:
                if ref.kind == "name" and ref.confidence < .5:
                    strength *= .55
                rival[i] = max(rival[i], strength)

    hits = []
    for i, (q, context) in enumerate(queries):
        known = best[i] >= 0 or (q.kind == "name" and q.key in vocabulary)
        alignment = max(0., best[i])
        margin = max(0., rival[i] - alignment)
        missing = q.confidence * (not known)
        swap = q.confidence * margin * known
        risk = max(missing * (.72 + .28*rival[i]), min(1., swap*1.3))
        support = q.confidence * (.45 + .55*alignment) * known
        hits.append((q, risk, missing, swap, support, q.confidence*margin))
    return hits


def signals(answer, document, boxes):
    """One homogeneous feature dictionary per inclusive interval in input order.

    slot_swap requires global presence and a stronger local competitor.
    slot_risk combines novel and misplaced values as a feature score.
    Intersecting any part includes that fact.
    """
    hits = _compare(answer, document)
    output = []
    for left, right in boxes:
        inside = [h for h in hits if h[0].left <= right and h[0].right >= left]
        total = max(1., sum(h[0].confidence for h in inside))
        features = dict(
            slot_count=float(len(inside)),
            slot_risk=max((h[1] for h in inside), default=0.),
            slot_missing=sum(h[2] for h in inside)/total,
            slot_swap=max((h[3] for h in inside), default=0.),
            slot_support=sum(h[4] for h in inside)/total,
            slot_conflict=max((h[5] for h in inside), default=0.),
            slot_mass=sum(h[1] for h in inside)/total,
        )
        for kind in _KINDS:
            group = [h for h in inside if h[0].kind == kind]
            prefix = "slot_" + kind + "_"
            features[prefix+"count"] = float(len(group))
            features[prefix+"risk"] = max((h[1] for h in group), default=0.)
            features[prefix+"missing"] = max((h[2] for h in group), default=0.)
            features[prefix+"swap"] = max((h[3] for h in group), default=0.)
        output.append(features)
    return output
