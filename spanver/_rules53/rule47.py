from . import rule43b  # noqa: E402

from . import rule46  # noqa: E402

WEIGHT_NUM = 0.10

def pshare_of(spans, answer):
    """Inclusive union length, clipped to the response, independent of input order."""
    if not answer:
        return 0.0
    length = len(answer)
    right = -1
    covered = 0
    for start, end in sorted((int(s["start"]), int(s["end"])) for s in spans):
        a = max(0, start, right + 1)
        b = min(length - 1, end)
        if a <= b:
            covered += b - a + 1
            right = b
    return covered / length

def sentence_score(score, document, text, doc_numbers):
    """Composite sentence score: wu minus 0.10 if the sentence has a number absent from the document."""
    wu = score.wu(text)
    penalty = WEIGHT_NUM if (rule43b.numbers(text) - doc_numbers) else 0.0
    return wu - penalty

def hard_mismatch(score, document, text, doc_numbers):
    """Hard mismatch with the document: foreign number or flipped negation vs top-2 window."""
    if rule43b.numbers(text) - doc_numbers:
        return True
    window = rule46.window_texts(document, score, text)
    return rule46.has_neg(text) != rule46.has_neg(window)

def apply_padding(coords, alen, pad):
    out = []
    for a, b in coords:
        if a == 0 and b == alen - 1:
            out.append((a, b))
        else:
            out.append((max(0, a - pad), min(alen - 1, b + pad)))
    return sorted(set(out))

