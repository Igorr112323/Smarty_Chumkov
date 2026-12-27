"""Five reproducible file-open cases, deliberately no access to the project."""
from filecases63 import total_text,sha,encode
CASES=('short','medium','lines','letters','mixed')
def text(case):
    if case not in CASES:raise ValueError(case)
    if case=='short':return '🚋 Вчера бригада привезла 83 ящика с деталями.'
    a=total_text(200000 if case=='medium' else 2000000)
    if case=='lines':return a.replace('. ','.\n')
    if case=='letters':return a.replace('🚋','М')
    return a
def descriptor(case):
    s=text(case)
    return dict(name=case,length=len(s),newlines=s.count('\n'),utf16=len(s.encode('utf-16-le'))//2,
           digest=sha(encode(s,False)),bom=sha(encode(s,True)),tokens=len(s.split()))
