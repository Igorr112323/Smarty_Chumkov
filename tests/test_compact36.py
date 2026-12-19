"""Authored regression probes. No corpus and no protected inputs."""
from concurrent.futures import ThreadPoolExecutor
from spanver import module
from spanver.evidence34 import _FAST_PARAMS, fast_route, fast_features, fast_scores
from spanver.product import verify


def old_stem(token):
    word=token.lower()
    if word in module.EXCEPTIONS:
        return module.EXCEPTIONS[word]
    word=module.ALIASES.get(word,word)
    if word in module.NUMBER_WORDS_DIGITS:
        return module.NUMBER_WORDS_DIGITS[word]
    for suffix in module.ENDINGS:
        if word.endswith(suffix) and len(word)-len(suffix)>=4:
            return word[:-len(suffix)]
    return word


def test_preindexed_suffix_precedence():
    words=['','!?','830','Россия','андроид','линия']+list(module.EXCEPTIONS)+list(module.ALIASES)
    for base in ('','Я','гол','стой','ТРАДИЦ','функционир'):
        words.extend(base+suffix for suffix in module.ENDINGS)
    assert list(map(module.stem,words))==list(map(old_stem,words))


def test_factor_dimensions_and_risks():
    doc='Запасной кассовый зал находится на первом этаже. Вход в зал свободный.'
    a='Вход в зал свободный. У кассира можно купить памятную монету.'
    assert fast_route(a,doc)
    features=fast_features(a,doc)
    assert len(features[0])==52 and len(features[1])==2
    assert all(len(v)==47 for _,_,v in features[1])
    global_scores,local=fast_scores(features,_FAST_PARAMS)
    assert len(global_scores)==3 and all(0<=p<=1 for p in global_scores)
    assert all(0<=l<=r<len(a) and 0<=p<=1 for l,r,p in local)


def test_parallel_inputs_return_independent_inclusive_offsets():
    rows=[('🛤 Рейс в 18 часов.','🛤 Рейс в 17 часов.'),('Снег.','Снег.'),
          ('Вход в парк платный. '*35,'В парке проводят бесплатные экскурсии. '*26),
          ('Курс стоит 38 рублей. '*65,'Курс стоит 37 рублей. '*65)]
    def compute(pair):
        a,d=pair
        result=verify(a,d)
        assert all(0<=s['start']<=s['end']<len(a)for s in result['spans'])
        return [a[s['start']:s['end']+1]for s in result['spans']]
    expected=list(map(compute,rows))
    assert expected[0]==['18'] and not expected[1] and expected[-1]==['38']*65
    with ThreadPoolExecutor(3) as pool:
        assert list(pool.map(compute,rows*4))==expected*4


def test_long_answer_stream_checks_last_digit():
    a='Цена единицы 700 руб. '*260+'Цена единицы 800'
    d='Цена единицы 700 руб. '*260
    response=verify(a,d)
    assert response['meta']['method']=='stream'
    assert [a[s['start']:s['end']+1] for s in response['spans']]==['800']
