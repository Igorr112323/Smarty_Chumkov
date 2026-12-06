"""Declared synthetic class supervision from approved TRAIN documents only.

No files, weights, val/dev/acceptance or protected data are read. Mutations are
explicit supervision assumptions, not human annotations. Gold intervals are
built during concatenation, never recovered by searching repeated substrings.
"""
from collections import Counter
import hashlib
import json
import re

from spanver.claims import NUMBER_RE
from spanver.module import STOPWORDS, TOKEN_RE, normalize, sentence_spans, tokens

SOURCE = 'approved-train-derived-class-v2'
DEFAULT_UNITS = 240
SEED = 0
VERB = re.compile(r'(?<!\w)(?:является|составляет|содержит|используется|включает|имеет|находится|расположен[аоы]?|работает|может|образует|обеспечивает|производит)(?!\w)', re.I)
NAME = re.compile(r'(?<!\w)[А-ЯЁ][а-яё]{2,}(?:[ \t]+[А-ЯЁ][а-яё]{2,}){0,2}(?!\w)')
OPERATORS = {'более':'менее','менее':'более','выше':'ниже','ниже':'выше','больше':'меньше',
             'меньше':'больше','некоторые':'все','иногда':'всегда','примерно':'ровно'}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def joined(parts):
    """Parts are (raw string, optional type). Offsets are inclusive Unicode chars."""
    answer, spans = '', []
    for text, family in parts:
        if answer:answer += ' '
        start=len(answer);answer += text
        if family:
            spans.append({'start':start,'end':len(answer)-1,'text':text,'type':family})
    return answer,spans


def validate(pairs, approved_ids):
    for pair in pairs:
        if pair['split']!='train' or not set(pair['derived_from_pair_ids']) <= approved_ids:
            raise ValueError('synthetic donor is not an approved input train row')
        last=-1
        for s in pair['spans']:
            if not (last<s['start']<=s['end']<len(pair['model_output'])):
                raise ValueError('invalid/overlapping inclusive synthetic span')
            if pair['model_output'][s['start']:s['end']+1]!=s['text']:
                raise ValueError('synthetic raw text/offset mismatch')
            last=s['end']


