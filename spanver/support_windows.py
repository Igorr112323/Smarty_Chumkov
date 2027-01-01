"""Input-only document alignment and claim features. Offsets are inclusive."""
import re
from math import log1p
from collections import Counter, defaultdict
from .module import stem, STOPWORDS
from .protocol_candidates import candidate_spans

_WORD = re.compile(r'\d+(?:[.,]\d+)?|[a-zа-яё]+',re.I)
_HEADER = re.compile(r'(?m)^##[ \t][^\n]*\n')
_SPLIT = re.compile(r'[.!?;\n]+')
_SOURCE65=[
    r'нет (?:\w+ ){0,2}(?:информац|сведен|данн|ответ|упомин)|не (?:указ|говор|упом|содерж|привод|представ|предостав|наш|най|име|опис|дан|могу|сообщ|раскры|определ|раскры|удалось)|отсутств|невозможно|недостаточ|уточнит|затрудня|неизвест',
    r'контекст|документ|предоставлен|представлен|текст|фрагмент|вопрос|информаци|отрывк|источник|стать[яеи]',
    r'однако|тем не менее|несмотря|хотя|вместе с тем|только|наоборот|при этом|в то же время',
    r'например|в частности|кроме того|следовательно|таким образом|можно|позволя|также|это (?:связано|приводит)|в целом',
    r'\b(?:не|ни|без|нет|никогда|всегда|кажд\w*|все|лишь|исключительно|всех|долж\w*|обяз\w*)\b',
    r'мож[ен]|могут|могло|могл[аи]|вероятно|возможн|зависит|как правило|обычно|чаще всего',
    r'^\s*(?:да|нет)[.,]|такие как|включа|следующ|перечисл|выделя',
    r'\d|перв|втор|треть|один|одн[оуа]|дв[ае]|три\b|больш|меньш|часть|более|менее|количест|несколько|мног',
    r'\*|[;\n]|\d[.)]\s', r'[«»"]', r'\b(?:согласно|следует|вывод|исходя|основе|сказано|говори|содержит|описан)',
    r'\b(?:цель|роль|влиян|значен|связ|фактор|важн|основн|проблем|причин|характер|отношен|качеств|процесс|метод|услов)',
]
_PREFIX65=(('нет ', 'не ', 'отсутств', 'невозможно', 'недостаточ', 'уточнит', 'затрудня', 'неизвест'), ('контекст', 'документ', 'предоставлен', 'представлен', 'текст', 'фрагмент', 'вопрос', 'информаци', 'отрывк', 'источник', 'стать'), ('однако', 'тем не менее', 'несмотря', 'хотя', 'вместе с тем', 'только', 'наоборот', 'при этом', 'в то же время'), ('например', 'в частности', 'кроме того', 'следовательно', 'таким образом', 'можно', 'позволя', 'также', 'это ', 'в целом'), ('не', 'ни', 'без', 'нет', 'никогда', 'всегда', 'кажд', 'все', 'лишь', 'исключительно', 'всех', 'долж', 'обяз'), ('мож', 'могут', 'могло', 'могл', 'вероятно', 'возможн', 'зависит', 'как правило', 'обычно', 'чаще всего'), ('да', 'нет', 'такие как', 'включа', 'следующ', 'перечисл', 'выделя'), (), (), (), ('согласно', 'следует', 'вывод', 'исходя', 'основе', 'сказано', 'говори', 'содержит', 'описан'), ('цель', 'роль', 'влиян', 'значен', 'связ', 'фактор', 'важн', 'основн', 'проблем', 'причин', 'характер', 'отношен', 'качеств', 'процесс', 'метод', 'услов'))
_SAFE65=frozenset(map(chr,range(128)))|frozenset(map(chr,range(1040,1104)))|frozenset('Ёё—–…«» ')
_SLOTS65=[None]*len(_SOURCE65)
def _pattern65(i,cache):
    rule=cache[i]
    if rule is None:
        cache[i]=rule=re.compile(_SOURCE65[i],re.I)
    return rule
def _scan65(s,cache):
    folded=s.casefold() if set(s)<=_SAFE65 else None
    values=[]
    for i,prefixes in enumerate(_PREFIX65):
        rule=cache[i]
        if rule is None:
            if folded is not None and prefixes and not any(x in folded for x in prefixes):
                values.append(0)
                continue
            rule=_pattern65(i,cache)
        values.append(int(bool(rule.search(s))))
    return values
def _signal_flags65(s):
    if '_SIGNALS' in globals():
        return [int(bool(rule.search(s))) for rule in _SIGNALS]
    return _scan65(s,_SLOTS65)
def __getattr__(key):
    if key=='_SIGNALS':
        rules=[_pattern65(i,_SLOTS65) for i in range(len(_SOURCE65))]
        return globals().setdefault(key,rules)
    raise AttributeError(key)
def __dir__():
    return sorted(set(globals())|{'_SIGNALS'})

_norm = stem

def words(s):
    return [w.lower().replace('ё','е') for w in _WORD.findall(s)]

