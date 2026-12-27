"""Task-trained pooled-hidden encoder adapter, NOT a fine-tuned base encoder.

Feature extraction is corpus/label independent. Exported neural inference has
no sklearn dependency; fit/scaling is confined to the CI experiment tool.
"""
import math
from . import model_features

SCHEMA = 'pooled-encoder-adapter-v1'


def representation(bundle, fragment, pieces, stems):
    best = None
    for index in model_features.retrieve(fragment, pieces, stems):
        encoded = bundle['encode'](pieces[index], fragment, model_features.SEGMENT_TOKENS, model_features.FRAGMENT_TOKENS)
        if encoded is None:
            continue
        _, hidden = bundle['forward'](encoded['ids'])
        ds, de = encoded['doc']; left, right = encoded['ans']
        if de <= ds or right <= left:
            continue
        document = hidden[ds:de].mean(dim=0)
        answer = hidden[left:right].mean(dim=0)
        quality = float(bundle['torch'].nn.functional.cosine_similarity(answer[None, :], document[None, :]))
        if best is None or quality > best[0]:
            a, d = answer.tolist(), document.tolist()
            best = quality, a + d + [abs(x-y) for x, y in zip(a, d)] + [x*y for x, y in zip(a, d)]
    if best is None:
        raise model_features.ModelUnavailable('adapter cannot encode a candidate/document; no silent validation removal')
    return best[1]


def probability(vector, payload):
    if payload['schema'] != SCHEMA or len(vector) != payload['input_width']:
        raise ValueError('encoder adapter schema/width mismatch')
    values = [(x-m)/s for x, m, s in zip(vector, payload['mean'], payload['scale'])]
    for i, layer in enumerate(payload['layers']):
        values = [bias + sum(x * weights[j] for x, weights in zip(values, layer['weights']))
                  for j, bias in enumerate(layer['bias'])]
        if i + 1 < len(payload['layers']):
            values = [max(0., x) for x in values]
    value = values[0]
    if value >= 0:
        return 1. / (1. + math.exp(-value))
    exp = math.exp(value)
    return exp / (1. + exp)
