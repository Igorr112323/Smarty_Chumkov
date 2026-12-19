"""Retired combined train/tune/test/cache/calibration runner.

The old implementation mixed raw gold, unregistered extra data and held/test
predictions while writing a runtime head. It is available in Git history, not
as an executable alternative to the clean registry pipeline. A clean full head
producer is still missing; this command must not silently fabricate one.
"""
import sys


MESSAGE = (
    "tools/run_model_eval.py is retired: combined raw-gold/extra/cache/test tuning is forbidden. "
    "Use train_ranker.py or train_local_model.py with the approved out/data train/val registry "
    "for COMPONENT experiments only. There is no accepted clean model-head producer yet. "
    "Held quality is restricted to manual/nightly metrics.yml after COMPLETE runtime provenance. "
    "See docs/runtime_provenance.md and docs/model_artifacts.md. No data, weights, caches or outputs were opened."
)


def main(argv=None):
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
