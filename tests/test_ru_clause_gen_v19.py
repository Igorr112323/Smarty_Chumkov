"""Synthetic unit tests for v19 assembly/indexing, NOT a corpus acceptance run.

The former tests opened Dataset/ and legacy artifacts during ordinary pytest.
Full active-dataset QC belongs to journaled freeze/acceptance, not this suite.
"""
import copy
from pathlib import Path

import pytest

from spanver.qc import inspect as qc_inspect
from spanver.types import TYPE_KEYS
from tools import gen_ru_clause_v19 as gen

BASE = [
    "В учебной мастерской собирают деревянные макеты для занятий.",
    "На рабочем столе лежат листы белой бумаги и простые карандаши.",
]
SHORT = "Сова принесла медный ключ."
CLAUSE = "На обратной стороне модели нарисован зелёный воздушный шар."
WHOLE = "В вымышленном саду распустились серебряные цветы. Над дорожкой кружатся бумажные бабочки."


def synthetic_pair(index, base_sentences, insertions):
    answer, spans = gen.insert_clauses_into_sents(base_sentences, [
        (slot, text, "synthetic-donor", position, {"stem_overlap": 0.0, "ngram_overlap": 0.0})
        for slot, text, position in insertions
    ])
    base = {"document_text": " ".join(BASE), "base_corpus": "synthetic-base",
            "domain": "unit-fixture", "base_id": f"synthetic-{index}"}
    return gen.make_pair_record(index, base, answer, spans, "synthetic-unit", ["synthetic-donor"], 0.0)


@pytest.mark.parametrize("sentences,insertions,styles", [
    ([], [(0, WHOLE, "start")], ["whole"]),
    (BASE, [(0, SHORT, "start")], ["short"]),
    (BASE, [(1, CLAUSE, "middle")], ["clause"]),
    (BASE, [(0, SHORT, "start"), (2, CLAUSE, "end")], ["short", "clause"]),
    (BASE, [], []),
])
def test_assembly_preserves_schema_exact_inclusive_slices_and_qc(sentences, insertions, styles):
    pair = synthetic_pair(1, sentences, insertions)
    report = qc_inspect([pair])
    assert report["ok"] and report["coverage"] == 1.0
    assert report["out_of_bounds"] == report["span_text_mismatch"] == report["overlaps"] == report["nested"] == 0
    assert pair["clean"] == (not pair["spans"])
    assert pair["split"] == "train" and pair["label_source"] == "programmatic_clause_v19"
    assert [span["style"] for span in pair["spans"]] == styles
    for span in pair["spans"]:
        assert 0 <= span["start"] <= span["end"] < len(pair["model_output"])
        assert pair["model_output"][span["start"]:span["end"] + 1] == span["text"]
        assert span["type"] in TYPE_KEYS and span["donor_corpus"] != pair["base_corpus"]
        assert 0.75 <= span["risk"] <= 1.0 and 0.80 <= span["confidence"] <= 1.0


def test_internal_integrity_detects_duplicate_donors_and_cross_corpus_violation():
    first = synthetic_pair(1, BASE, [(1, CLAUSE, "middle")])
    second = copy.deepcopy(first)
    second["pair_id"] = "synthetic-copy"
    second["spans"][0]["donor_corpus"] = second["base_corpus"]
    result = gen.verify_internal_integrity([first, second])
    assert result["duplicate_documents"] == result["duplicate_answers"] == result["duplicate_donor_spans"] == 1
    assert result["cross_corpus_violations"] == 1
    assert result["missing_required_span_fields"] == 0


def test_blacklist_index_uses_only_in_memory_synthetic_documents(tmp_path, monkeypatch):
    reference = "В отдельном вымышленном описании находится красная башня с круглым окном."
    seen = []
    def fixture_gold(directory, _options):
        assert Path(directory) == tmp_path
        seen.append(directory)
        return [{"document_text": reference}]
    monkeypatch.setattr(gen, "build_gold", fixture_gold)
    blacklist = gen.RusHalluBlacklist(tmp_path)
    assert seen == [tmp_path]
    assert blacklist.overlaps_document(reference)
    assert blacklist.overlaps_clause(reference)
    pair = synthetic_pair(1, BASE, [(1, CLAUSE, "middle")])
    result = gen.verify_zero_overlap([pair], blacklist)
    assert result["doc_overlap"] == 0
    assert result["rushallu_gold_docs_checked"] == 1 and result["rushallu_unlabeled_docs_checked"] == 0
    pair["document_text"] = reference
    result = gen.verify_zero_overlap([pair], blacklist)
    assert result["by_full_doc_sha256"] == result["by_subdoc_sha256"] == result["by_prefix_100"] == result["by_word_8gram"] == 1
    assert result["doc_overlap"] > 0


def test_style_summary_and_oracles_on_exact_synthetic_sentence_boundaries():
    pairs = [synthetic_pair(1, [], [(0, WHOLE, "start")]),
             synthetic_pair(2, BASE, [(1, CLAUSE, "middle")]),
             synthetic_pair(3, BASE, [(0, SHORT, "start")])]
    summary = gen.summarize_style_and_oracles(pairs, run_lexical_baseline=False)
    assert summary["n_pairs"] == summary["n_spans"] == 3
    assert all(summary["style_distribution"][style]["count"] == 1 for style in ("whole", "clause", "short"))
    # Only oracle mechanics on explicit synthetic gold, never product recall.
    assert summary["oracle_ceiling"]["oracle_candidate_multi"]["span_f1"] == 1.0
    assert summary["oracle_ceiling"]["oracle_token_snap_expand"]["span_f1"] == 1.0


def test_non_confirmation_heuristic_rejects_known_supported_synthetic_sentence():
    document = " ".join(BASE)
    ok, details = gen.check_unconfirmed(BASE[0], document, document,
                                       gen.content_stems(document), gen.ngram_set(document), set(), set())
    assert not ok and details["reason"] == "stem_overlap"
