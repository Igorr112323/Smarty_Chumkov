"""STATUS/HTML derived only from downloaded Actions artifacts with commit/run identity."""
import argparse
import html
import json
import math
from pathlib import Path

FEATURE_NAMES = ["doc_attention_share", "attention_entropy", "cos_proximity", "doc_overlap", "uncertainty"]
MEANING_TESTS = {
    "test_overlap_is_per_word_not_number_missing_or_substring",
    "test_uncertainty_marks_only_cue_tokens_including_multiword_cues",
    "test_subwords_receive_their_own_word_support_not_a_fragment_constant",
    "test_attention_semantics_uniform_vs_concentrated_and_full_answer_windows",
}
MODEL_LEVELS = (
    ("span", "span_level"), ("token", "token_level"),
    ("pair", "pair_existence"), ("fragment", "fragment_candidate_level"),
)


def feature_semantics_accepted(data):
    tests = data.get("meaning_tests", {})
    return (data.get("all_pass") is True and data.get("feature_schema_version") == "token-five-v2"
            and data.get("features") == FEATURE_NAMES and set(tests) == MEANING_TESTS
            and all(tests[name] is True for name in MEANING_TESTS)
            and data.get("transformer_channels") == FEATURE_NAMES[:3]
            and data.get("lexical_per_token_channels") == FEATURE_NAMES[3:])


