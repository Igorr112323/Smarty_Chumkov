import re

from . import rule42  # noqa: E402

from . import rule44  # noqa: E402

NEG_WORDS = {"не", "нет", "ни", "без", "кроме", "невозможно", "нельзя", "отсутствует",
             "отсутствуют", "никогда", "ничто", "никто", "нисколько"}

_WORD_RE = re.compile(r"[а-яё]+")

def _words(text):
    return _WORD_RE.findall((text or "").lower())

def has_neg(text):
    return any(w in NEG_WORDS for w in _words(text))

def window_texts(document, score, sentence_text):
    """Top-2 document sentences for the sentence text under the same scorer."""
    if isinstance(score, rule44.DocScore) and document == score._document:
        positions = score._rank(sentence_text)[1]
        return " ".join(score._sentences[j] for j in positions)
    target = rule44.stems(sentence_text)
    scored = []
    for j, s in enumerate(score.sent_stems):
        hit = target & s
        if not hit:
            continue
        sc = sum(score.idf.get(w, score.default_idf) for w in sorted(hit)) / (1 + .012 * len(s))
        scored.append((sc, j))
    scored.sort(reverse=True)
    doc_sents = rule42.doc_sentences(document)
    return " ".join(doc_sents[j] for _, j in scored[:2])