def generate(train, limit=DEFAULT_UNITS):
    if type(limit) is not int or limit < 1:
        raise ValueError('positive integer unit limit required')
    if not train or any(p.get('split')!='train' for p in train):
        raise ValueError('only explicitly approved-role train inputs may be augmented')
    approved_ids={p['pair_id'] for p in train}
    if len(approved_ids)!=len(train):raise ValueError('duplicate train pair ids')
    units={}
    for pair in sorted(train,key=lambda p:p['pair_id']):
        document=pair.get('document_text') or ''
        for left,right in sentence_spans(document):
            text=document[left:right+1]
            if 5<=len(tokens(text))<=32 and 35<=len(text)<=240 and not any(c in text for c in '?[]\n'):
                units.setdefault(text,pair['pair_id'])
    selected=sorted(units,key=digest)[:limit]
    name_sources={}
    for text in selected:
        for m in NAME.finditer(text):
            if m.start()>0 and normalize(m.group()) not in STOPWORDS:
                name_sources.setdefault(m.group(),units[text])
    names=sorted(name_sources)
    generated=[];rules=Counter();types=Counter()

    def mutations(text,context,index):
        result=[]
        match=NUMBER_RE.search(text)
        if match:
            raw=match.group();digit=re.search(r'\d+',raw)
            if digit:
                new=str(int(digit.group())+7)
                while new in context:new=str(int(new)+7)
                value=raw[:digit.start()]+new+raw[digit.end():]
                result.append(('number',text[:match.start()]+value+text[match.end():],[]))
        name=next((m for m in NAME.finditer(text) if m.start()>0 and normalize(m.group()) not in STOPWORDS),None)
        alternatives=[n for n in names if normalize(n) not in normalize(context)]
        if name and alternatives:
            value=alternatives[index%len(alternatives)]
            result.append(('entity',text[:name.start()]+value+text[name.end():],[name_sources[value]]))
        verb=VERB.search(text)
        if verb:
            prefix=text[:verb.start()]
            neg=re.search(r'(?<!\w)не\s+$',prefix,re.I)
            if neg:
                changed=prefix[:neg.start()]+text[verb.start():]
            elif not re.search(r'(?<!\w)(?:не|нет|никогда|без)(?!\w)',text,re.I):
                changed=prefix+'не '+text[verb.start():]
            else:changed=None
            if changed:result.append(('contradiction',changed,[]))
        for match in TOKEN_RE.finditer(text):
            operator=normalize(match.group())
            if operator in OPERATORS:
                if re.search(r'(?<!\w)не\s+$',text[:match.start()],re.I):continue
                value=OPERATORS[operator]
                if match.group()[:1].isupper():value=value.capitalize()
                result.append(('scope',text[:match.start()]+value+text[match.end():],[]));break
        return [(family,changed,donors)for family,changed,donors in result if changed!=text and changed not in context]

    def add(doc,parts,donors,rule):
        answer,spans=joined(parts)
        pid='train-class-v2-'+digest('\0'.join(donors)+'\0'+rule+'\0'+answer)[:24]
        generated.append({'pair_id':pid,'split':'train','document_text':doc,'model_output':answer,
            'spans':spans,'source_dataset':SOURCE,'derived_from_pair_ids':list(dict.fromkeys(donors)),
            'synthetic_label_rule':rule,'label_origin':'declared deterministic synthetic; NOT human gold'})
        rules[rule]+=1;types.update(s['type']for s in spans)

    for index,text in enumerate(selected):
        source=units[text]
        add(text,[(text,None)],[source],'exact_clean')
        changes=mutations(text,text,index)
        for family,changed,donors in changes:
            add(text,[(changed,family)],[source]+donors,'single_'+family)
            add(text,[(text,None),(changed,family)],[source]+donors,'local_'+family)
        if len(selected)<3:continue
        others=[t for t in selected if units[t]!=source and t!=text]
        if len(others)<2:continue
        middle=others[(index*7)%len(others)]
        third=next((t for t in others[(index*13)%len(others):]+others[:(index*13)%len(others)]
                    if units[t]!=units[middle]),None)
        if third is None:continue
        doc=' '.join((text,middle,third))
        first_changes=mutations(text,doc,index)
        third_changes=mutations(third,doc,index+1)
        donors=[source,units[middle],units[third]]
        add(doc,[(text,None),(middle,None),(third,None)],donors,'multi_exact_clean')
        if first_changes and third_changes:
            f1,c1,d1=first_changes[index%len(first_changes)]
            f3,c3,d3=third_changes[(index+1)%len(third_changes)]
            add(doc,[(c1,f1),(middle,None),(c3,f3)],donors+d1+d3,'two_independent_errors_with_clean_context')
        # A cross-document addition is a labelled lack-of-source-support, not a
        # claim that the borrowed sentence is false in the outside world.
        own=set(tokens(text))-STOPWORDS;other=set(tokens(third))-STOPWORDS
        if len(other)>=5 and len(own&other)/max(1,len(own|other))<.1:
            add(text,[(text,None),(third,'unsupported_addition')],[source,units[third]],'foreign_claim_addition')
    # Unit limits are deterministic; duplicate rules/texts never gain accidental weight.
    unique={p['pair_id']:p for p in generated};generated=list(unique.values())
    validate(generated,approved_ids)
    rules=Counter(p['synthetic_label_rule']for p in generated)
    types=Counter(s['type']for p in generated for s in p['spans'])
    payload=json.dumps(generated,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    return generated,{'schema':'approved-train-class-augmentation-v2','source_dataset':SOURCE,
        'scope':'constructed supervision from approved TRAIN only; no human-label claim or registry expansion',
        'seed':SEED,'unit_limit':limit,'units':len(selected),'pairs':len(generated),
        'gold_spans':sum(len(p['spans'])for p in generated),'rules':dict(sorted(rules.items())),
        'types':dict(sorted(types.items())),'sha256':hashlib.sha256(payload).hexdigest(),
        'inclusive_raw_text_validated':True,'all_donors_in_input_train':True,
        'val_dev_acceptance_or_held_used':False}