def model_delivery_accepted(data):
    digests = (data.get(key) for key in ("source_package_sha256", "head_sha256", "weights_sha256"))
    return (data.get("all_pass") is True and type(data.get("returncode")) is int and data["returncode"] == 0
            and data.get("backend") == "ensemble"
            and all(data.get(key) is True for key in ("same_as_runtime", "outside_checkout", "network_denied"))
            and all(isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef") for value in digests))


def source_curves_accepted(data):
    backends = data.get("backends", {})
    return (data.get("all_pass") is True and set(backends) == {"lexical", "model"}
            and all(result.get("all_pass") is True
                    and all(type(result.get(field)) in (int, float)
                            and math.isfinite(result[field]) and 0.0 <= result[field] <= .15
                            for field in ("val_max_error", "loo_max_error", "source_group_loo_max_error"))
                    for result in backends.values()))

CONTRACT_SHARE_CHECKS = {
    'exact_ci_config', 'config_sha', 'original_source', 'independent_fits',
    'lexical_only_contract', 'no_ai_origin_claim', 'model_estimator_not_shipped',
    'original_signal_source_sha', 'signal_fit_prediction_ast_unchanged', 'approved_data_sha',
    'same_val_raw_and_predictions_as_original_ci', 'both_backends_same_lexical_contract',
    'val_max_error', 'model_contract_max_error', 'leave_one_mixture_out',
    'leave_one_source_group_out', 'empty_both_backends',
}


def contract_share_accepted(data):
    """User-approved restricted M8: lexical synthetic estimator in both routes.

    A calibration-only fit, missing rows/provenance or a green generic all_pass
    cannot stand in for the actual delivered runtime verification.
    """
    values = ('val_max_error', 'model_contract_max_error', 'loo_max_error', 'source_group_loo_max_error')
    checks = data.get('checks', {})
    rows = data.get('validation', [])
    source = data.get('calibration_source', {})
    digest = data.get('config_sha256', '')
    quarters = {0., .25, .5, .75, 1.}
    groups = {row.get('group') for row in rows}
    return (data.get('all_pass') is True and data.get('contract_estimator') == 'lexical'
            and data.get('model_estimator_status') == 'experimental_not_shipped'
            and CONTRACT_SHARE_CHECKS <= set(checks) and all(checks[key] is True for key in CONTRACT_SHARE_CHECKS)
            and all(type(data.get(key)) in (float, int) and math.isfinite(data[key]) and 0. <= data[key] <= .15 for key in values)
            and len(digest) == 64 and set(digest) <= set('0123456789abcdef')
            and str(source.get('run_id', '')).isdecimal() and len(source.get('sha', '')) == 40
            and source.get('run_url') == 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/' + str(source.get('run_id'))
            and len(rows) == 30 and len(groups) == 6 and None not in groups
            and all({row.get('target') for row in rows if row.get('group') == group} == quarters for group in groups)
            and all(row.get('accepted') is True and row.get('model_status') == 'experimental_not_shipped'
                    and type(row.get('lexical')) in (int, float) and type(row.get('model_contract')) in (int, float)
                    and row['lexical'] == row['model_contract'] and math.isfinite(row['lexical'])
                    and abs(row['lexical']-row['target']) <= .15 for row in rows))


TARGETS = {
    "M1": "span F1 ≥ 0.55", "M2": "token F1 ≥ 0.58", "M3": "answer F1 ≥ 0.65",
    "M4": "token FPR ≤ 0.35", "M5": "answer FPR ≤ 0.30", "M6": "fragment FPR ≤ 0.20",
    "M7": "semantic 32/32", "M8": "calibration max/LOO ≤ 0.15", "M9": "5 honest per-token features",
    "M10": "1k, both backends ≤ 0.025 s", "M11": "50k, both backends ≤ 0.8 s", "M12": "2M scenarios, both backends ≤ 45 s",
    "M13": "2M+1 → 4xx", "M14": "wrong type → controlled 4xx", "M15": "monotonic confidence",
    "M16": "ZIP ≤ 600000 bytes, deterministic + SHA + retrain cycle", "M17": "model_head + clean-clone model CLI",
    "M18": "Windows exe ≤ 9000000 bytes, deterministic + smoke", "M19": "strict QC + disjoint frozen active data",
    "M20": "all documentation figures from CI",
}


def evidence(reports, sha):
    rows = []
    # GitHub IDs are numeric, not lexicographic (run 10 is newer than run 9).
    identities = [(path, json.loads(path.read_text(encoding="utf-8")))
                  for path in Path(reports).glob("*/_run.json")]
    def run_order(item):
        run_id = str(item[1].get("run_id", item[0].parent.name))
        return int(run_id) if run_id.isdecimal() else -1
    for identity_path, identity in sorted(identities, key=run_order):
        url = identity.get("run_url", "")
        if identity.get("head_sha") != sha or not url.startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"):
            continue
        for path in sorted(identity_path.parent.rglob("*.json")):
            if path == identity_path or path.name == "protected_fingerprints.json":
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                continue
            if not isinstance(data, dict):
                continue
            if data.get("provenance", {}).get("sha") not in (None, sha):
                continue
            rows.append((path.name, data, identity))
    return rows


def render(reports, sha, out):
    rows = {metric: {"metric": metric, "target": target, "current": "not measured by CI for this commit", "status": "NOT VERIFIED", "run_url": None, "closed": False} for metric, target in TARGETS.items()}
    measurements = evidence(reports, sha)
    candidate_training = None
    encoder_training = None
    benchmark_scenarios = []
    benchmark_runs = []
    model_backend = None
    model_evaluations = []
    delivered_head_sha = None
    share_calibration = None

    def put(metric, current, passed, run, *, partial=False, stage="acceptance"):
        rows[metric].update(current=current, status=("PARTIAL" if partial and passed else "PASS" if passed else "FAIL") + f" ({stage})", run_url=run["run_url"], closed=passed and not partial and run["conclusion"] == "success")

    for name, data, run in measurements:
        if name in {"val.json", "held.json"} and data.get("protocol_version") == "1.0.0" and "target_status" in data:
            is_held = name == "held.json" and data.get("acceptance") is True
            if not is_held and any(row["metric"] == "M1" and row["status"].endswith("(held)") for row in rows.values()):
                continue
            specs = (("M1", "span_level", "f1", "M1_span_f1"), ("M2", "token_level", "f1", "M2_token_f1"), ("M3", "pair_existence", "f1", "M3_pair_f1"), ("M4", "token_level", "fpr", "M4_token_fpr"), ("M5", "pair_existence", "fpr", "M5_pair_fpr"), ("M6", "fragment_candidate_level", "fpr", "M6_fragment_fpr"))
            for metric, level, field, check in specs:
                put(metric, f"{data[level][field]:.6f}", bool(data["target_status"]["checks"][check]), run, partial=not is_held, stage="held" if is_held else "val only; not closed")
        elif name == "semantic.json" and "passed" in data:
            put("M7", f"{data['passed']}/{data['total']}; clean {data['clean_passed']}/{data['clean_total']}; errors {data['errors_caught']}/{data['error_total']}", data["all_pass"], run)
        elif name == "qc.json" and "datasets" in data:
            is_acceptance = "held" in data["datasets"]
            if not is_acceptance and rows["M19"].get("has_protected_qc"):
                continue
            # Coordinate/split QC alone cannot attest semantic truth or clean
            # runtime-model lineage, even in a green protected structural run.
            put("M19", "strict QC " + ("pass" if data["all_pass"] else "fail") + "; " + ", ".join(f"{role}: {info['pairs']} pairs" for role, info in sorted(data["datasets"].items())), data["all_pass"], run, partial=True, stage="structural data only")
            rows["M19"]["has_protected_qc"] = is_acceptance
        elif name == "verification.json" and "pin" in data:
            put("M16", f"ZIP {data['bytes']} bytes; SHA/pin {'match' if data['checks']['pin'] else 'mismatch'}; full runtime retrain not verified", data["all_pass"], run, partial=True, stage="packaging")
        elif name == "training-verification.json" and data.get("all_pass") is True:
            if (run["conclusion"] == "success" and data.get("deterministic") is True
                    and data.get("runtime_promoted") is False and data.get("held_inference_authorized") is False):
                candidate_training = run
        elif name == "encoder-training-verification.json" and data.get("all_pass") is True:
            if (run["conclusion"] == "success" and data.get("deterministic") is True
                    and data.get("saved_checkpoint_validation_recomputed") is True
                    and all(data.get(flag) is False for flag in ("runtime_promoted", "complete_runtime_provenance", "held_inference_authorized", "protected_data_used_for_selection"))):
                encoder_training = run
        elif name == "span-calibration.json" and "calibration" in data:
            put("M15", f"monotonic {data.get('monotonic')}; high-risk nonzero {data.get('high_risk_nonzero')}; "
                f"val spans {data['calibration']['val_observations']}; empirical train/val lexical calibration, not model/ai_share",
                bool(data.get('all_pass')), run, partial=True, stage="fresh lexical confidence")
        elif name == "feature-semantics.json":
            put("M9", f"{len(data.get('features', []))}/5 token channels; meaning tests {sum(value is True for value in data.get('meaning_tests', {}).values())}/{len(data.get('meaning_tests', {}))}; 3 neural + 2 explicitly lexical", feature_semantics_accepted(data), run, stage="feature semantics")
        elif name == "model-delivery.json":
            accepted = model_delivery_accepted(data)
            put("M17", f"encoder-bound ensemble head; offline extracted CLI exit{data.get('returncode')}; runtime equality {data.get('same_as_runtime')}", accepted, run, stage="model delivery")
            delivered_head_sha = data.get('head_sha256') if accepted else None
        elif name == "model-eval-report.json":
            model_evaluations.append({'run_url':run['run_url'],'head_sha256':data.get('head_sha256'),
                                      'val':data.get('val'),'semantic':data.get('semantic'),
                                      'policy':data.get('policy'),'session_targets':data.get('session_targets'),
                                      'note':'Explicit model/ensemble backend; not the stdlib lexical default or held acceptance'})
        elif name == "share-calibration.json":
            share_calibration = {'run_url':run['run_url'],'backends':data.get('backends'), 'all_pass':data.get('all_pass'),
                                 'note':data.get('scope')}
            if data.get('backends'):
                figures='; '.join(f"{b} max={e['val_max_error']:.6f}, LOO={e['loo_max_error']:.6f}, groupLOO={e['source_group_loo_max_error']:.6f}"for b,e in data['backends'].items())
                put("M8",figures,source_curves_accepted(data),run,partial=True,stage="synthetic source-mixture experiment; runtime curve delivery separate; NOT AI-origin labels")
        elif name == 'contract-share-verification.json':
            accepted = contract_share_accepted(data)
            share_calibration = {'run_url': run['run_url'], 'contract_estimator': data.get('contract_estimator'),
                                 'model_estimator_status': data.get('model_estimator_status'),
                                 'config_sha256': data.get('config_sha256'), 'all_pass': accepted, 'note': data.get('scope')}
            figures = '; '.join(f"{key}={data.get(key)}" for key in ('val_max_error', 'model_contract_max_error', 'loo_max_error', 'source_group_loo_max_error'))
            put('M8', 'lexical estimator in BOTH backends; ' + figures, accepted, run,
                stage='user-approved synthetic sentence-source scope; NOT authorship; model estimator NOT accepted')
        elif name == "exe.json" and "bytes" in data:
            put("M18", f"{data['bytes']} bytes; lexical smoke {'pass' if data['all_pass'] else 'fail'}; deterministic {data.get('deterministic', 'not measured')}; model {'verified' if data.get('model_backend_verified') else 'not verified'}", data["all_pass"], run, partial=not (data.get("deterministic", False) and data.get("model_backend_verified", False)), stage="Windows")
        elif name == "bench.json" and "scenarios" in data:
            benchmark_scenarios.extend(data["scenarios"])
            benchmark_runs.append(run)
    if model_evaluations:
        # A fresh training candidate may be newer than the delivered head. Do
        # not label its metrics as delivered merely because the code SHA agrees.
        matching = [item for item in model_evaluations if delivered_head_sha and item['head_sha256'] == delivered_head_sha]
        model_backend = dict((matching or model_evaluations)[-1], delivery_verified=bool(matching))
    # Separate speed jobs publish independent reports. Never let the last
    # report overwrite the other backend or turn a lexical pass into M10-M12.
    if benchmark_runs:
        run = next((item for item in benchmark_runs if item["conclusion"] != "success"), benchmark_runs[-1])
        for metric, size in (("M10", 1000), ("M11", 50000), ("M12", 2000000)):
            cells = [row for row in benchmark_scenarios if (row["answer_chars"] == size and row["document_chars"] < 2000000) or (size == 2000000 and row["document_chars"] == 2000000)]
            if not cells:
                continue
            current = "; ".join(f"{row['backend']}/{row['scenario']}: " + (f"{row['max_seconds']:.6f} s" if row.get("status") == "measured" else row["status"]) for row in cells)
            enough = {row["backend"] for row in cells} == {"lexical", "model"}
            put(metric, current, enough and all(row.get("passed", False) for row in cells), run, stage="speed")
    if candidate_training:
        if rows["M16"]["status"] == "NOT VERIFIED":
            put("M16", "lexical candidate repeat verified; package and full runtime retrain not verified", True, candidate_training, partial=True, stage="candidate training")
        else:
            rows["M16"]["current"] += "; lexical candidate repeat verified (not full runtime)"
        rows["M16"]["candidate_run_url"] = candidate_training["run_url"]
    if encoder_training:
        if rows["M16"]["status"] == "NOT VERIFIED":
            put("M16", "scratch encoder component repeat verified; package and full runtime retrain not verified", True, encoder_training, partial=True, stage="encoder component")
        else:
            rows["M16"]["current"] += "; scratch encoder component repeat verified (not full runtime)"
        rows["M16"]["encoder_run_url"] = encoder_training["run_url"]
    output = Path(out)
    output.mkdir(parents=True, exist_ok=True)
    report = {"source_sha": sha, "model_backend": model_backend, "share_calibration": share_calibration, "all_closed": all(row["closed"] for row in rows.values()), "metrics": list(rows.values()), "policy": "no run identity = no measurement; val is never held acceptance; no numbers imported from archived reports"}
    (output / "status.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown = ["# Проект 117812 — подтверждённое состояние", "", f"Снимок исходного кода: `{sha}`. Это snapshot CI, а не обещание достижения целей.", "", "Числа ниже взяты только из Actions-артефактов этого SHA. NOT VERIFIED означает отсутствие подтверждения, не успех. Val не закрывает held-метрики. Архивные отчёты не являются актуальной сдачей.", "", "| Метрика | Цель | CI-результат | Статус | Run |", "|---|---|---|---|---|"]
    for row in rows.values():
        link = f"[Actions]({row['run_url']})" if row["run_url"] else "—"
        if row.get("candidate_run_url"):
            link += f" · [candidate]({row['candidate_run_url']})"
        if row.get("encoder_run_url"):
            link += f" · [encoder]({row['encoder_run_url']})"
        markdown.append(f"| {row['metric']} | {row['target']} | {row['current']} | {row['status']} | {link} |")
    if model_backend:
        model=model_backend
        m=model.get('val') or {}
        semantic=model.get('semantic') or {}
        markdown += ['', '## Explicit model/ensemble backend (not lexical default)', '',
                     f"Val SpanF1 {m.get('span_level',{}).get('f1')}; tokenFPR {m.get('token_level',{}).get('fpr')}; semantic {semantic.get('passed')}/{semantic.get('total')}. [CI]({model['run_url']}). Delivered-head SHA match: {model['delivery_verified']}. Held acceptance not performed.",
                     '', '| Level (val) | TP | FP | FN | TN | F1 | FPR |', '|---|---:|---:|---:|---:|---:|---:|']
        for label, key in MODEL_LEVELS:
            values = m.get(key, {})
            markdown.append('| ' + label + ' | ' + ' | '.join(str(values.get(field)) for field in ('tp', 'fp', 'fn', 'tn', 'f1', 'fpr')) + ' |')
        markdown += ['', 'Session targets: `' + json.dumps(model.get('session_targets'), sort_keys=True) + '`.']
    (output / "STATUS.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    html_rows = []
    for row in rows.values():
        link = f'<a href="{html.escape(row["run_url"], quote=True)}">Actions</a>' if row["run_url"] else "—"
        if row.get("candidate_run_url"):
            link += f' · <a href="{html.escape(row["candidate_run_url"], quote=True)}">candidate</a>'
        if row.get("encoder_run_url"):
            link += f' · <a href="{html.escape(row["encoder_run_url"], quote=True)}">encoder</a>'
        cells = "".join(f"<td>{html.escape(str(row[key]))}</td>" for key in ("metric", "target", "current", "status"))
        html_rows.append(f"<tr>{cells}<td>{link}</td></tr>")
    page = '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>117812 · CI evidence</title><style>body{font:15px system-ui;margin:2rem;color:#14202b}table{border-collapse:collapse}td,th{border:1px solid #cad3dc;padding:.65rem;text-align:left}tr:nth-child(even){background:#f1f5f9}code{overflow-wrap:anywhere}</style><h1>Проект 117812 · CI evidence</h1><p>Source SHA: <code>' + html.escape(sha) + '</code></p><p>Val is not held acceptance. Missing evidence is not a pass.</p><table><thead><tr><th>Метрика</th><th>Цель</th><th>Сейчас</th><th>Статус</th><th>Run</th></tr></thead><tbody>' + "".join(html_rows) + '</tbody></table></html>'
    if model_backend:
        model = model_backend
        matrix_rows = []
        for label, key in MODEL_LEVELS:
            values = (model.get('val') or {}).get(key, {})
            matrix_rows.append('<tr><td>' + label + '</td>' + ''.join('<td>' + html.escape(str(values.get(field))) + '</td>' for field in ('tp', 'fp', 'fn', 'tn', 'f1', 'fpr')) + '</tr>')
        semantic = model.get('semantic') or {}
        details = ('<h2>Explicit model/ensemble backend (not lexical default)</h2>'
                   '<p>Val only, not held acceptance. Semantic ' + html.escape(str(semantic.get('passed'))) + '/' + html.escape(str(semantic.get('total')))
                   + '. <a href="' + html.escape(model['run_url'], quote=True) + '">CI</a>. Delivered-head SHA match: ' + str(model['delivery_verified']) + '.</p>'
                   '<table><thead><tr><th>Level (val)</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th><th>F1</th><th>FPR</th></tr></thead><tbody>'
                   + ''.join(matrix_rows) + '</tbody></table><p>Session targets: <code>'
                   + html.escape(json.dumps(model.get('session_targets'), sort_keys=True)) + '</code></p>')
        page = page.replace('</html>', details + '</html>')
    (output / "index.html").write_text(page + "\n", encoding="utf-8")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports", default="out/ci-evidence")
    parser.add_argument("--sha", required=True)
    parser.add_argument("--out", default="out/dashboard")
    args = parser.parse_args(argv)
    render(args.reports, args.sha, args.out)


if __name__ == "__main__":
    main()
