import re

from spanver.support_windows import content, words

from spanver.russian_stem import russian_stem

def stems(text):
    out = set()
    for w in content(words(text)):
        out.add(russian_stem(w))
    return out

def doc_sentences(doc):
    out = []
    for m in re.finditer(r'[^.!?\n]+[.!?]*', doc):
        t = m.group().strip()
        if len(t) >= 5:
            out.append(t)
    return out