def content(ws):
    return [_norm(w) for w in ws if w[0].isdigit() or len(w)>1 and w not in STOPWORDS]

def divide(x,y):
    return x/max(1,y)

def run(flags):
    n = best = 0
    for f in flags:
        n = n+1 if f else 0
        if n>best:
            best = n
    return best

def pairs(ws,n):
    return set(zip(*(ws[i:] for i in range(n))))

def coverage(x,y):
    return divide(len(x & y),len(x))

class Alignment:
    def __init__(self,d):
        self.text = _HEADER.sub('\n',d).casefold().replace('ё','е')
        doc = words(self.text)
        base = content(doc)
        self.freq = Counter(base)
        self.raw = set(doc)
        self.prefix = {w[:5] for w in doc}
        self.num = {w for w in doc if w.isdigit()}
        self.grams = (pairs(doc,2),pairs(doc,4),pairs(base,2),pairs(base,3))
        self.sentences = []
        self.index = defaultdict(list)
        for sentence in _SPLIT.split(self.text):
            w = words(sentence)
            if not w:
                continue
            stems = set(content(w))
            for k in stems:
                self.index[k].append(len(self.sentences))
            self.sentences.append((stems,set(w)))
        self.size = len(doc)
        self.prefixes = defaultdict(set)
        for w in self.raw:
            if len(w)>=4:
                self.prefixes[w[:3]].add(w)

    def similarity(self,w):
        if w in self.raw:
            return 1.
        best = 0.
        if len(w)>3 and not w[0].isdigit():
            for u in self.prefixes.get(w[:3],()):
                i = 3
                while i<min(len(u),len(w)) and w[i]==u[i]:
                    i += 1
                best = max(best,2*i/(len(u)+len(w)))
        return best

    def compare(self,s):
        raw = _WORD.findall(s)
        ws = [w.lower().replace('ё','е') for w in raw]
        seq = content(ws)
        n = len(seq)
        bag,keys = set(ws),set(seq)
        names = {_norm(w) for i,w in enumerate(ws) if i and raw[i][0].isupper()}
        nums = {w for w in ws if w[0].isdigit()}
        missing = [w not in self.freq for w in seq]
        counts = Counter(i for k in keys for i in self.index.get(k,()))
        top = counts.most_common(2)
        near,nearraw = self.sentences[top[0][0]] if top else (set(),set())
        soft = [self.similarity(w) for w in bag if len(w)>3]
        x = [divide(sum(missing),n),divide(sum(w not in self.raw for w in ws),len(ws)),
             divide(sum(w[:5] not in self.prefix for w in ws),len(ws)),1-coverage(keys,near),
             1-coverage(bag,nearraw),coverage(near,keys),divide(len(keys & near),len(keys | near)),
             divide(top[1][1] if len(top)>1 else 0,len(keys)),
             divide(sum(soft),len(soft)),min(soft,default=0),divide(sum(z<.64 for z in soft),len(soft)),
             divide(run(missing),n),divide(run(not m for m in missing),n),
             divide(sum(len(w) for w,m in zip(seq,missing) if m),sum(map(len,seq))),
             divide(sum(log1p(self.freq[w]) for w in seq),n),
             divide(sum(self.freq[w]>1 for w in seq),n),divide(len(keys),n)]
        x += [coverage(g,z) for g,z in zip((pairs(ws,2),pairs(ws,4),pairs(seq,2),pairs(seq,3)),self.grams)]
        x += [int(s.casefold().replace('ё','е') in self.text),len(bag-self.raw),sum(missing),run(missing),
              len(nums),len(nums-self.raw),len(nums-nearraw),len(names),sum(w not in self.freq for w in names),
              int(('не' in bag) != ('не' in nearraw)),int('не' in bag),len(ws),len(s),divide(len(s),len(self.text)),
              divide(n,self.size),divide(sum(map(len,ws)),len(ws)),s.count(','),len(_SPLIT.findall(s))]
        x += _signal_flags65(s)
        return x

def features(answer,document):
    d = Alignment(document)
    full = d.compare(answer)
    items = []
    for l,r,s in candidate_spans(answer):
        if len(s)==len(answer):
            continue
        v = d.compare(s)
        part = [divide(l,len(answer)),divide(r+1,len(answer)),divide(len(s),len(answer)),
                int(l==0),int(r+1==len(answer)),int(s.endswith(('.','!','?'))),
                int(l==0 or answer[:l].rstrip().endswith(('.','!','?')))]
        items.append(((l,r),v,part))
    summary = []
    for i in (0,1,3,8,10,11,17,19,23,26,28,30):
        a = [x[i] for _,x,_ in items] or [full[i]]
        summary += [min(a),max(a),sum(a)/len(a),max(a)-min(a)]
    group = full + [d.size,len(d.sentences),len(d.num),len(items)] + summary
    return group, [(lr,v+p+[v[j]-full[j] for j in range(31)]+group) for lr,v,p in items]
