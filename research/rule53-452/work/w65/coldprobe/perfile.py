"""Offline export for a verified CP65.1 summary. No package access."""
import csv,sys,re,hashlib,json
from pathlib import Path
TOP=Path(__file__).resolve().parent
def main():
    if len(sys.argv)!=4 or TOP!=Path('F:/Smarty_Chumkov_work/work/w65/coldprobe'):raise ValueError('location')
    name,h,target=sys.argv[1:]
    if not re.fullmatch(r'[a-z0-9-]+\.json',name) or not re.fullmatch(r'[a-z0-9-]+\.csv',target):raise ValueError('name')
    src=TOP/name
    if src.resolve()!=src or src.stat().st_nlink!=1:raise ValueError('file')
    raw=src.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('receipt')
    info=json.loads(raw)
    if info['schema']!='CP65.1.profile' or not info['synthetic'] or info['protocol']:raise ValueError('type')
    count=0
    with (TOP/target).open('x',encoding='utf-8',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['case','CPython','observed','reported','module','filename','depth','runs','self_median_us',
                         'inclusive_median_us','self_1_us','self_2_us','self_3_us','inclusive_1_us','inclusive_2_us','inclusive_3_us'])
        for key in ('copy','number','near','brief'):
            for abi in ('310','312'):
                group=info['grid'][key][abi]
                for label,v in group['instrumented']['files'].items():
                    if label=='spanver._rules53':path='spanver/_rules53/__init__.py'
                    elif label.startswith('spanver.'):path=label.replace('.','/')+'.py'
                    else:path='stdlib'
                    if v['self_us']['n']!=3 or v['inclusive_us']['n']!=3:raise ValueError('coverage')
                    writer.writerow([key,group['python'],group['path_observed'],group['method'],label,path,
                         '/'.join(map(str,v['depths'])),3,v['self_us']['median'],v['inclusive_us']['median'],
                         *v['self_us']['raw'],*v['inclusive_us']['raw']])
                    count+=1
    print(hashlib.sha256((TOP/target).read_bytes()).hexdigest(),count)
if __name__=='__main__':main()
