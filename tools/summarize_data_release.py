"""Generate the data-freeze README only from pinned, hashed Actions evidence."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import sha256


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", default="data")
    args = parser.parse_args(argv)
    directory = Path(args.directory)
    evidence = json.loads((directory / "freeze_evidence.json").read_text(encoding="utf-8"))
    if set(evidence["files_sha256"]) != {"frozen_manifest.json", "protected_fingerprints.json", "qc.json"}:
        raise ValueError("only allowlisted public freeze metadata may be opened")
    for name, digest in evidence["files_sha256"].items():
        if sha256(directory / name) != digest:
            raise ValueError(f"pinned CI evidence SHA mismatch: {name}")
    if evidence.get("conclusion") != "success" or not evidence.get("run_url", "").startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"):
        raise ValueError("successful project CI evidence required")
    manifest = json.loads((directory / "frozen_manifest.json").read_text(encoding="utf-8"))
    qc = json.loads((directory / "qc.json").read_text(encoding="utf-8"))
    lines = ["# Data registry — CI freeze", "", "Автоматически создано `tools/summarize_data_release.py`; числа не редактировать вручную.", "", f"Версия: `{manifest['version']}`. [Acceptance run]({evidence['run_url']}), source `{evidence['head_sha']}`.", "", "Это структурный QC, не семантическая приёмка модели и не заявление о ручной проверке синтетики. Все исходные наблюдения held сохранены; positive annotation aggregation P1 раскрывается ниже.", "", "| Split | Пар | Спанов | Нормализованных повторов | QC |", "|---|---:|---:|---:|---|"]
    for role, result in qc["datasets"].items():
        lines.append(f"| {role} | {result['pairs']} | {result['spans']} | {result['normalized_input_repeats']} | {'pass' if result['ok'] else 'FAIL'} |")
    lines += ["", f"Карантин train: **{manifest['quarantine_count']}** наблюдений. Причины и SHA — в manifest/артефактах run. Пересечения между splits:", "", "| Пара splits | Document keys | Pair IDs | Document+answer |", "|---|---:|---:|---:|"]
    for row in qc["isolation"]["comparisons"]:
        lines.append(f"| {row['left']} / {row['right']} | {row['document_key_intersection']} | {row['pair_id_intersection']} | {row['document_answer_intersection']} |")
    lines += ["", "Число наблюдений, затронутых P1: `" + json.dumps(manifest["positive_annotation_reconciliations"], ensure_ascii=False, sort_keys=True) + "`.", "", "## SHA-256 выходов", "", "| Файл | SHA-256 |", "|---|---|"]
    for name, info in manifest["outputs"].items():
        lines.append(f"| {name} | `{info['sha256']}` |")
    lines += ["", "В Git хранятся только публичные fingerprints, SHA-manifest, QC и run identity. JSONL выходы — CI artifacts; защищённый held не загружается для разработки.", "", "Development-команда без чтения held:", "", "```sh", "python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data", "```", "", "Старые модели **не** становятся чистыми после фильтрации данных. Следующий gate — независимая semantic acceptance и переобучение только на этом train/val registry."]
    access_evidence_path = directory / "access_evidence.json"
    if access_evidence_path.exists():
        access_evidence = json.loads(access_evidence_path.read_text(encoding="utf-8"))
        if set(access_evidence["files_sha256"]) != {"access-audit.json"}:
            raise ValueError("only public access-audit.json may be opened")
        for name, digest in access_evidence["files_sha256"].items():
            if sha256(directory / name) != digest:
                raise ValueError(f"pinned access evidence SHA mismatch: {name}")
        audit = json.loads((directory / "access-audit.json").read_text(encoding="utf-8"))
        source = audit.get("provenance", {})
        expected_outputs = {name: info["sha256"] for name, info in manifest["outputs"].items()}
        if (access_evidence.get("conclusion") != "success" or audit.get("all_pass") is not True
                or source.get("sha") != access_evidence.get("head_sha")
                or source.get("run_url") != access_evidence.get("run_url")
                or access_evidence.get("verified_frozen_outputs_sha256") != expected_outputs):
            raise ValueError("successful same-output CI access verification required")
        lines += ["", "## Проверка protected-access journal", "",
                  f"[Structural-only verification run]({source['run_url']}), source `{source['sha']}`.", "",
                  f"`protected-access-v2`: intent **{audit['intent_count']}**, authorized **{audit['authorized_count']}**, audit **pass**; выходные SHA совпали с утверждённым freeze.", "",
                  "Intent сохраняется через flush/fsync до открытия для SHA; порядок дополнительно проверяется синтетическими regression-тестами. Прежние журналы, записанные после SHA, не подтверждают log-before-hash задним числом. Это не приёмка модели и не разрешение использовать held для настройки."]
    training_evidence_path = directory / "training_evidence.json"
    if training_evidence_path.exists():
        training_evidence = json.loads(training_evidence_path.read_text(encoding="utf-8"))
        if set(training_evidence["files_sha256"]) != {"lexical_candidate_verification.json"}:
            raise ValueError("only public lexical candidate verification may be opened")
        for name, digest in training_evidence["files_sha256"].items():
            if sha256(directory / name) != digest:
                raise ValueError(f"pinned training evidence SHA mismatch: {name}")
        training = json.loads((directory / "lexical_candidate_verification.json").read_text(encoding="utf-8"))
        source = training.get("provenance", {})
        expected_data = {name: manifest["outputs"][name]["sha256"] for name in ("train.jsonl", "val.jsonl")}
        if (training_evidence.get("conclusion") != "success" or training.get("all_pass") is not True
                or training.get("deterministic") is not True
                or source.get("sha") != training_evidence.get("head_sha")
                or source.get("run_url") != training_evidence.get("run_url")
                or training.get("training_data_sha256") != expected_data
                or training.get("approved_data_manifest_sha256") != sha256(directory / "frozen_manifest.json")
                or any(training.get(key) is not False for key in ("runtime_promoted", "held_inference_authorized", "complete_runtime_provenance", "protected_data_used_for_selection"))):
            raise ValueError("successful candidate-only clean training evidence required")
        result = training["val"]
        lines += ["", "## Fresh lexical candidate — не bundled runtime", "",
                  f"[Train/val-only repeat training run]({source['run_url']}), source `{source['sha']}`.", "",
                  f"Два независимых fresh fit дали одинаковые веса: `{training['weights_sha256']}`. Train **{training['train_pairs']}** пар, val **{training['val_pairs']}** пар. Параметры выбирались только на val.", "",
                  "| Candidate val metric | CI result |", "|---|---:|",
                  f"| Span F1 | {result['span_level']['f1']:.6f} |",
                  f"| Token F1 | {result['token_level']['f1']:.6f} |",
                  f"| Token FPR | {result['token_level']['fpr']:.6f} |", "",
                  "Это воспроизводимость одного lexical candidate, не полная приёмка M16/M17/M19. Сырые TP/FP/FN/TN, формулы, grid, версии и SHA обоих отчётов — в `lexical_candidate_verification.json` и CI artifact `lexical-training-candidate`. Candidate не установлен в runtime, held inference не разрешён; semantic/качество продукта этим training workflow не принимаются."]
    encoder_evidence_path = directory / "encoder_evidence.json"
    if encoder_evidence_path.exists():
        encoder_evidence = json.loads(encoder_evidence_path.read_text(encoding="utf-8"))
        if set(encoder_evidence["files_sha256"]) != {"encoder_candidate_verification.json"}:
            raise ValueError("only public encoder candidate verification may be opened")
        for name, digest in encoder_evidence["files_sha256"].items():
            if sha256(directory / name) != digest:
                raise ValueError(f"pinned encoder evidence SHA mismatch: {name}")
        encoder = json.loads((directory / "encoder_candidate_verification.json").read_text(encoding="utf-8"))
        source = encoder.get("provenance", {})
        expected_data = {name: manifest["outputs"][name]["sha256"] for name in ("train.jsonl", "val.jsonl")}
        if (encoder_evidence.get("conclusion") != "success" or encoder_evidence.get("event") != "workflow_dispatch"
                or encoder.get("all_pass") is not True or encoder.get("deterministic") is not True
                or encoder.get("saved_checkpoint_validation_recomputed") is not True
                or source.get("sha") != encoder_evidence.get("head_sha")
                or source.get("run_url") != encoder_evidence.get("run_url")
                or encoder.get("training_data_sha256") != expected_data
                or encoder.get("approved_data_manifest_sha256") != sha256(directory / "frozen_manifest.json")
                or encoder.get("state_sha256") == encoder.get("initial_state_sha256")
                or any(encoder.get(key) is not False for key in ("runtime_promoted", "held_inference_authorized", "complete_runtime_provenance", "quality_acceptance", "protected_data_used_for_selection", "validation_used_for_selection"))):
            raise ValueError("successful encoder-component-only repeat evidence required")
        diagnostic = encoder["validation"]
        matrix = diagnostic["candidate_confusion"]
        lines += ["", "## Fresh encoder component — repeat success, не качество продукта", "",
                  f"[Encoder-component repeat run]({source['run_url']}), source `{source['sha']}`.", "",
                  f"Два отдельных scratch fit дали byte-identical checkpoint: `{encoder['weights_sha256']}`. Tensor SHA: `{encoder['state_sha256']}`; отличается от fresh initialization. Веса не скачаны и не установлены в bundled runtime.", "",
                  f"Train **{encoder['training_pairs']}** пар, val **{encoder['validation_pairs']}** пар. Val diagnostic пересчитан из обоих saved checkpoints на **{diagnostic['candidates']}** candidates без gold-based selection и настройки порога.", "",
                  "| Encoder candidate-classification diagnostic | CI result |", "|---|---:|",
                  f"| Candidate F1, не contract Span F1 | {matrix['f1']:.6f} |",
                  f"| Candidate FPR, не contract token/answer/fragment FPR | {matrix['fpr']:.6f} |", "",
                  "Воспроизводимость подтверждена, но этот baseline не предлагается для runtime: диагностические ошибки раскрыты, contract quality/semantic acceptance не пройдены. Это не принятая head, calibration, полный retrain или закрытие M16/M17/M19. Сырые TP/FP/FN/TN, loss, truncation counts и SHA — в `encoder_candidate_verification.json`; протокол — `docs/encoder_training.md`. Held inference запрещён."]
    (directory / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
