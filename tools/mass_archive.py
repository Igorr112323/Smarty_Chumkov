"""Bundle the annotated TRAIN supplement locally, without any original project labels."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from tools.mass_source import BASE,SOURCE,EXPECTED
import json,hashlib,argparse

def main():
    p=argparse.ArgumentParser()
    p.add_argument('target',type=Path)
    a=p.parse_args()
    content=(BASE/'mass-train.jsonl').read_bytes()
    info=json.loads(Path('tools/mass_training.json').read_text('utf8'))
    assert hashlib.sha256(content).hexdigest()==info['sha256']
    with ZipFile(a.target,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('NOTICE.txt',f"""MTS AI Search Group, MTSBerquad. Source and license declaration
https://huggingface.co/datasets/MTS-AI-SearchSkill/MTSBerquad
{SOURCE}
CSV SHA-256 {EXPECTED}
Adapted Russian texts. Normalized excerpts, grouped questions, controlled factual and scope edits,
removed evidence, implausible additions, deliberate omissions, and negative controls.
Machine-generated span labels with automatic arbitration, no human validation.
Training only. Do not interpret the modified answers as facts or practical advice.
Offsets are inclusive Unicode character positions, starting from 0. Query is annotation metadata.
The manifest gives zero-based source indices after filtering, one-based CSV data rows and optional donor.
Training file SHA-256 {info['sha256']}
""")
        z.write(BASE/'ground/LICENSE','LICENSE')
        z.writestr('mass-train.jsonl',content)
        for file in ('tools/mass_sources.json','tools/mass_training.json','out/mass-source-stats.json'):
            z.write(file,Path(file).name)
    with ZipFile(a.target) as z:
        assert z.testzip() is None and z.read('mass-train.jsonl')==content
    print(a.target,len(content),a.target.stat().st_size)
if __name__=='__main__':
    main()
