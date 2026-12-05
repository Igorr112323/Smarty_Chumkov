from tools.audit_coordinate_signatures_v6 import signatures


def test_historical_end_start_plus_len_bug_is_evidenced_not_inferred():
    r = signatures("абв", {"start": 0, "end": 2, "text": "аб"})
    assert r["end_equals_start_plus_annotation_len"] == 1
    assert r["declared_inclusive_but_exclusive_exact_confirmed"] == 1
    assert not r["inclusive_slice_exact"]


def test_length_equality_alone_does_not_justify_repair():
    r = signatures("абв", {"start": 0, "end": 2, "text": "не"})
    assert r["end_equals_start_plus_annotation_len"] == 1
    assert r["neither_convention_matches_source_text"] == 1
    assert not r["declared_inclusive_but_exclusive_exact_confirmed"]


def test_single_character_at_text_end_inclusive_is_already_correct():
    good = signatures("я", {"start": 0, "end": 0, "text": "я"})
    assert good["inclusive_slice_exact"] and not good["exclusive_slice_exact"]
    bad = signatures("я", {"start": 0, "end": 1, "text": "я"})
    assert bad["one_character_off_by_one_confirmed"]


def test_missing_text_is_not_a_successful_slice_check():
    r = signatures("abc", {"start": 0, "end": 1})
    assert r == {"independent_source_span_text_missing": 1}


def test_rufacts_source_units_counted_before_pair_rejection_not_made_boundary_gold():
    from tools.audit_coordinate_signatures_v6 import fact_field_diagnostic
    values = {'unit0': {'range': [0, 1], 'span': 'а'},
              'unit1': {'range': [1, 1], 'span': ''}}
    counts, lengths = fact_field_diagnostic(values, 'аб')
    assert counts['decoded_raw_units'] == 2 and lengths == [1, 0]
    assert counts['coordinate_and_independent_text_valid_units'] == 1
    assert counts['coordinate_or_independent_text_invalid_units'] == 1


def test_rufacts_invalid_strings_stay_uninterpreted_not_evaluated_or_assumed_clean():
    from tools.audit_coordinate_signatures_v6 import fact_field_diagnostic
    counts, lengths = fact_field_diagnostic("{'unit0': {'range': [0, 1], 'span': 'а'}}", 'аб')
    assert counts['unparseable_fact_field'] == 1
    assert not counts['decoded_raw_units'] and lengths == []
