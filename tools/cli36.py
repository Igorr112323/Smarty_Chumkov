"""Run four authored CLI probes against a standalone ZIP in an empty directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def main(archive):
    with tempfile.TemporaryDirectory() as work:
        root=Path(work).resolve()
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.namelist():
                if not (root/entry).resolve().is_relative_to(root):
                    raise ValueError("Invalid archive path")
            bundle.extractall(root)
        env={k:v for k,v in os.environ.items() if k.upper() in
             {'SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','SYSTEMDRIVE','USERPROFILE','LOCALAPPDATA','PATH'}}
        env['PYTHONUTF8']='1'
        def call(*args):
            res=subprocess.run([sys.executable,'-B','-m','spanver','verify',*args],
                capture_output=True,encoding='utf8',cwd=root,env=env,timeout=45)
            assert not res.stderr
            return res.returncode,json.loads(res.stdout)
        a='В 1990 году завод выпустил 1200 деталей.'
        d='Завод выпускает детали.'
        (root/'a.txt').write_text(a,'utf8')
        (root/'d.txt').write_text(d,'utf8')
        first=call('--answer',a,'--document',d)
        second=call('--answer-file','a.txt','--document-file','d.txt')
        assert first[0]==second[0]==0 and first[1]['spans']==second[1]['spans']
        assert set(first[1])=={'spans','ai_share','meta','answer_risk'} and second[1]['meta']['answer_len']==len(a)
        args=['--backend','model','--answer','а','--document','б']
        third=call(*args,'--weights','absent')
        assert third[0]==2 and 'веса не найдены' in str(third[1])
        (root/'placeholder').mkdir()
        (root/'placeholder/config.json').write_text('{}','utf8')
        (root/'placeholder/model.safetensors').write_bytes(b'stub')
        fourth=call(*args,'--weights','placeholder','--head','missing.json')
        assert fourth[0]==2 and 'веса головки не найдены' in str(fourth[1])
        print(json.dumps({'exit':[case[0] for case in (first,second,third,fourth)],
                          'matching_spans':True,'answer_length':len(a),'model_errors_checked':2}))


if __name__=='__main__':
    main(Path(sys.argv[1]))
