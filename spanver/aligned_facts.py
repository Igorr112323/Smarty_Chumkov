"""Resolve exact sentence support and unambiguous number substitutions in linear time."""
import re
from collections import defaultdict
from .claim_inference import claims
from .compact_claims import result

TOKEN = re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+|[^\s]',re.UNICODE)
NUMBER = re.compile(r'\d+(?:[.,]\d+)?')

def parse(text):
    for start,end,value in claims(text):
        tokens = list(TOKEN.finditer(value))
        if not tokens:
            return
        yield start,tuple(m.group() for m in tokens),tokens

def anchors(signature):
    if not 6<=len(signature)<=100 or sum(s[0].isalpha() for s in signature)<4:
        return
    for j,w in enumerate(signature):
        if NUMBER.fullmatch(w):
            yield (j,signature[:j]+signature[j+1:])

def align_facts(answer,document):
    if not answer.strip() or not document.strip():
        return None
    exact = set()
    sources = defaultdict(set)
    for _,words,_ in parse(document):
        exact.add(words)
        for j,other in anchors(words):
            sources[j,other].add(words[j])
    changes = []
    checked = 0
    for start,words,tokens in parse(answer):
        checked += 1
        if words in exact:
            continue
        options = [(j,v) for j,o in anchors(words) for v in sources.get((j,o),())]
        if len(options)!=1:
            return None
        j,source = options[0]
        token = tokens[j]
        # Do not infer an error from an alternative spelling of the same value.
        from decimal import Decimal
        if Decimal(source.replace(',','.'))==Decimal(token.group().replace(',','.')):
            return None
        changes.append(dict(start=start+token.start(),end=start+token.end()-1,
                            type='number',confidence=.95,risk=.95))
    return changes if checked else None

def verified_alignment(answer,document):
    spans = align_facts(answer,document)
    if spans is None:
        return None
    return result(answer,document,spans,'exact-sentence-alignment')
