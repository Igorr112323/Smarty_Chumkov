"""Small local Russian Porter/Snowball-style stemmer for support comparisons.

This is language morphology, not a lemmatized fact/acceptance phrase table.
The fitted ranker's frozen features continue to use module.stem unchanged.
"""
import re

VOWELS = 'аеиоуыэюя'
PERFECTIVE = re.compile(r'(?:ив|ыв)(?:шись|ши)?$')
PERFECTIVE_A = re.compile(r'(?<=[ая])в(?:шись|ши)?$')
REFLEXIVE = re.compile(r'(?:ся|сь)$')
ADJECTIVE = re.compile(r'(?:ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею)$')
PARTICIPLE = re.compile(r'(?:ивш|ывш|ующ)$')
PARTICIPLE_A = re.compile(r'(?<=[ая])(?:ем|нн|вш|ющ|щ)$')
VERB = re.compile(r'(?:ейте|уйте|ила|ыла|ена|ите|или|ыли|ило|ыло|ено|ены|ить|ыть|ишь|уют|ует|ей|уй|ил|ыл|им|ым|ен|ят|ит|ыт|ую|ю)$')
VERB_A = re.compile(r'(?<=[ая])(?:ете|йте|ешь|нно|ла|на|ли|ем|ло|но|ет|ны|ть|й|л|н)$')
NOUN = re.compile(r'(?:иями|ией|иям|ием|иях|ями|ами|его|ого|ью|ию|ия|ья|ев|ов|ие|ье|еи|ии|ей|ой|ий|ям|ем|ам|ом|ах|ях|а|е|и|й|о|у|ы|ь|ю|я)$')


def region(word, start):
    for index in range(start+1, len(word)):
        if word[index-1] in VOWELS and word[index] not in VOWELS:
            return index+1
    return len(word)


def russian_stem(word):
    word = word.lower().replace('ё', 'е')
    if not re.fullmatch(r'[а-я]+', word):
        return word
    rv_start = next((i+1 for i, char in enumerate(word) if char in VOWELS), len(word))
    r2_start = region(word, region(word, 0))
    prefix, rv = word[:rv_start], word[rv_start:]
    removed = PERFECTIVE.sub('', rv)
    if removed == rv:
        removed = PERFECTIVE_A.sub('', rv)
    if removed != rv:
        rv = removed
    else:
        rv = REFLEXIVE.sub('', rv)
        adjective = ADJECTIVE.sub('', rv)
        if adjective != rv:
            rv = PARTICIPLE_A.sub('', PARTICIPLE.sub('', adjective))
        else:
            verb = VERB.sub('', rv)
            if verb == rv:
                verb = VERB_A.sub('', rv)
            rv = NOUN.sub('', rv) if verb == rv else verb
    rv = re.sub(r'и$', '', rv)
    result = prefix+rv
    derivation = re.search(r'ость?$', result)
    if derivation and derivation.start() >= r2_start:
        result = result[:derivation.start()]
    result = re.sub(r'ейше?$', '', result)
    result = re.sub(r'нн$', 'н', result)
    return re.sub(r'ь$', '', result)
