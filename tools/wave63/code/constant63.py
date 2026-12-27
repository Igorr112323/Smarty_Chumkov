"""Convert one pure constant string expression to a syntax-level literal before building."""
from common63 import *
import re
import late63 as assembler
import temporal63 as original
FORM='4a339a9ed7768afb8831fec70cddae7e104998c23c4e77ff0ca44f99368b8cdd'
ORIGINAL=assembler.extra_code
SOURCE='1ef87054f91f5d99d8e06fff4ff0776dd4595489d904af02fec650a01b6018b4'
def transform(stage):
    obj=ORIGINAL(stage)
    name='spanver/temporal63.py'
    text=obj[name].decode()
    before=[l for l in text.splitlines() if l.startswith('_POLAR=')]
    assert len(before)==1
    value=original._POLAR
    literal=repr(value.pattern)
    check=re.compile(assembler.ast.literal_eval(literal),re.I)
    assert (value.flags,value.groups,value.pattern)==(check.flags,check.groups,check.pattern)
    obj[name]=text.replace(before[0],'_POLAR=re.compile('+literal+',re.I)').encode()
    return obj
def main(stage):
    assert plan('constant')==FORM and sha(CODE/'temporal63.py')==SOURCE
    files=transform(stage)
    lock(assembler.EXTRA/stage/'linkage.json',dict(utc=now(),plan=FORM,
        sha=sha(Path(__file__)),old=SOURCE,linked=assembler.rawhash(files['spanver/temporal63.py']),
        pattern=digest([original._POLAR.pattern,int(original._POLAR.flags),original._POLAR.groups])))
    assembler.extra_code=transform
    try:assembler.main(stage)
    finally:assembler.extra_code=ORIGINAL
if __name__=='__main__':main(sys.argv[1])
