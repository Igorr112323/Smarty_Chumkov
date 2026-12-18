import argparse
import json
from pathlib import Path

from .api import serve
from .build import build
from .evaluate import evaluate_pairs, load_split
from .model_features import ModelUnavailable
from .model_score import HEAD_FILE, HeadMissing, verify_model
from .module import verify


def value_of(raw):
    candidate = Path(raw)
    try:
        is_file = candidate.is_file()
    except (OSError, ValueError):
        return raw
    if is_file:
        return candidate.read_text(encoding="utf-8")
    return raw


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spanver")
    from . import __version__
    parser.add_argument('--version', action='version', version='spanver ' + __version__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("--dataset", default="Dataset")
    build_parser.add_argument("--out", default="artifacts")
    verify_parser = subparsers.add_parser("verify")
    verify_parser.add_argument("--answer", required=True)
    verify_parser.add_argument("--document", required=True)
    verify_parser.add_argument("--json", action="store_true")
    verify_parser.add_argument("--backend", choices=("lexical", "model"), default="lexical")
    verify_parser.add_argument("--question", default=None,
                               help="контекст вопроса; fresh D1 default проверяет документ+ответ, не включает legacy v26")
    verify_parser.add_argument("--weights", default=None)
    verify_parser.add_argument("--head", default=HEAD_FILE)
    serve_parser = subparsers.add_parser("serve")
    serve_parser.add_argument("--port", type=int, default=8765)
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--backend", choices=("lexical", "model"), default="lexical")
    serve_parser.add_argument("--weights", default=None)
    serve_parser.add_argument("--head", default=HEAD_FILE)
    update_parser = subparsers.add_parser("update", help="Verify and replace a directory delivery; keep a previous copy")
    update_parser.add_argument("--current", required=True)
    update_parser.add_argument("--candidate", required=True)
    update_parser.add_argument("--sha256-manifest", required=True)
    rollback_parser = subparsers.add_parser("rollback", help="Restore the retained previous directory")
    rollback_parser.add_argument("--current", required=True)
    manifest_parser = subparsers.add_parser("update-manifest", help="Print hashes for a trusted directory")
    manifest_parser.add_argument("--directory", required=True)
    evaluate_parser = subparsers.add_parser("evaluate")
    evaluate_parser.add_argument("--protocol", choices=("v2", "legacy"), default="v2")
    evaluate_parser.add_argument("--data", default="out/data/val.jsonl")
    evaluate_parser.add_argument("--split", default="val")
    report_parser = subparsers.add_parser("report")
    report_parser.add_argument("--data", default="artifacts/gold.jsonl")
    report_parser.add_argument("--out", default="artifacts")
    compliance_parser = subparsers.add_parser("compliance")
    compliance_parser.add_argument("--module", default="artifacts/module_report.json")
    compliance_parser.add_argument("--model", default="artifacts/model_eval_report.json")
    compliance_parser.add_argument("--out", default="artifacts/compliance.json")
    compliance_parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args(argv)
    if args.command in ("update", "rollback", "update-manifest"):
        from .update import UpdateError, manifest, rollback, update
        try:
            if args.command == "update":
                result = update(args.current, args.candidate, args.sha256_manifest)
            elif args.command == "rollback":
                result = rollback(args.current)
            else:
                result = manifest(args.directory)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        except (UpdateError, OSError) as error:
            print(f"update error: {error}")
            return 2
    if args.command == "build":
        return build(args.dataset, args.out)
    if args.command == "verify":
        from .module import validate_input
        try:
            answer, document = value_of(args.answer), value_of(args.document)
            validate_input(answer, document, args.question)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        if args.backend == "model":
            if not args.weights:
                print("укажите каталог весов: --weights models\\ruSciBERT")
                return 2
            try:
                result = verify_model(answer, document, args.weights, args.head)
            except (ModelUnavailable, HeadMissing) as error:
                print(str(error))
                return 2
        else:
            result = verify(answer, document, question=args.question)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "serve":
        try:
            serve(args.port, args.host, args.backend, args.weights, args.head)
        except (ModelUnavailable, HeadMissing) as error:
            print(str(error))
            return 2
        return 0
    if args.command == "evaluate":
        try:
            pairs = load_split(args.data, args.split)
        except ValueError as error:
            parser.error(str(error))
        from .measurement import report
        if not pairs:
            parser.error("empty evaluation split")
        result = report(pairs) if args.protocol == "v2" else evaluate_pairs(pairs)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "compliance":
        from .compliance import main as compliance_main

        return compliance_main(["--module", args.module, "--model", args.model, "--out", args.out] + (["--markdown"] if args.markdown else []))
    if args.command == "report":
        from .eval_report import make_report

        path = make_report(args.out, args.data)
        print(f"module report written: {path}")
        return 0
    return 2
