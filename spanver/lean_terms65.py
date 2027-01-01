"""Literal mismatch continuation. No parameter or result cache."""
from .evidence34 import _regex66
_rx66=_regex66((('нет (?:\\w+ ){0,3}(?:информац|сведен|ответ|данн|упомин)|не (?:указ|содерж|упом|говор|привед|привод|дан[аоы]? |сообщ|найден|удалось|наш[её]л|представ|раскры|опис|присутств)|отсутству|недостаточн|нельзя (?:сказ|опред)|невозможно|[уУ]точнит', 2), ('\\b\\d+(?:[.,]\\d+)?\\b', 0), ('\\b(?:не|нет|около|примерно|менее|более|больше|меньше|до|от|максимум|минимум|может|или|без)\\b', 2), ('[.!?\\n]', 0)),((34, 0, 928), (32, 0, 42), (34, 0, 273), (32, 0, 28)),'78daed54396f1341149e71365e1f399cc4103bdef03c399dc72127c449b0e3c4600489120921210a0405655a2a44154e8906898e868e16d152c00f40a2a4e30fd041456b66d63bb3b3bbb388234214fb22c5b3f3eeefbd6f860687a62ad3c06666e76a98cde547460b6313a5f2fc42269b1be61fe393a5c5dab445ec9efd0adbd8a865d805f6883d26ac3a3b4a06e6b2b457b106470865d519bb841bdce6622dcdb6d803821ddcc43a5e828313fce63c7b48f8cf0a3b243c4a9aadb2fbfc806dd89bf7ec5568df4cdec04241bad47986361c2f6217b765a24d91175204be7f1535b2aa9de7ea26b75d87cf5a72378b4addc135785f08c481d70e9ef50d4515aa19785ec66deeb411ee02ee9e08288289e0c61dadf4b9db84d66e4e0d104a84a4c8118a25fef139c01727d2b2dbc232eec2c72247a88ee7f409bcad62d7afb1e57b8918b80f2fc65d9f1d7ed3605709b6e0c992dbb14440a693e3c2ba0705dc2a72b3ba0cd5e41f7bb07b4c16b4ed622654b0baa230744dbbfa360482cbd07cdcf69661757ecd1dbbf0a1e52eb46a416b5aef4473748bbecc117bd614aed8c27d5cc72b7cdf0a7e8b62e9ca937e8b3e4ca2e46b27bda4fa6eade3a63cae61db3bc2d262cd625d622a80e3a4a8912294f393f6d2398f8c3942678b8456d2ec0c3b45fccb99744e58a632e99c6d8b2a80140294866f8eccd19407b90df0a9d41f10279ba08eaaf2ddb07b23e068c09b715c569eeecdcba27eb38f3bfceee9a8e7d2ffbc37169c011c4c84c70ad74bee5bd294308b32ba9caf5b637df2ab8bd3651d4badb76296dbb47003f2594e84061f528a0840462c4a8714112b79ffec52b4e712cb72ff3bfc4f492f483ddfc6fbb0a4c621be42b3086ba3660ed18c54c84822f18c50155226a7e1e4011f1a8a43b5e2c2f634d29e77082b823f9444ba3d4ac9c43e82c6964d332291898487a5f958c410253c404d619c932999195c27763b0889cc366675622de28716e9240645ada3f816f52689196233fe4495e9443637ccc35e948c4686ea555013a5c30c0d0fc88af41400c2321035fa1e44d00b826f185aecd312aeca84653042606a7d4dc77c8ec1eea78a44fe81d0048244fee4d94be437604d40fdcfa493409048f2ecfdad1c9ace3f00d5c0f414')
import re
from collections import Counter
from .evidence34 import _WORD,claims,roots,span,stem
NOTICE = _rx66[0]
DIGIT = _rx66[1]
def replace_one(s, sentences):
    'One substituted token in a near-exact source sentence, including swapped dates.'
    from .evidence34 import replace_one as impl
    return impl(s, sentences)
_QUANTITIES = {
    **dict.fromkeys(('стоит','стоят','стоил','стоило','стоила','цена','стоимость','стоимостью'),'@price'),
    **dict.fromkeys(('длится','занимает','продолжительность','длительность'),'@duration'),
    **dict.fromkeys(('весит','вес','масса'),'@weight'),
    **dict.fromkeys(('протяжённость','протяженность','длина'),'@length'),
}
_LINKS = {'составляет','составляла','составлял','составило','равен','равна','равно','равняется','это','на','в','у','за'}
_QUALIFIED = _rx66[2]
def same_quantity(answer,document):
    """Conservative paraphrase check for one unqualified measurement and its entity."""
    if len(answer)>200 or len(document)>420 or not DIGIT.search(answer):
        return False
    if _QUALIFIED.search(answer) or _QUALIFIED.search(document):
        return False
    def normalize(s):
        words = _WORD.findall(s.casefold())
        relation = [_QUANTITIES[w] for w in words if w in _QUANTITIES]
        nums = [x.replace(',','.') for x in DIGIT.findall(s)]
        terms = [stem(w) for w in words if w not in _QUANTITIES and w not in _LINKS and not w[0].isdigit()]
        return relation,nums,terms
    rel,values,words = normalize(answer)
    if len(rel)!=1 or len(words)<2:
        return False
    links,nums,terms = normalize(document)
    if links!=rel or values!=nums or len(nums)>2 or not Counter(words)<=Counter(terms):
        return False
    # The measurement and its unit must remain together, including any currency.
    target = re.escape(values[-1]).replace(r'\.',r'[.,]')
    unit = re.compile(r'(?<!\d)'+target+r'(?!\d)\s*([а-яёa-z%₽]+)',re.I)
    left,right = unit.search(answer),unit.search(document)
    return bool(left and right and stem(left[1].lower())==stem(right[1].lower()))
def _continue_direct65(answer, document):
    from .evidence34 import _continue_direct65 as impl
    return impl(answer, document)
def _residual65(document,parts,copied,spans):
    actual = {x.replace(',','.') for x in DIGIT.findall(document)}
    source = document.casefold()
    masked = DIGIT.sub('#',source)
    def process(a,b,s):
        numbers = [x for x in DIGIT.finditer(s) if x.group().replace(',','.') not in actual]
        if numbers:
            low = s.casefold()
            before = low[:numbers[0].start()].strip()
            after = low[numbers[-1].end():].strip(' .!?')
            frame = DIGIT.sub('#',low).strip(' .!?')
            literal = len(before)+len(after)>=5 and frame in masked
            if literal or (len(document)<=400 and len(s)<=180 and len(roots(s))>=2) or copied>=max(1,len(parts)-2):
                for m in numbers:
                    spans.append(span(a+m.start(),a+m.end()-1,.98 if literal else .86,'number'))
                return
        if len(document)<=600 and len(s)<240:
            target = s.lower().strip('.!?')
            if len(target)>9:
                if ' не ' in target and target.replace(' не ',' ',1) in document.lower():
                    pos = a+target.index(' не ')+1
                    spans.append(span(pos,pos+1,.95,'contradiction'))
                elif any(t.replace(' не ',' ',1).strip() == target and ' не ' in t
                         for t in _rx66[3].split(document.lower())):
                    spans.append(span(a,b,.94,'contradiction'))
                elif len(roots(s))>=3 and not set(roots(s)).intersection(roots(document)):
                    spans.append(span(a,b,.87,'unsupported_addition'))
    return process
