"""STATUS/HTML derived only from downloaded Actions artifacts with commit/run identity."""
import argparse
import html
import json
from pathlib import Path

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
    for identity_path in sorted(Path(reports).glob("*/_run.json")):
        identity = json.loads(identity_path.read_text(encoding="utf-8"))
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
            put("M9", f"{len(data.get('features', []))}/5 token channels; meaning tests {sum(data.get('meaning_tests', {}).values())}/{len(data.get('meaning_tests', {}))}; 3 neural + 2 explicitly lexical", bool(data.get('all_pass')), run, stage="feature semantics")
        elif name == "model-delivery.json":
            put("M17", f"encoder-bound ensemble head; offline extracted CLI exit{data.get('returncode')}; runtime equality {data.get('same_as_runtime')}", bool(data.get('all_pass')), run, stage="model delivery")
        elif name == "model-eval-report.json":
            model_backend = {'run_url':run['run_url'],'val':data.get('val'),'semantic':data.get('semantic'),
                             'policy':data.get('policy'),'session_targets':data.get('session_targets'),
                             'note':'Explicit model/ensemble backend; not the stdlib lexical default or held acceptance'}
        elif name == "share-calibration.json":
            share_calibration = {'run_url':run['run_url'],'backends':data.get('backends'), 'all_pass':data.get('all_pass'),
                                 'note':data.get('scope')}
            if data.get('backends'):
                figures='; '.join(f"{b} max={e['val_max_error']:.6f}, LOO={e['loo_max_error']:.6f}, groupLOO={e['source_group_loo_max_error']:.6f}"for b,e in data['backends'].items())
                put("M8",figures,bool(data.get('all_pass')),run,stage="synthetic source-mixture validation; NOT AI-origin labels")
        elif name == "exe.json" and "bytes" in data:
            put("M18", f"{data['bytes']} bytes; lexical smoke {'pass' if data['all_pass'] else 'fail'}; deterministic {data.get('deterministic', 'not measured')}; model {'verified' if data.get('model_backend_verified') else 'not verified'}", data["all_pass"], run, partial=not (data.get("deterministic", False) and data.get("model_backend_verified", False)), stage="Windows")
        elif name == "bench.json" and "scenarios" in data:
            benchmark_scenarios.extend(data["scenarios"])
            benchmark_runs.append(run)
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
                     f"Val SpanF1 {m.get('span_level',{}).get('f1')}; tokenFPR {m.get('token_level',{}).get('fpr')}; semantic {semantic.get('passed')}/{semantic.get('total')}. [CI]({model['run_url']}). Held acceptance not performed."]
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
