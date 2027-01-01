import re

ADD_FRAC = 1.0             # add side: fraction of answer numbers absent from the document

ADD_MIN_NUMS = 1           # add side: minimum count of answer numbers

WORDNUM = {"один": 1, "одна": 1, "одно": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5,
           "шесть": 6, "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "десяток": 10,
           "сотня": 100, "сто": 100, "тысяча": 1000, "тысячи": 1000, "миллион": 1000000,
           "миллионы": 1000000, "миллиард": 1000000000}

NUM_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?![\w])")

_LETTERS_RE = re.compile(r"[а-яё]+")

def norm_num(s):
    s = s.replace(",", ".").strip("0").rstrip(".")
    return s or "0"

def numbers(text):
    """Numbers of a text: arabic tokens (normalised , -> .) and Russian word numerals."""
    out = set()
    for m in NUM_RE.finditer(text):
        out.add(norm_num(m.group()))
    for w in _LETTERS_RE.findall(text.lower()):
        if w in WORDNUM:
            out.add(str(WORDNUM[w]))
    return out

def add_side_fires(answer, document, frac=ADD_FRAC, min_nums=ADD_MIN_NUMS):
    """All numbers of the answer are absent from the document (fraction >= frac, count >= min_nums)."""
    ans = numbers(answer)
    if len(ans) < min_nums or not ans:
        return False
    absent = ans - numbers(document)
    return len(ans) > 0 and (len(absent) / len(ans)) >= frac

def add_side_span(answer):
    if not answer:
        return None
    return dict(start=0, end=len(answer) - 1, risk=0.5, type="unsupported_addition", confidence=0.5)

