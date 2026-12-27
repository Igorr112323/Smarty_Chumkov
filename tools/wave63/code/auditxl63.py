"""Portable audit of numeric cells, cached statuses, linked values and print settings. No spreadsheet editor."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from overview63 import make_inputs
from exact63 import *
from xml.etree import ElementTree as ET
import zipfile,math
def parse_ws(z,i):
    root=ET.fromstring(z.read('xl/worksheets/sheet%d.xml'%i))
    if i!=1:
        pane=root.find('.//{*}pane')
        assert pane is not None and pane.get('state')=='frozen' and float(pane.get('ySplit'))==7
    assert root.find('.//{*}mergeCells') is None
    values={};formulas={}
    for x in root.iterfind('.//{*}c'):
        pos=x.get('r')
        form=x.findtext('{*}f')
        ty=x.get('t','n')
        assert ty!='e',(pos,x.findtext('{*}v'))
        if form is not None:
            assert form.strip() and not any(j in form for j in ('[',']','#REF!', '#VALUE!', '#DIV/0!', '://'))
            formulas[pos]=form
        v=x.findtext('{*}v')
        if ty=='inlineStr':v=''.join(x.find('{*}is').itertext())
        if ty=='s':
            ss=ET.fromstring(z.read('xl/sharedStrings.xml'))
            v=''.join(ss[int(v)].itertext())
        if v is None or v=='':continue
        if ty=='n':v=float(v)
        values[pos]=v
    assert set(formulas)<=set(values),(i,list(set(formulas)-set(values))[:4])
    return values,formulas
def audit(home):
    ev=home/'evidence'
    src=make_inputs(ev)
    with zipfile.ZipFile(home/'METRICS.xlsx') as z:
        assert not any('externalLinks' in n or n.endswith('vbaProject.bin') for n in z.namelist())
        wb=ET.fromstring(z.read('xl/workbook.xml'))
        assert [s.get('name') for s in wb.iterfind('.//{*}sheet')]==['Итог','Фолды','Скорость','Испытания','Счётчики']
        titles=[s.text for s in wb.iterfind('.//{*}definedName') if s.get('name')=='_xlnm.Print_Titles']
        assert len(titles)==3 and all(v.endswith('!$1:$7') for v in titles)
        matrix=[parse_ws(z,i+1) for i in range(5)]
    def eq(index,address,expected,formula=False):
        cells,calc=matrix[index]
        if formula:assert address in calc,(index,address)
        actual=cells.get(address)
        if isinstance(expected,(int,float,Fr)):
            assert isinstance(actual,(int,float)) and math.isclose(float(expected),actual,rel_tol=1.e-13,abs_tol=1.e-14),(index,address,actual,expected)
        else:assert actual==expected,(index,address,actual,expected)
    def flag(q):return 'Да' if q else 'Нет'
    eq(0,'C5','Не выпускать',True)
    eq(0,'D5','Нет подтверждения на отложенных документах',True)
    results={}
    for n,d in enumerate(src['samples'],8):
        key=(d['m'],d['s'],d['fold'])
        eq(4,'B'+str(n),d['m']);eq(4,'C'+str(n),d['s']);eq(4,'D'+str(n),d['fold'])
        for col,value in zip('FGHIJ',d['raw']+[d['out']]):eq(4,col+str(n),value,d['sum'] and value is not None)
        t=counts(d['raw'])
        r={k:ratio(a) for k,a in t.items()}
        for col,k in zip('KLMN',['precision','recall','f1','fpr']):
            eq(4,col+str(n),r[k],r[k] is not None)
        if d['level']!='audit':eq(4,'O'+str(n),flag(r['f1']>=Fr(1,2)),True)
        if r['fpr'] is not None:eq(4,'P'+str(n),flag(r['fpr']<=Fr(2,5)),True)
        results.setdefault(key,{})[d['level']]=r
    selectors=[('coverage','f1'),('tokens','f1'),('answers','f1'),('tokens','fpr'),('answers','fpr'),('audit','fpr'),('one','f1'),('iou','f1')]
    def metrics(k):return [results[k][label][metric] for label,metric in selectors]
    for n,d in enumerate(src['views'],8):
        out=metrics((d['m'],d['s'],d['fold']))
        for col,x in zip('EFGHIJKL',out):eq(1,col+str(n),x,True)
        eq(1,'M'+str(n),flag(d['passed']),True)
    for s,a,v in [('v7.T','D','E'),('gkf.T','F','G'),('val','H','I')]:
        for i,x in enumerate(metrics((src['main'],s,'Все'))):
            n=str(11+i if i<6 else 17+i)
            eq(0,a+n,x,True)
            eq(0,v+n,flag(x<=Fr(2,5) if i in (3,4,5) else x>=Fr(1,2)),True)
    for n,d in enumerate(src['contrast'],29):
        eq(0,'B'+str(n),d['label']);eq(0,'C'+str(n),d['n'])
        for col,x in zip('DEFGHI',metrics((d['m'],d['s'],'Все'))):eq(0,col+str(n),x,True)
    for n,row in enumerate(src['timing'],8):
        for col,label in zip('BCDEFGHILN',('caption','kind','a','d','limit','cold','median','warm','runs','status')):
            eq(2,col+str(n),row[label])
        if row['limit'] is not None:
            for col,key in [('J','cold'),('K','warm')]:
                val=row[key]
                eq(2,col+str(n),'Нет данных' if val is None else flag(val<=row['limit']),True)
    for n,row in enumerate(src['tests'],8):
        eq(3,'B'+str(n),row['label'])
        eq(3,'C'+str(n),row['actual'],bool(row['from']))
        eq(3,'D'+str(n),row['bound'])
        eq(3,'E'+str(n),'Ровно' if row['sign']=='=' else row['sign'])
        eq(3,'G'+str(n),row['result'],True)
    eq(3,'G'+str(len(src['tests'])+9),'Нет',True)
    return dict(worksheets=len(matrix),computed_cells=sum(len(f) for _,f in matrix),numeric_records=len(src['samples']),
        fold_records=len(src['views']),time_records=len(src['timing']),required_records=len(src['tests']))
if __name__=='__main__':
    assert __debug__
    print(audit(Path(os.environ['KIT63'])))

