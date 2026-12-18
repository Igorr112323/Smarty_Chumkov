"""Build a separate offline experiment from the pinned Python package."""
import hashlib
import zipfile
from pathlib import Path

README="""Эксперимент extent-attention-1 для Windows x64, Python 3.12.
Версия для исследований. Не является полной поставкой по договору.
Распаковать этот архив и архив rubert-tiny2.zip в одну папку.
В окружении должны быть доступны заранее установленные torch (CPU), transformers
и numpy с локальными зависимостями. Проверялось с torch 2.7.1 и transformers 4.53.3.
Рабочая папка содержит spanver/, tools/ и models/rubert-tiny2/.
Подготовить UTF-8 файлы answer.txt и document.txt, выполнить из этой папки

python -m tools.extent_predict --answer-file answer.txt --document-file document.txt

Вывод JSON. Координаты с нуля, конец включён. Режим дополнительно фильтрует
ответы штатного lexical через обученные деревья с порогом 0,25.
Он ограничен 5 000 знаков ответа и 50 000 знаков документа. Оценка ai_share
показывает непохожесть на копию и не доказывает авторство. Контрольная
проверка held не пройдена. Корпус, пользовательские данные и библиотеки в архив
не входят. Для штатной лексической программы можно отдельно запустить

python -m spanver serve
"""
def build():
    dest=Path('out/portable')
    dest.mkdir(parents=True,exist_ok=True)
    release=Path(__file__).resolve().parents[1]/'delivery117812'
    pkg=release/'artifacts/spanver-0.2.0.zip'
    if hashlib.sha256(pkg.read_bytes()).hexdigest()!=(release/'package.sha256').read_text('utf8').split()[0]:
        raise ValueError('source package SHA mismatch')
    def add(z,name,content):
        info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        info.create_system=3
        info.external_attr=0o644<<16
        z.writestr(info,content,compresslevel=9)
    with zipfile.ZipFile(pkg) as src,zipfile.ZipFile(dest/'extent-experiment.zip','w') as z:
        for name in src.namelist():
            if name.startswith('spanver/'):
                add(z,name,src.read(name))
        for file in ['extent_attention.json','extent_predict.py','dev_rank_study.py','dev_contrast.py','check_ranks.py']:
            source=release/'tools'/file
            if not source.is_file():
                source=Path(__file__).with_name(file)
            add(z,'tools/'+file,source.read_text('utf8').encode('utf8'))
        add(z,'tools/__init__.py',b'')
        add(z,'README.txt',README.encode('utf8'))
    with zipfile.ZipFile(dest/'rubert-tiny2.zip','w') as z:
        for file in ['config.json','pytorch_model.bin','special_tokens_map.json','tokenizer.json','tokenizer_config.json','vocab.txt']:
            p=Path('models/rubert-tiny2')/file
            add(z,p.as_posix(),p.read_bytes())
    for path in sorted(dest.glob('*.zip')):
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            print(path.name,path.stat().st_size,sum(x.file_size for x in z.infolist()),hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)

if __name__=='__main__':
    build()
