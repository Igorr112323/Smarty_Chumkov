"""CI inventory of proposed RAGTruth_ru source; no training or protected reads."""
from collections import Counter
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.data_quality import document_keys
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_approved_freeze


def main():
    frozen, approval = load_approved_freeze()
    opaque = json.loads((ROOT/'data/protected_fingerprints.json').read_text())
    blocked = set().union(*(set(role['document_keys']) for role in opaque['roles'].values()))
    files = {}
    for name in ('ragtruth_ru.jsonl', 'ragtruth_ru_negative.jsonl'):
        path = ROOT/'Dataset/RAGTruth_ru'/name
        counts = Counter(); types = Counter()
        with path.open(encoding='utf-8') as handle:
            for line in handle:
                row = json.loads(line); counts['pairs'] += 1
                counts['opaque_protected_or_val_document_overlap'] += int(bool(document_keys(row) & blocked))
                text = row['model_output']
                for s in row.get('spans', []):
                    counts['spans'] += 1; types[s.get('type', s.get('label_type', 'unspecified'))] += 1
                    left, right = s.get('start'), s.get('end')
                    valid = type(left) is int and type(right) is int and 0 <= left <= right < len(text)
                    counts['invalid_coordinates'] += int(not valid)
                    if valid and 'text' in s:
                        counts['span_text_mismatch'] += int(s['text'] != text[left:right+1])
        files[str(path.relative_to(ROOT))] = {'sha256': sha256(path), 'counts': dict(counts), 'span_types': dict(types)}
    report = {'provenance': provenance(), 'scope': 'proposed train-source inventory only; no model fit or held text read',
              **approval, 'sources': files, 'source_in_approved_registry': all(n in frozen['source_sha256'] for n in files),
              'training_extension_promoted': False, 'manually_verified_russian_labels': False,
              'reason': 'Current approved manifest does not include these files. Russian text is machine-translated; coordinate transfer is not manual semantic verification. A versioned CI-approved train-only extension is required before training, not bypassing the registry.'}
    write_json(ROOT/'out/decoder/training-source-audit.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
