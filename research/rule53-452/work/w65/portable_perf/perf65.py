"""Lossless acceleration for the four input-only modules of rule53, base02.

Call apply on a dict of POSIX archive paths mapped to bytes. Send all members,
or only the four original modules if a separate builder manages its manifest.
No filesystem access, imports of client code, or model execution at patch time.
"""
from hashlib import sha256

DIR = 'spanver/_rules53/'
BASE = {
    DIR+'rule44.py': 'b985af2d7272b46b3e206aefdbdfa0b2f12929bffd57d0d2591aed486187cff2',
    DIR+'rule46.py': '7a5b2b7f6e1f7dcaf494aabe547982de5e8b8be5b5bee8b9a50218fb8dcc6ec7',
    DIR+'rule47.py': '51a8eb85e74b40513355cdf61b63c24dd16dfa14f4286baa56c708b2def4ad34',
    DIR+'rule48.py': 'a45d7b138735881773f3e78ebbb3edfae1106b00d83ee7b3ecb9ee80b1fe663f',
}
MANIFEST = 'SHA256SUMS.txt'

DOCSCORE = '''class DocScore:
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

'''

WINDOW = '''    if isinstance(score, rule44.DocScore) and document == score._document:
        positions = score._rank(sentence_text)[1]
        return " ".join(score._sentences[j] for j in positions)
'''

PSHARE = '''def pshare_of(spans, answer):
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

'''

FILTER = '''def _keep65(sents, prod, threshold):
    """Filter using the exact threshold on ordered, disjoint C1 intervals."""
    if threshold <= 0:
        return prod
    left = []
    right = []
    for row in sents:
        if row["score"] >= threshold:
            left.append(row["l"])
            right.append(row["r"])
    if not left:
        return []
    from bisect import bisect_left
    kept = []
    for item in prod:
        a, b = int(item["start"]), int(item["end"])
        i = bisect_left(right, a)
        if a <= b and i < len(left) and left[i] <= b:
            kept.append(item)
    return kept

'''

OLD_SCORE = '''    sents = []
    for (l, r, text) in rule44.answer_sentences(answer):
        v = sentence_score(score, document, text, doc_nums)
        if score_mode == "pure":
            v = score.wu(text)
        sents.append(dict(l=l, r=r, score=v))
'''
NEW_SCORE = '''    sents = []
    values = {}
    for (l, r, text) in rule44.answer_sentences(answer):
        v = values.get(text)
        if v is None:
            v = sentence_score(score, document, text, doc_nums)
            if score_mode == "pure":
                v = score.wu(text)
            if len(values) < 2048 and len(text) <= 2048:
                values[text] = v
        sents.append(dict(l=l, r=r, score=v))
'''
OLD_FILTER = '''        prod = [s for s in prod
                if span_weight(sents, int(s["start"]), int(s["end"])) >= t_span]
'''
NEW_FILTER = '''        prod = _keep65(sents, prod, t_span)
'''
OLD_ORDER = '''    cands.sort(key=lambda x: (-x["score"], x["l"], x["r"]))
'''
NEW_ORDER = '''    if max_spans == 1:
        if cands:
            cands = [min(cands, key=lambda x: (-x["score"], x["l"], x["r"]))]
    else:
        cands.sort(key=lambda x: (-x["score"], x["l"], x["r"]))
'''

def _replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Patch requires a unique source location")
    return text.replace(old, new)

def _interval(text, first, following, body):
    a = text.index(first)
    b = text.index(following, a)
    return _replace(text, text[a:b], body)

def _change(key, raw):
    if type(raw) is not bytes or sha256(raw).hexdigest() != BASE[key]:
        raise ValueError("Original base02 module required: " + key)
    text = raw.decode('utf-8')
    if key == DIR+'rule44.py':
        text = _interval(text, 'class DocScore:', 'def answer_sentences(', DOCSCORE)
    elif key == DIR+'rule46.py':
        point = '    target = rule44.stems(sentence_text)\n'
        text = _replace(text, point, WINDOW + point)
    elif key == DIR+'rule47.py':
        text = _interval(text, 'def pshare_of(', 'def sentence_score(', PSHARE)
    elif key == DIR+'rule48.py':
        point = 'def transform(spans, answer, document,'
        text = _replace(text, point, FILTER + point)
        text = _replace(text, OLD_SCORE, NEW_SCORE)
        text = _replace(text, OLD_FILTER, NEW_FILTER)
        text = _replace(text, OLD_ORDER, NEW_ORDER)
    else:
        raise ValueError("Unexpected patch target")
    return text.encode('utf-8')

def listing(files):
    return ''.join(sha256(files[k]).hexdigest()+'  '+k+'\n'
                   for k in sorted(files) if k != MANIFEST).encode('ascii')

def apply(files: dict[str, bytes]) -> dict[str, bytes]:
    """Return a fresh mapping. Verify the old manifest and all patch targets first."""
    if not all(k in files for k in BASE):
        raise ValueError("Missing original input")
    if MANIFEST in files and files[MANIFEST] != listing(files):
        raise ValueError("Inconsistent original SHA256SUMS.txt")
    changed = {key: _change(key, files[key]) for key in BASE}
    out = dict(files)
    out.update(changed)
    if MANIFEST in out:
        out[MANIFEST] = listing(out)
    return out
