"""Exact original normalize semantics, not a timing claim or text cache."""
import random
import re
import unicodedata
from spanver import module


def old_normalize(text):
    text=text or ''
    if not unicodedata.is_normalized('NFKC',text):
        text=''.join(unicodedata.normalize('NFKC',c)for c in text)
    text=re.sub(r'\s+',' ',text).translate(module._TRANSLATION)
    return ''.join(c for c in text if unicodedata.category(c)!='Cf').replace('Σ','σ').lower()


def test_safe_fast_path_cannot_include_any_unicode_format_character():
    # Inspect ALL Unicode scalars against the whitelist; NOT a runtime scan.
    for number in range(0x110000):
        char=chr(number)
        if module._FORMAT_SAFE_RE.fullmatch(char):
            assert unicodedata.category(char)!='Cf',hex(number)


def test_normalize_matches_original_for_mixed_unicode_and_composites():
    rng=random.Random(492)
    fixed=['',None,'Учебный текст №8 — исправен.','ΟΣ ΣΟΣ Σ','A\u00adB\u200bC\u2060D\ufeffE',
           'Ё е\u0308 А\u0306 ㍍ Ⅻ ﬃ\t\n«Текст»','\u0600\u061c\u070f\u180e\U000e0001']
    samples=fixed+[''.join(chr(rng.randrange(0x110000))for _ in range(40))for _ in range(300)]
    for text in samples:assert module.normalize(text)==old_normalize(text)
