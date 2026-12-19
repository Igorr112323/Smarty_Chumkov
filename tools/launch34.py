"""Place next to the extracted libs, models and spanver directories. Run with python -I -S -B."""
import os
import sys
from pathlib import Path


def main():
    if sys.version_info[:2]!=(3,12) or sys.platform!='win32' or sys.maxsize<2**32:
        raise SystemExit('This optional runtime requires 64-bit CPython 3.12 on Windows.')
    root=Path(__file__).resolve().parent
    for relative in ['libs/torch','spanver','models/rubert-tiny2']:
        if not (root/relative).is_dir():
            raise SystemExit('Missing directory '+relative)
    sys.path[:0]=[str(root),str(root/'libs')]
    sys.dont_write_bytecode=True
    os.environ.update(TRANSFORMERS_OFFLINE='1',HF_HUB_OFFLINE='1',TOKENIZERS_PARALLELISM='false',
                      HF_HOME=str(root/'hf-cache'))
    from spanver.cli import main as cli
    args=sys.argv[1:] or ['serve','--open']
    if args[0] in {'serve','verify'}:
        args.extend(['--backend','model','--weights',str(root/'models/rubert-tiny2')])
    return cli(args)


if __name__=='__main__':
    raise SystemExit(main())
