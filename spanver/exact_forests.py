"""Opt-in exact specialization of verified numeric forests, no fitting/text cache.

Only static templates and validated finite numeric literals enter generated
code. No model-supplied source, names, paths or expressions are executed. Each
leaf is accumulated in the original tree order with Python float arithmetic.
The original interpreters remain the independent reference in CI.
"""
import math
from . import fresh_ranker
from .claims import candidate_spans
from .local_ranker import logistic, sigmoid


def compile_forest(model):
    width = model.get('n_features')
    if type(width) is not int or not 1 <= width <= 4096:
        raise ValueError('exact forest requires an explicit bounded feature width')
    def number(value):
        try:
            valid = type(value) in (int, float) and math.isfinite(value)
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError('exact forest contains a nonfinite/nonnumeric constant')
        return repr(value)
    trees = model.get('trees')
    if (not isinstance(trees, list) or not 1 <= len(trees) <= 4096
            or any(not isinstance(t, list) or not t or any(not isinstance(n, dict) for n in t) for t in trees)):
        raise ValueError('exact forest requires bounded trees')
    if sum(map(len, trees)) > 250000:
        raise ValueError('exact forest exceeds node budget')
    number(model['baseline'])  # reject even numeric strings before conversion
    lines = ['def evaluate(vector):', '    total = '+number(float(model['baseline']))]
    for tree in trees:
        visited = set()
        def emit(index, depth):
            if type(index) is not int or not 0 <= index < len(tree) or index in visited or depth > 64:
                raise ValueError('invalid/cyclic/deep exact forest topology')
            visited.add(index); node = tree[index]
            if type(node.get('leaf')) is not bool:
                raise ValueError('exact forest leaf marker must be boolean')
            indent = '    '*depth
            if node['leaf']:
                lines.append(indent+'total += '+number(node['v']))
            else:
                feature = node['f']
                if type(feature) is not int or not 0 <= feature < width:
                    raise ValueError('exact forest feature index out of bounds')
                lines.append(indent+'if vector['+str(feature)+'] <= '+number(node['t'])+':')
                emit(node['l'], depth+1)
                lines.append(indent+'else:'); emit(node['r'], depth+1)
        emit(0, 1)
        if len(visited) != len(tree):
            raise ValueError('unreachable exact forest nodes')
    link = model.get('link', 'logit')
    if link not in ('identity', 'logit'):
        raise ValueError('unsupported exact forest link')
    lines.append('    return min(1.0, max(0.0, total))' if link == 'identity' else '    return sigmoid(total)')
    namespace = {'__builtins__': {}, 'min': min, 'max': max, 'sigmoid': sigmoid}
    exec(compile('\n'.join(lines), '<verified-numeric-forest>', 'exec'), namespace)
    evaluate = namespace['evaluate']
    def predict(vector):
        if len(vector) != width: raise ValueError('exact forest feature width mismatch')
        return evaluate(vector)
    return predict


def score_candidates(answer, document, weights, predict):
    """Same Context/candidates/pair gate/order as fresh_ranker, only tree walk differs."""
    if weights.get('schema') != fresh_ranker.SCHEMA or weights.get('features') != list(fresh_ranker.FEATURE_NAMES):
        raise ValueError('exact lexical ranker schema/feature mismatch')
    text = answer or ''; context = fresh_ranker.Context(text, document or '')
    rows, risks = [], {}
    for start, end, fragment in candidate_spans(text):
        cached = risks.get(fragment)
        if cached is None:
            vector, support = context.vector(fragment, start, end)
            if len(vector) != len(fresh_ranker.FEATURE_NAMES): raise ValueError('exact lexical feature width mismatch')
            risk = predict(vector)
            compatibility = [0.]*17; compatibility[16] = support
            cached = risk, compatibility, vector
            if len(risks) < 512 and len(fragment) <= 4096: risks[fragment] = cached
        risk, compatibility, vector = cached
        rows.append({'start': start, 'end': end, 'text': fragment, 'risk': risk,
                     'features': compatibility, 'vector': vector})
    gate = logistic(fresh_ranker.pair_features(rows, text, document or ''), weights['pair'],
                    len(fresh_ranker.PAIR_FEATURE_NAMES)) if 'pair' in weights else 1.
    return {'rows': rows, 'gate_probability': gate, 'gate': weights.get('config', {}).get('gate', .5),
            'config': weights.get('config', {'max_spans': 1, 'nms_iou': .1}), 'local_mode': False}
