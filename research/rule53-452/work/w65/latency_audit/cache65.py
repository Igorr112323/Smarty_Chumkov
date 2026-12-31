"""Build-time substitution for two uncompressed sources, without loading Spanver.

Use apply on a dictionary keyed by POSIX paths. The returned dict is independent.
Rebuild manifests after all source transforms. revert reverses these two changes.
"""
import ast
from hashlib import sha256

EV = 'src/spanver/evidence34.py'
FT = 'src/spanver/feat65.py'
MANIFEST = 'SHA256SUMS.txt'
_FEATURE_SOURCE = '6871cc61839818c499795aee3972aa69b3a875c14e63f48868a7db642b966604'
_FUNCTION = {
    'shape': '92a34a07774b035de86d63049f5caab55f87e23550b26c9308c36bab7e4cf5de',
    'fast_vector': '1953c2fe5baaec67b2ff93ab5858f6047eb878a237c96d05495ec612d0f335ce',
    'fast_features': '809bae6ad5a18f49d8717cdb2e79d8ddf3387c19bed5cad45afcdee01cdfb9f1',
    'aligned_spans': 'a9518fb42bca55a7a5e77a22487681a0e5d21c47bd276b7780bab8e5b731f3a4',
}

_SCOPE = '''from contextlib import contextmanager
from contextvars import ContextVar


_active65 = ContextVar("spanver.alignment_scope", default=None)


class _Frame65:
    __slots__ = ("answer", "document", "aligned", "fast")

    def __init__(self, answer, document):
        self.answer, self.document = answer, document
        self.aligned = self.fast = None


@contextmanager
def alignment_scope(answer, document):
    """One synchronous request, with teardown even for copied contexts."""
    frame = _Frame65(answer, document)
    token = _active65.set(frame)
    try:
        yield
    finally:
        frame.aligned = frame.fast = frame.answer = frame.document = None
        _active65.reset(token)


def _bound65(answer, document):
    frame = _active65.get()
    if (frame is not None and frame.answer is not None and frame.answer is answer
            and frame.document is document):
        return frame
    return None


def _aligned65(answer, document, align):
    frame = _bound65(answer, document)
    if frame is None:
        return align(answer, document)
    if frame.aligned is None:
        frame.aligned = align(answer, document)
    return frame.aligned


'''

_FT_EDITS = (
    ('from math import exp, fsum, log\n', 'from math import exp, fsum, log\n' + _SCOPE),
    ('''    index = _Document(document)
    words = index.words(answer, False)
''', '''    frame = _bound65(answer, document)
    if frame is None or frame.aligned is None:
        index = _Document(document)
        words = index.words(answer, False)
    else:
        index = None
        size, rows = frame.aligned
        words = iter(rows)
'''),
    ('''                absent = (*index._vector(0, 0, 0), 0)
''', '''                if index is None:
                    # Zero lexical counts leave the n source keys and the outside key.
                    outside = exp(6)
                    total = size + outside
                    absent = (log(total) - 6*outside/total, 1-outside/total, 0., 1, 0)
                else:
                    absent = (*index._vector(0, 0, 0), 0)
'''),
)

_EV_EDITS = {
    'shape': (
        ('    n, token = align(answer, document)\n',
         '    from .feat65 import _aligned65\n    n, token = _aligned65(answer, document, align)\n'),
    ),
    'aligned_spans': (
        ('    n,points=align(answer,document)\n',
         '    from .feat65 import _aligned65\n    n,points=_aligned65(answer,document,align)\n'),
    ),
    'fast_features': (
        ('    group, units = shape(answer, document)\n', '''    from .feat65 import _bound65
    frame = _bound65(answer, document)
    if frame is not None and frame.fast is not None:
        whole, parts = frame.fast
        return list(whole), [(i, j, list(row)) for i, j, row in parts]
    group, units = shape(answer, document)
'''),
        ('    return vec, candidates', '''    if frame is not None:
        frame.fast = tuple(vec), tuple((i, j, tuple(row)) for i, j, row in candidates)
    return vec, candidates'''),
    ),
}


def _digest(b):
    return sha256(b).hexdigest()


def _replace(source, edits, inverse):
    for old, new in (reversed(edits) if inverse else edits):
        if inverse:
            old, new = new, old
        if source.count(old) != 1:
            raise ValueError('ambiguous or missing patch site')
        source = source.replace(old, new, 1)
    return source


def _feature(raw, inverse):
    original = raw.decode('utf-8')
    output = _replace(original, _FT_EDITS, inverse)
    if _digest((output if inverse else original).encode()) != _FEATURE_SOURCE:
        raise ValueError('unexpected feat65 source')
    ast.parse(output)
    return output.encode()


def _evidence(raw, inverse):
    source = raw.decode('utf-8')
    lines = source.split('\n')
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
             and node.name in _FUNCTION]
    if len(nodes) != len(_FUNCTION) or {node.name for node in nodes} != set(_FUNCTION):
        raise ValueError('unexpected evidence functions')
    # Local function digests are deliberately independent of the fitted parameter table.
    for node in reversed(nodes):
        if node.decorator_list or not isinstance(node, ast.FunctionDef):
            raise ValueError('unexpected decoration')
        a, b = node.lineno - 1, node.end_lineno
        before = '\n'.join(lines[a:b])
        after = _replace(before, _EV_EDITS.get(node.name, ()), inverse)
        plain = after if inverse else before
        if _digest(plain.encode()) != _FUNCTION[node.name]:
            raise ValueError('changed evidence function ' + node.name)
        lines[a:b] = after.split('\n')
    output = '\n'.join(lines)
    ast.parse(output)
    return output.encode()


def _manifest(files):
    return ''.join(_digest(files[key]) + '  ' + key + '\n'
                   for key in sorted(files) if key != MANIFEST).encode('utf-8')


def _transform(files, inverse):
    if EV not in files or FT not in files:
        raise ValueError('two named sources required')
    if MANIFEST in files and files[MANIFEST] != _manifest(files):
        raise ValueError('input manifest is not canonical or outdated')
    out = dict(files)
    out[EV] = _evidence(files[EV], inverse)
    out[FT] = _feature(files[FT], inverse)
    if MANIFEST in files:
        out[MANIFEST] = _manifest(out)
    return out


def apply(files: dict[str, bytes]) -> dict[str, bytes]:
    """Return edited sources. Unrelated members are passed through unchanged."""
    return _transform(files, False)


def revert(files: dict[str, bytes]) -> dict[str, bytes]:
    """Reverse the exact patch. Reject modifications in the replaced functions."""
    return _transform(files, True)
