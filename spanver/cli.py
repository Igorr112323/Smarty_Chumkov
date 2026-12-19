import argparse
import sys
import json
from pathlib import Path

from .api import serve
from .build import build
from .evaluate import evaluate_pairs, load_split
from .model_features import ModelUnavailable
from .model_score import HEAD_FILE, HeadMissing
from .product import BACKENDS, verify


def value_of(raw):
    if len(raw)>1024 or any(c in raw for c in ('\n','\r','\0')):
        return raw
    candidate = Path(raw)
    try:
        exists = candidate.is_file()
    except (ValueError,OSError):
        exists = False
    if not exists:
        return raw
    return read_file(candidate)


def read_file(path):
    if path.stat().st_size > 8_000_003:
        raise ValueError("Файл длиннее 2 000 000 знаков UTF-8.")
    return path.read_bytes().decode("utf-8-sig")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if not argv and getattr(sys, 'frozen', False):
        argv = ['serve','--open']
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(prog="spanver")
    from . import __version__
    parser.add_argument('--version', action='version', version='spanver ' + __version__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("--dataset", default="Dataset")
    build_parser.add_argument("--out", default="artifacts")
    verify_parser = subparsers.add_parser("verify")
    for field in ("answer", "document"):
        group = verify_parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--"+field, help="Текст или путь к существующему файлу")
        group.add_argument("--"+field+"-file", type=Path, help="Обязательный файл UTF-8")
        group.add_argument("--"+field+"-text", help="Буквальный текст")
    verify_parser.add_argument("--json", action="store_true")
    verify_parser.add_argument("--backend", choices=BACKENDS, default="compact")
    verify_parser.add_argument("--question", default=None,
                               help="необязательный контекст для исторического режима")
    verify_parser.add_argument("--weights", default=None)
    verify_parser.add_argument("--head", default=HEAD_FILE)
    serve_parser = subparsers.add_parser("serve")
    serve_parser.add_argument("--port", type=int, default=8765)
    serve_parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "localhost"))
    serve_parser.add_argument("--open", action="store_true", help="Открыть браузер")
    serve_parser.add_argument("--backend", choices=BACKENDS, default="compact")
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
        def field(key):
            path = getattr(args,key+"_file")
            literal = getattr(args,key+"_text")
            if path is not None:
                return read_file(path)
            return literal if literal is not None else value_of(getattr(args,key))
        try:
            result = verify(field("answer"),field("document"),backend=args.backend,
                            weights=args.weights,head=args.head,question=args.question)
        except (ValueError,OverflowError,OSError,ModelUnavailable,HeadMissing,ImportError) as error:
            print(json.dumps({"error":str(error)},ensure_ascii=False))
            return 2
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0
    if args.command == "serve":
        try:
            serve(args.port,args.host,args.backend,args.weights,args.head,args.open)
        except (OSError,ValueError,OverflowError,ModelUnavailable,HeadMissing) as error:
            print(str(error))
            return 2
        return 0
    if args.command == "evaluate":
        try:
            pairs = load_split(args.data, args.split)
        except ValueError as error:
            parser.error(str(error))
        print(json.dumps(evaluate_pairs(pairs), ensure_ascii=False, indent=2))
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
