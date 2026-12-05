"""CI inventory of proposed RAGTruth_ru source; no training or protected reads.

Coordinate compatibility, algorithmic flags and manual Russian-label review are
separate claims. A missing span.text is NOT a successful equality check.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.data_quality import document_keys
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_approved_freeze


def inventory(path, blocked):
    counts, types, methods, sources = Counter(), Counter(), Counter(), Counter()
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            row = json.loads(line); counts['pairs'] += 1
            counts['pairs_with_spans'] += bool(row.get('spans'))
            counts['opaque_protected_or_val_document_overlap'] += int(bool(document_keys(row) & blocked))
            sources[str(row.get('source', row.get('source_dataset', 'unspecified')))] += 1
            text = row['model_output']
            for span in row.get('spans', []):
                counts['spans'] += 1
                types[span.get('type', span.get('label_type', 'unspecified'))] += 1
                left, right = span.get('start'), span.get('end')
                valid = type(left) is int and type(right) is int and 0 <= left <= right < len(text)
                counts['invalid_coordinates'] += int(not valid)
                counts['span_text_present'] += int('text' in span)
                counts['span_text_missing'] += int('text' not in span)
                counts['algorithmic_verified_flag_true'] += int(span.get('verified') is True)
                methods[str(span.get('method', 'not_recorded'))] += 1
                if valid:
                    counts['inclusive_nonempty_slices'] += bool(text[left:right+1])
                    counts['whole_response_spans'] += left == 0 and right == len(text)-1
                    if 'text' in span:
                        counts['span_text_equality_checks'] += 1
                        counts['span_text_mismatch'] += span['text'] != text[left:right+1]
    return {'sha256': sha256(path), 'counts': dict(counts), 'span_types': dict(types),
            'alignment_methods': dict(methods), 'source_fields': dict(sources)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        parser.error('CI-only proposed-source audit; no protected context')
    frozen, approval = load_approved_freeze()
    opaque = json.loads((ROOT/'data/protected_fingerprints.json').read_text())
    blocked = set().union(*(set(role['document_keys']) for role in opaque['roles'].values()))
    files = {}
    for name in ('ragtruth_ru.jsonl', 'ragtruth_ru_negative.jsonl'):
        path = ROOT/'Dataset/RAGTruth_ru'/name
        files[str(path.relative_to(ROOT))] = inventory(path, blocked)
    readme = ROOT/'Dataset/RAGTruth_ru/README.md'
    admitted = all(n in frozen['source_sha256'] for n in files)
    report = {'provenance': provenance(),
        'scope': 'proposed train-source inventory only; no fit, no held text, no registry modification',
        **approval, 'sources': files, 'source_in_approved_registry': admitted,
        'provenance_evidence': {
            'readme_sha256': sha256(readme),
            'upstream_as_documented': 'ParticleMedia/RAGTruth, English manual annotations; README claims MIT',
            'translation_as_documented': 'Google Translate en->ru; piecewise reconstruction around English spans; README date2026-11-15',
            'end_convention_as_documented': 'Russian start/end inclusive; English end exclusive',
            'manual_russian_review': 'README explicitly says machine translation, NOT human-verified Russian text',
            'producer_note': 'A source README is provenance evidence, not a signed replayable translation manifest or registry approval'},
        'coordinate_scope': 'Bounds/nonempty inclusive slices are checked. Equality is checked only where independent span.text exists; absent text is counted, not silently verified. Translation-label semantics require separate review.',
        'training_extension_promoted': False, 'manually_verified_russian_labels': False,
        'decision': 'REFUSE_UNAPPROVED_SOURCE',
        'reason': 'RAGTruth_ru is machine-translated transferred annotation, not 12k human-verified Russian spans; absent from approved registry. Coordinate compatibility/opaque overlap alone do not authorize training. Continue approved-train synthetic augmentation instead.'}
    write_json(ROOT/'out/decoder/training-source-audit.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
