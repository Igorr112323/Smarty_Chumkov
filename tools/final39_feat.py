"""Series 39 pair-level features: text only, no identifiers, no fitted corpus IDs.

The feature extractor is shared by the training script and the frozen runtime,
so the exported weights can be evaluated by the same code path.
"""
from __future__ import annotations
import math
import re

WORD = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+(?:[-'][0-9A-Za-zА-Яа-яЁё]+)*")
SENT = re.compile(r"[^.!?;\n]+[.!?]*")
DIGIT = re.compile(r"\d+(?:[.,]\d+)?")
NUMWORDS = re.compile(r"(?<!\w)(?:ноль|один|одна|одно|два|две|три|четыре|пять|шесть|семь|восемь|девять|десять|"
                      r"одиннадцать|двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать|"
                      r"восемнадцать|девятнадцать|двадцать|тридцать|сорок|пятьдесят|шестьдесят|семьдесят|"
                      r"восемьдесят|девяносто|сто|двести|триста|четыреста|пятьсот|тысяча|миллион|миллиард)(?!\w)",
                      re.I)
STOP = frozenset(
    "и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее её мне было вот от меня еще ещё "
    "о из ему теперь когда даже ну вдруг ли если или ни быть был него до вас нибудь опять уж вам ведь там потом себя ничего ей "
    "может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того "
    "потому этого какой совсем ним здесь этом один почти мой тем чтобы нее неё сейчас были куда зачем всех никогда можно при "
    "наконец два об другой хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою "
    "этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю между является являются который которые которая "
    "которое которых котором которой этом эта эти того также однако при этом кроме того таким образом например частности "
    "данный данная данное данные данном данного указанный указано содержатся содержит представлены представлен "
    "информация сведения текст документ контекст источник материал отрывок вопрос ответ запрос".split()
)

SUFFIXES = ("иями", "ями", "ами", "ией", "ей", "ой", "ый", "ий", "ая", "яя", "ое", "ее", "ые", "ие", "ых", "их",
            "ому", "ему", "ами", "ять", "ить", "ать", "еть", "ует", "ает", "иет", "ся", "сь", "ов", "ев", "ах", "ях",
            "ом", "ем", "ам", "ям", "ую", "юю", "ия", "ие", "ий", "ей", "а", "е", "и", "о", "у", "ы", "ь", "я", "ю")


def stem(token):
    word = token.lower().replace("ё", "е")
    if word.isdigit():
        return word
    for suffix in SUFFIXES:
        if len(word) - len(suffix) >= 4 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word[:6] if len(word) > 6 else word


def content(tokens):
    return [t for t in tokens if t.isdigit() or (len(t) > 2 and t.lower().replace("ё", "е") not in STOP)]


def grams(seq, n):
    return {tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)}


def div(a, b):
    return a / b if b else 0.0


# phrase families observed in generated answers; they describe how an answer
# frames itself, not whether a particular fact is true
REFUSAL = re.compile(r"нет (?:точн\w* |полн\w* |прям\w* |конкретн\w* |достаточн\w* |подробн\w* )?"
                     r"(?:информац|сведен|ответ|данн|упомин|указан|описан)|"
                     r"не (?:указ|содерж|упом|говор|привед|сообщ|найден|удалось|наш|представ|раскры|опис|присутств|"
                     r"является|был|была|были|может|можно|имеет|имеют|относ|существ)|"
                     r"отсутству|недостаточн|нельзя (?:сказ|опред|установ|сдел)|невозможно|неясн|неизвестн", re.I)
META = re.compile(r"в (?:предоставленн|приведенн|указанн|данн|эт|текст|документ|контекст|источник|материал)\w*|"
                  r"по (?:предоставленн|данн|текст|документ)\w*|на (?:основе|ваш вопрос)|"
                  r"вопрос (?:не|касает)|в документах|в тексте|в контексте|согласно (?:текст|документ|контекст)", re.I)
HEDGE = re.compile(r"однако|тем не менее|при этом|кроме того|в частности|например|таким образом|"
                   r"следует отметить|стоит отметить|в целом|также|хотя|вероятно|возможно", re.I)
LIST = re.compile(r"(?:^|\n)\s*(?:\d+[.)]|[-*•])\s")


def features(answer, document, question=""):
    answer = answer or ""
    document = document or ""
    question = question or ""
    a_tokens = WORD.findall(answer)
    d_tokens = WORD.findall(document)
    a_stems = [stem(t) for t in content(a_tokens)]
    d_stems = [stem(t) for t in content(d_tokens)]
    a_set, d_set = set(a_stems), set(d_stems)
    a_bigrams, a_trigrams = grams(a_stems, 2), grams(a_stems, 3)
    d_bigrams, d_trigrams = grams(d_stems, 2), grams(d_stems, 3)
    hit = a_set & d_set
    missing = a_set - d_set
    long_missing = [s for s in missing if len(s) >= 6]
    numbers = set(DIGIT.findall(answer))
    doc_numbers = set(DIGIT.findall(document))
    number_hits = numbers & doc_numbers
    numwords = {w.lower() for w in NUMWORDS.findall(answer)}
    doc_numwords = {w.lower() for w in NUMWORDS.findall(document)}
    capitals = [t for t in a_tokens[1:] if t[:1].isupper()]
    cap_stems = {stem(t) for t in capitals}
    doc_cap_stems = {stem(t) for t in d_tokens if t[:1].isupper()}
    q_stems = {stem(t) for t in content(WORD.findall(question))}
    sentences = [s for s in SENT.findall(answer) if s.strip()]
    sent_scores = []
    for sentence in sentences:
        s_stems = [stem(t) for t in content(WORD.findall(sentence))]
        if len(s_stems) < 4:
            continue
        s_set = set(s_stems)
        sent_scores.append(div(len(s_set & d_set), len(s_set)))
    copied = [score for score in sent_scores if score >= 0.75]
    values = [
        math.log1p(len(answer)), math.log1p(len(a_tokens)), math.log1p(len(sentences)),
        div(len(answer), len(document) + 1),
        div(len(hit), len(a_set)), div(len(hit), len(d_set)),
        div(len(missing), len(a_set)), div(len(long_missing), len(a_set)),
        div(len(a_bigrams & d_bigrams), len(a_bigrams)), div(len(a_trigrams & d_trigrams), len(a_trigrams)),
        div(len(hit & q_stems), len(q_stems)), div(len(q_stems & d_set), len(q_stems)),
        div(len(hit & q_stems), len(a_set)),
        div(len(numbers), 1 + len(a_tokens) / 20), div(len(number_hits), len(numbers)),
        div(len(numbers - doc_numbers), 1 + len(numbers)), div(len(numwords - doc_numwords), 1 + len(numwords)),
        div(len(cap_stems), 1 + len(a_tokens) / 10), div(len(cap_stems & doc_cap_stems), len(cap_stems)),
        div(len(REFUSAL.findall(answer)), 1 + len(sentences)),
        div(len(META.findall(answer)), 1 + len(sentences)),
        div(len(HEDGE.findall(answer)), 1 + len(sentences)),
        div(len(LIST.findall(answer)), 1 + len(sentences)),
        float(bool(REFUSAL.search(answer[:120]))), float(bool(META.search(answer[:120]))),
        float(answer.rstrip().endswith("?")), div(answer.count("*") + answer.count("•"), 10),
        div(answer.count("\n"), 1 + len(sentences)), div(answer.count(":"), 1 + len(sentences)),
        div(len(copied), len(sent_scores)), div(sum(sent_scores), len(sent_scores)),
        div(min(len(answer), 40), 40),
        float("##" in document), div(len(document), 1 + len(answer)),
    ]
    return values


NAMES = [
    "log_answer_chars", "log_answer_tokens", "log_sentences", "answer_doc_ratio",
    "stem_recall", "stem_precision", "missing_ratio", "long_missing_ratio",
    "bigram_recall", "trigram_recall", "question_hit_recall", "question_in_doc",
    "question_share_of_answer", "number_density", "number_hit_ratio",
    "number_missing_ratio", "numword_missing_ratio", "capital_density", "capital_hit_ratio",
    "refusal_rate", "meta_rate", "hedge_rate", "list_rate",
    "refusal_head", "meta_head", "ends_question", "bullets", "newlines", "colons",
    "copied_sentence_rate", "mean_sentence_support", "short_answer", "doc_has_header", "doc_answer_ratio",
]
