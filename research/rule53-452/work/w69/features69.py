"""Wave 69c: 40-column candidate features (24 alignment/shape + 16 delivered MODEL_FEATURES)."""
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import candmodel as cm
import spanver.module as module


def doc_lexicon(document_text):
    toks = module.tokens(document_text or "")
    return set(toks), {module.stem(t) for t in toks}, module.ngram_set(" ".join(toks))


def block(pair, extra=()):
    answer, meta, feats, rows, base_count = cm.pair_block(pair, extra=extra)
    doc_tokens, doc_stems, doc_ngrams = doc_lexicon(pair["document_text"])
    out = []
    for (a, b), base in zip(meta, feats):
        text = answer[a:b + 1]
        extra, _ = module.feature_vector(text, max(len(answer), 1), doc_tokens,
                                         whole=(a == 0 and b == len(answer) - 1),
                                         document_stems=doc_stems, document_ngrams=doc_ngrams,
                                         start=a, doc_length=len(pair["document_text"] or ""))
        out.append(list(base) + list(extra))
    return answer, meta, out, rows, base_count
