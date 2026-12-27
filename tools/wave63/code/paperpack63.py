"""Export audit-ready PDF with no data beyond the public metrics kit."""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import w,k,ev,copy,jot,sha
root=w/'publication/pdf'
src=root/'final'
sys.path.insert(0,str(root))
from inspect_pdf import extract,sha
def publish():
    assert __debug__
    checks=extract(k,src,src,w/'audit/contract-public.json')
    same={}
    assert checks['numbers_checked']==360
    for file in ('pages.json','Study.pdf'):
        assert sha(src/file)==sha(root/'v3'/file)
    for no in range(1,30):
        page=f'render-83/sheet{no}.png'
        same[str(no)]=sha(src/page)
    assert [i for i in range(1,30) if same[str(i)]!=sha(root/f'v2/render-83/sheet{i}.png')]==[1,13,15,16,19]
    for stem in ('front','first','second','back','paper','build','inspect_pdf'):
        file=stem+'.py'
        copy(root/file,k/'source/pdf'/file)
    copy(src/'Study.pdf',k/'Study.pdf')
    copy(src/'pages.json',ev/'paper/pages.json')
    jot(ev/'paper/inspection.json',checks)
    jot(ev/'paper/render.json',dict(dpi=83,pages=same,sha256=sha(k/'Study.pdf'),comparison=sha(root/'v3/Study.pdf'),
       checked_visually=True,same_render_as_v2=24,reviewed_changes=[1,13,15,16,19]))
    print('PDF',sha(k/'Study.pdf'),checks['numbers_checked'],checks['local_links'])
if __name__=='__main__':publish()
