"""Bounded input-only feature reconstruction; never loads a corpus by itself.

A caller must authenticate and authorize input rows first. The public unit tests
use synthetic rows and a synthetic extractor. This module does not implement an
archive reader, frozen-model scorer, runtime file canary, or an acceptance job.
"""
import hashlib
import json

class IDAbort(ValueError):
    pass


def reconstruct(rows, allowed_ids, explicitly_denied_ids, extract, journal, *, source_member_sha256):
    """Build one in-memory cache, rejecting unexpected/denied IDs before extraction.

    `extract(answer, document)` implements the source-pinned feature_table API.
    `journal(event, details)` must durably save its record or raise. It receives
    aggregate counts and digests only, never IDs, text, coordinates or features.
    This is not itself a sandbox; only the caller can guard file opens.
    """
    allowed = frozenset(allowed_ids)
    denied = frozenset(explicitly_denied_ids)
    if (not allowed or any(not isinstance(i, str) or not i for i in allowed | denied)
            or allowed & denied or not isinstance(source_member_sha256, str)
            or len(source_member_sha256) != 64
            or any(c not in '0123456789abcdef' for c in source_member_sha256)):
        raise ValueError('exact disjoint nonempty IDs and lowercase source SHA required')
    if not callable(extract) or not callable(journal): raise TypeError('callbacks required')
    seen, cache = set(), {}
    digest = hashlib.sha256()
    journal('features-intent', {'source_member_sha256':source_member_sha256, 'approved_ids':len(allowed),
                                'mixed_feature_cache_opened':False})
    try:
        for row in rows:
            # Do not consult any non-ID fields until membership has been checked.
            if not isinstance(row, dict): raise IDAbort('row is not an object')
            pid = row.get('pair_id')
            if pid in denied or pid not in allowed or pid in seen:
                journal('ABORT-unapproved-or-duplicate-id', {'seen':len(seen), 'rejected':1})
                raise IDAbort('ID outside allowlist, denied or repeated')
            seen.add(pid)
            answer, document = row.get('model_output'), row.get('document_text')
            if not isinstance(answer, str) or not isinstance(document, str): raise ValueError('two text inputs required')
            table, _ = extract(answer, document)
            if not isinstance(table, dict) or not isinstance(table.get('rows'), list): raise ValueError('feature table schema')
            raw = (json.dumps({'pair_id':pid,'table':table}, sort_keys=True, ensure_ascii=True,
                              separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
            digest.update(raw)
            cache[pid] = table
        if seen != allowed:
            journal('ABORT-incomplete-id-set', {'seen':len(seen), 'approved_ids':len(allowed)})
            raise IDAbort('ID set incomplete')
        summary = {'source_member_sha256':source_member_sha256, 'approved_ids':len(allowed),
                   'input_records':len(seen), 'held_records_retained':len(cache),
                   'discarded_train_val_records':0, 'mixed_feature_cache_opened':False,
                   'output_feature_stream_sha256':digest.hexdigest(),
                   'storage':'memory only; digest of ordered canonical JSONL feature tables'}
        journal('features-complete', summary)
        return cache, summary
    except BaseException:
        cache.clear()
        raise
