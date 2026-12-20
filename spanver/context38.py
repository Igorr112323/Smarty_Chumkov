"""Evidence retrieval with linked context, soft word matches and number anchors.

Only the given Source and claim are used. Word families are retrieval cues,
never replacements in the premise passed to the entailment model. The
temporary inverted index belongs to this Source instance alone.
"""
from collections import defaultdict
import math
import re

from .fact38 import _STOP, plain, stem, tokens

_MONTHS = (
    "январ", "феврал", "март", "апрел", "ма", "июн", "июл", "август",
    "сентябр", "октябр", "ноябр", "декабр",
)
_DATE = re.compile(
    r"(?<!\d)(?:([0-3]?\d)[./-](0?[1-9]|1[0-2])[./-]((?:1[0-9]|20)\d\d)"
    r"|((?:1[0-9]|20)\d\d)-(0?[1-9]|1[0-2])-([0-3]?\d))(?!\d)"
)
_REF = re.compile(
    r"^\s*[«“\"(\[—–-]*\s*(?:(?:однако|вместе с тем|позже|затем|впоследствии|"
    r"позднее|сначала|вскоре|сегодня|при этом|сейчас|ранее)[,\s]+)?"
    r"(?:(?:к|с|из|на|в|у|при|о|от|для|кроме|об|после|по|благодаря|до)\s+)?"
    r"(?:он[аио]?|его|е[её]|их|не[её]|него|них|е[йм]|ему|им|они|эт(?:о|а|и|от|у|ому|им|ой|ого|их|ом)|"
    r"так(?:ой|ая|ого|ие|им|ую)|данн(?:ый|ая|ых|ого|ые|ой)|"
    r"последн(?:ий|яя|ее|ие)|котор\w*|отсюда|здесь|тогда|там|поэтому|предыдущ\w*)\b", re.I,
)
_MONTH_WORD = re.compile(
    r"^(январ|феврал|март|апрел|ма|июн|июл|август|сентябр|октябр|ноябр|декабр)"
    r"(?:ь|я|й|е|а|ю|у|ем|ом)?$"
)
_SMALL = (
    "ноль нуля", "один одна одно одного одной", "два две двух двум двумя",
    "три трех трем тремя", "четыре четырех четырем четырьмя", "пять пяти пятью",
    "шесть шести шестью", "семь семи семью", "восемь восьми восемью",
    "девять девяти девятью", "десять десяти", "одиннадцать одиннадцати",
    "двенадцать двенадцати", "тринадцать тринадцати", "четырнадцать четырнадцати",
    "пятнадцать пятнадцати", "шестнадцать шестнадцати", "семнадцать семнадцати",
    "восемнадцать восемнадцати", "девятнадцать девятнадцати",
)
_NUMBERS = {w: str(i) for i, s in enumerate(_SMALL) for w in s.split()}
_NUMBERS.update({w: str(i * 10) for i, w in enumerate(
    "двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split(), 2)})
_NUMBERS.update({"сто":"100", "двухсот":"200", "двести":"200", "тысяча":"1000"})

# The words in a row are related concepts and need not be equivalent.
_FAMILIES = (
    "начало начать начинаться приступить старт стартовать основание основать создание создать учредить учреждение",
    "окончание конец закончить завершить завершение прекращение",
    "открыть открытие открылся заработал запуск запустить",
    "составлять составить равен размер величина объем",
    "цена стоимость стоить оплата платеж оплачивать",
    "работать трудиться деятельность работа",
    "житель население проживать жить",
    "участник принимать участвовать участие",
    "приходить побывать посетитель посетить посещение",
    "являться представляющий представлять",
    "причина объяснять вызывать обусловить приводить",
    "допускать можно разрешение право разрешать",
    "запрет запретить запрещать нельзя",
    "обязанность обязательство обязан должен требуется необходимость необходимо",
    "увеличение рост возрастание увеличивать повысить повышение расти вырос",
    "снижение сокращение уменьшение падение снижаться упасть сократить",
    "обнаружить найти выявить установить показать определение выяснить",
    "называться именовать название наименование",
    "производить производство выпуск изготавливать изготовление выпускать",
    "опыт исследование эксперимент изучение изучать исследовать",
    "наука научный ученый исследователь специалист",
    "строительство постройка построить возвести сооружение",
    "применять использование использовать применение пользоваться",
    "организация фирма предприятие компания",
    "университет вуз институт",
    "город городской",
    "сутки день дней",
    "лет года год",
    "час часы ч",
    "километр км",
    "миллион млн",
    "миллиард млрд",
    "рубль руб",
)
_ALIAS = {stem(t): i for i, row in enumerate(_FAMILIES) for t in row.split()}


def _date(m):
    year, month, day = (m[3], m[2], m[1]) if m[1] else (m[4], m[5], m[6])
    return f" {int(day)} {_MONTHS[int(month)-1]} {year} "


def _features(text, parser):
    """Sparse features. Prefix and family channels supplement exact stems."""
    words = tokens(_DATE.sub(_date, text.replace("%", " процент ")))
    concept = []
    out = {}
    for w in words:
        raw = w.casefold().replace("ё", "е")
        if raw in _NUMBERS:
            raw = _NUMBERS[raw]
        if raw[0].isdigit():
            value = raw.replace(",", ".")
            if value.isascii():
                value = value.lstrip("0") or "0"
                if value.startswith("."):
                    value = "0" + value
            out["n"+value] = .85 if len(value) == 4 else .68
            concept.append("n"+value)
            continue
        mm = _MONTH_WORD.fullmatch(raw)
        if mm:
            out["m"+mm[1]] = 1.15
            concept.append("m"+mm[1])
            continue
        if len(raw) < 2 or raw in _STOP:
            continue
        k = parser.get(raw)
        if k is None:
            k = parser[raw] = stem(raw)
        if not k:
            continue
        marker = "w" + k
        out[marker] = max(out.get(marker, 0), 1.16 if w.isupper() or w.istitle() else .94)
        if len(k) >= 5:
            out["p"+k[:5]] = .28
        if len(k) >= 4:
            out["r"+k[:4]] = .11
        if k in _ALIAS:
            out["a"+str(_ALIAS[k])] = .61
        concept.append(marker)
    for i, a in enumerate(concept):
        for offset in (1, 2):
            if i+offset >= len(concept):
                break
            b = concept[i+offset]
            if a == b:
                continue
            edge = min(a, b) + " " + max(a, b)
            key = "b"+edge
            weight = .58 if offset == 1 else .35
            if a[0] in "mn" or b[0] in "mn":
                weight *= 1.4
            out[key] = max(out.get(key, 0), weight)
    return out


def _index(source):
    cached = getattr(source, "_context_index38", None)
    if cached is not None:
        return cached
    posting = defaultdict(list)
    linked = set()
    # Paragraph breaks matter for anaphora. Rebuild only the paragraph
    # boundaries from the header-stripped text, never an identifier.
    breaks = set()
    if "\n\n" in source.full:
        from .fact38 import split_passages
        qty = 0
        for paragraph in re.split(r"\n\s*\n", source.full):
            breaks.add(qty)
            qty += sum(len(t) >= 3 for t in split_passages(paragraph))
    for j,p in enumerate(source.passages):
        if j and j not in breaks and _REF.search(p.text):
            linked.add(j)
        for term in _features(p.text, source.parser):
            posting[term].append(j)
    result = dict(posting), linked, breaks
    source._context_index38 = result
    return result


def _shorten(s, query, budget):
    """Pick one contiguous window if the anchor sentence alone exceeds the budget."""
    if len(s) <= budget:
        return s
    matches = list(re.finditer(r"\w+",s))
    best = -1
    start = right = score = 0
    weights = []
    for w in matches:
        k = w[0].lower().replace("ё","е")
        weights.append(int(k[:5] in query) * (1+int(k.isdigit())))
    for i,w in enumerate(matches):
        while right < len(matches) and matches[right].end()-w.start() <= budget:
            score += weights[right]
            right += 1
        if score > best:
            best = score
            start = w.start()
        if i < right:
            score -= weights[i]
        else:
            right = i+1
    s = s[start:start+budget]
    if len(s) == budget and " " in s and s[-1].isalnum():
        s = s.rsplit(" ",1)[0]
    return s.strip()


def retrieve(source, claim, budget):
    """Return a source-order evidence string, up to budget Unicode characters.

    No fallback to an article's ID and no use of features from another request.
    Use a fresh Source for each document. The same Source may be reused across
    claims within one answer.
    """
    budget = max(0,int(budget))
    if budget == 0 or not source.full.strip():
        return ""
    claim = plain(claim)
    if len(source.full) <= budget:
        return plain(source.full)
    passages = source.passages
    index, linked, breaks = _index(source)
    matched = defaultdict(dict)
    number = defaultdict(float)
    lexical = defaultdict(float)
    evidence = _features(claim,source.parser)
    for term,scale in evidence.items():
        rows = index.get(term, ())
        if not rows:
            continue
        value = scale * (.7+math.log1p((len(passages)+.5)/(len(rows)+.5)))
        for j in rows:
            matched[j][term] = value
            if term.startswith("n"):
                number[j] += value
            else:
                lexical[j] += value
    if not matched:
        return _shorten(plain(source.full[:max(450,budget)]),set(),budget)
    strength = {}
    for j,m in matched.items():
        trust = .25 if lexical[j] < 1. and len(matched)>1 else 1.
        size = len(passages[j].terms)
        strength[j] = (lexical[j]+number[j]*trust)/(1+.011*min(size,40))
        if len(claim)>12 and claim in passages[j].text:
            strength[j] *= 1.8

    def rank(j):
        sibling = max(strength.get(j-1,0.) if j in linked else 0.,
                      strength.get(j+1,0.) if j+1 in linked else 0.)
        return strength[j]+.25*min(sibling,strength[j]),-j

    order = sorted(strength, key=rank, reverse=True)
    first = order[0]
    answer = passages[first].text
    if len(answer) >= budget:
        query = {w.lower().replace("ё","е")[:5] for w in tokens(claim)}
        return _shorten(answer,query,budget)
    choices = set(order[:18])
    for k in order[:4]:
        if k and k not in breaks:
            choices.add(k-1)
        if k+1 < len(passages) and k+1 not in breaks:
            choices.add(k+1)
    chosen = {first}
    covered = set(matched[first])
    left = budget-len(answer)
    peak = max(.01,strength[first])
    for _ in range(5):
        # Pronouns often hide the very name that links a sentence to a claim.
        # If possible place the antecedent alongside the selected sentence.
        options = []
        for j in sorted(choices-chosen):
            p = passages[j]
            if not p.text or len(p.text)+1>left:
                continue
            fresh = sum(value for term,value in matched.get(j,{}).items() if term not in covered)
            related = strength.get(j,0.)
            score = .77*fresh+.23*related
            if j+1 in chosen and j+1 in linked:
                score += 1.1*peak
            elif j-1 in chosen and j in linked:
                score += .28*peak
            elif (j-1 in chosen and j not in breaks) or (j+1 in chosen and j+1 not in breaks):
                score += .09*peak
            if score >= .105*peak:
                options.append((score/(1.+len(p.text)/740.),-j))
        if not options:
            break
        j = -max(options)[1]
        chosen.add(j)
        covered.update(matched.get(j,{}))
        left -= len(passages[j].text)+1
    return " ".join(passages[k].text for k in sorted(chosen))
