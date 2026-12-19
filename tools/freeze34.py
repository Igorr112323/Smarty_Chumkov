"""Development-only entrypoint with explicit LF for pinned JSON on Windows."""
import json
from pathlib import Path
from tools import freeze_data


def write_lf(path,value):
    output=Path(path)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
                      encoding='utf-8',newline='\n')


def main():
    # Keep v6's source-pinned module unchanged. Only the JSON output encoding changes.
    original=freeze_data.write_json
    try:
        freeze_data.write_json=write_lf
        result=freeze_data.build(Path('out/data'),fingerprint_path=Path('data/protected_fingerprints.json'))
    finally:
        freeze_data.write_json=original
    if not result['all_pass']:
        raise ValueError('Development freeze verification failed')
    print('Verified development freeze',result['version'])


if __name__=='__main__':
    main()
