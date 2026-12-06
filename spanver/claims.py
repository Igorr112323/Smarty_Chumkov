"""Product claim candidates, independent of scores, thresholds and gold labels.

The protocol's audit-candidates-v1 is intentionally NOT imported or changed.
Keep sentence/clause/adjacent/whole candidates, but do not lose short amounts,
names or a substantive clause behind a connective. All offsets index the raw
answer and use inclusive ends. No query, corpus ID or acceptance case is used.
"""
import re

# Numeric atoms retain decimals, grouped amounts, percentages and dates.
NUMBER_RE = re.compile(r"(?<!\w)\d+(?:[ \u00a0]\d{3})*(?:[.,:/-]\d+)*(?:[ \u00a0]*(?:%|₽|€|\$))?(?!\w)")
NAME_RE = re.compile(r"(?<!\w)[A-ZА-ЯЁ][a-zа-яёA-ZА-ЯЁ-]*(?:[ \t]+[A-ZА-ЯЁ][a-zа-яёA-ZА-ЯЁ-]*)*")
CLAUSE_BREAK_RE = re.compile(r"[,;:]|\s+(?:но|однако|хотя|поскольку|потому что|тогда как|в то время как)\s+", re.I)
NUMBER_WORD_RE = re.compile(r"(?<!\w)(?:ноль|один|одна|одно|два|две|три|четыре|пять|шесть|семь|восемь|девять|десять|сто|двести|триста|тысяч[аи]?|миллион(?:а|ов)?|миллиард(?:а|ов)?|полтора|половина|треть|четверть)(?!\w)", re.I)
NEGATION_RE = re.compile(r"(?<!\w)(?:не|нет|никогда|нигде|нельзя|без|отсутств\w*)(?!\w)", re.I)
SCOPE_RE = re.compile(r"(?<!\w)(?:все|всё|каждый|только|лишь|всегда|никогда|более|менее|больше|меньше|около|примерно|ровно|точно|быстрее|медленнее|выше|ниже)(?!\w)", re.I)


def candidate_spans(answer):
    from .module import candidate_spans as legacy_candidates, sentence_spans

    text = answer or ""
    coordinates = {(start, end) for start, end, _ in legacy_candidates(text)}

    def add(start, stop):
        # End-exclusive internally; never normalize text before locating it.
        while start < stop and text[start].isspace():
            start += 1
        while stop > start and text[stop - 1].isspace():
            stop -= 1
        if start < stop and any(char.isalnum() for char in text[start:stop]):
            coordinates.add((start, stop - 1))

    for left, right in sentence_spans(text):
        add(left, right + 1)
        cursor = left
        for match in CLAUSE_BREAK_RE.finditer(text, left, right + 1):
            add(cursor, match.start())
            cursor = match.end()
        add(cursor, right + 1)
    for expression in (NUMBER_RE, NUMBER_WORD_RE, NAME_RE):
        for match in expression.finditer(text):
            add(match.start(), match.end())
    return [(start, end, text[start:end + 1]) for start, end in sorted(coordinates)]


def reasons(fragment):
    """Auditable candidate families, not a risk score or an entity recognizer."""
    result = ['substantive_clause']
    if NUMBER_RE.search(fragment) or NUMBER_WORD_RE.search(fragment):
        result.append('number_amount_percent_date')
    if NAME_RE.search(fragment):
        result.append('name_organization_location_object')
    if NEGATION_RE.search(fragment):
        result.append('negation_contradiction')
    if SCOPE_RE.search(fragment):
        result.append('quantity_comparison')
    return result
