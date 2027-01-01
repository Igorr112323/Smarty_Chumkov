from collections import Counter

from math import log

from spanver.protocol_candidates import SENTENCE_RE, MIN_FRAGMENT  # noqa: E402

from . import rule42  # noqa: E402

def stems(text):
    return rule42.stems(text)

def doc_sentences(doc):
    return rule42.doc_sentences(doc)

class DocScore:
    """Exact document frequencies, plus up to two positions per distinct support set."""

    def __init__(self, document):
        self._document = document
        self._sentences = doc_sentences(document)
        self._lex = {}
        self._answers = {}
        self._recent = None
        self._postings = None
        self._first = True
        self._groups = groups = []
        self.sent_stems = original = []
        by_text, by_support = {}, {}
        for j, text in enumerate(self._sentences):
            row = by_text.get(text)
            if row is None:
                support = self._stems(text)
                key = frozenset(support)
                row = by_support.get(key)
                if row is None:
                    row = [support, -1, -1, 0]
                    groups.append(row)
                    by_support[key] = row
                if len(by_text) < 8192 and len(text) <= 2048:
                    by_text[text] = row
            else:
                # Preserve independent sets for users of the original public field.
                support = row[0].copy()
            original.append(support)
            row[2], row[1] = row[1], j
            row[3] += 1
        df = Counter()
        for support, _, _, count in groups:
            for term in support:
                df[term] += count
        n = len(original)
        self.idf = {w: 1 + log((n + 1) / (df[w] + 1)) for w in df}
        self.default_idf = 1 + log(n + 1)

    def _stems(self, text):
        # content is a word-wise filter and normalization. The Russian stemmer
        # follows it, exactly as in rule42.stems. No cross-request state.
        result = set()
        lex = self._lex
        for token in rule42.words(text):
            if token in lex:
                final = lex[token]
            else:
                words = rule42.content([token])
                final = rule42.russian_stem(words[0]) if words else None
                if len(lex) < 8192 and len(token) <= 512:
                    lex[token] = final
            if final is not None:
                result.add(final)
        return result

    def _candidates(self, target):
        groups = self._groups
        # The first query is normally the whole response. A veto or whole
        # expansion can finish processing before any index needs building.
        if self._first or len(groups) < 32:
            self._first = False
            return groups
        if self._postings is None:
            inverted = {}
            for pos, row in enumerate(groups):
                for token in row[0]:
                    inverted.setdefault(token, []).append(pos)
            self._postings = inverted
        indexes = set()
        for token in target:
            indexes.update(self._postings.get(token, ()))
        return (groups[pos] for pos in indexes)

    def _rank(self, text):
        recent = self._recent
        if recent is not None and recent[0] == text:
            return recent[1]
        remembered = self._answers.get(text)
        if remembered is not None:
            return remembered
        target = self._stems(text)
        first = second = None
        if target:
            for support, last, previous, _ in self._candidates(target):
                hit = target & support
                if not hit:
                    continue
                # Keep the builtin sum on exactly the same ordered doubles.
                sc = sum(self.idf.get(w, self.default_idf) for w in sorted(hit)) / (1 + .012 * len(support))
                top = (sc, last)
                if first is None or top > first:
                    second, first = first, top
                    if previous >= 0:
                        other = (sc, previous)
                        if second is None or other > second:
                            second = other
                elif second is None or top > second:
                    second = top
        order = tuple(pair[1] for pair in (first, second) if pair is not None)
        missing = target.difference(*(self.sent_stems[j] for j in order))
        value = len(missing) / len(target) if target else 1.0
        answer = (value, order)
        self._recent = (text, answer)
        if len(self._answers) < 2048 and len(text) <= 2048:
            self._answers[text] = answer
        return answer

    def wu(self, text):
        return self._rank(text)[0]

def answer_sentences(text, regex=SENTENCE_RE, minlen=MIN_FRAGMENT):
    """C1 rule: SENTENCE_RE, strip whitespace, minimum length 10, inclusive coordinates."""
    out = []
    for m in regex.finditer(text):
        piece = m.group()
        stripped = piece.strip()
        if len(stripped) < minlen:
            continue
        off = piece.find(stripped)
        b = m.start() + (off if off >= 0 else 0)
        out.append((b, b + len(stripped) - 1, stripped))
    return out

def overlaps(a, b):
    return min(a["end"], b["end"]) - max(a["start"], b["start"]) + 1 > 0

def top_risk_span(spans):
    return sorted(spans, key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))[0]

def whole_span_from_product(spans, answer):
    if not answer or not spans:
        return None
    whole = dict(top_risk_span(spans))
    whole["start"] = 0
    whole["end"] = len(answer) - 1
    return whole

