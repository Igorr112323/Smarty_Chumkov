"""Retired raw-gold trainer. The historical implementation remains in Git history.

This entry point deliberately imports no detector/ML code and opens no dataset,
cache, or output. Use the reviewed registry-only candidate pipelines instead.
"""
import sys


MESSAGE = (
    "tools/train_module.py is retired: raw gold/legacy splits and direct runtime overwrite are forbidden. "
    "Use tools/train_ranker.py --registry out/data for a fresh lexical CANDIDATE, or "
    "tools/train_local_model.py --registry out/data for an encoder COMPONENT. "
    "Neither pipeline promotes runtime or authorizes held; see docs/data_registry.md."
)


def main(argv=None):
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
