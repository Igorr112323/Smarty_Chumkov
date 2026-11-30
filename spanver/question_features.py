"""15 вопросных признаков v26 — портированы в рантайм без внешних зависимостей.

Источник: `tools/question_aware_v26.py` (цикл v26). Функции перенесены дословно, чтобы признак,
посчитанный продуктом, совпадал с признаком, на котором обучалась модель: любое расхождение в
токенизации или в окне документа сдвигает скор и ломает воспроизводимость метрики.

Вход — вопрос, ответ и кандидат (start нужен для позиции), ничего больше: ни gold, ни разметки.
"""

import math
import re

WORD_RE = re.compile(r"[0-9a-zA-Zа-яё]+", re.IGNORECASE)
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")

QUESTION_TYPES = {
    "person": ("кто", "кем", "кого", "кому", "чей", "чья", "чьи", "какой человек", "какая женщина"),
    "place": ("где", "куда", "откуда", "в каком городе", "в какой стране", "в каком регионе"),
    "date": ("когда", "в каком году", "в каком веке", "какого года", "с какого года"),
    "number": ("сколько", "какова", "каков", "какой процент", "какая доля", "какая численность"),
    "reason": ("почему", "зачем", "по какой причине", "по каким причинам"),
    "how": ("как", "каким образом", "каким способом"),
    "org": ("какая организация", "какая компания", "какой орган", "какое учреждение", "какой вуз"),
}

STOP = {"и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все", "она",
        "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за", "бы", "по", "только", "ее",
        "мне", "было", "вот", "от", "меня", "еще", "нет", "о", "из", "ему", "теперь", "когда",
        "даже", "ну", "вдруг", "ли", "если", "уже", "или", "ни", "быть", "был", "него", "до",
        "вас", "нибудь", "опять", "уж", "вам", "ведь", "там", "потом", "себя", "ничего", "ей",
        "может", "они", "тут", "где", "есть", "надо", "ней", "для", "мы", "тебя", "их", "чем",
        "была", "сам", "чтоб", "без", "будто", "чего", "раз", "тоже", "себе", "под", "будет",
        "ж", "тогда", "кто", "этот", "того", "потому", "этого", "какой", "совсем", "ним", "здесь",
        "этом", "один", "почти", "мой", "тем", "чтобы", "нее", "сейчас", "были", "куда", "зачем",
        "всех", "никогда", "можно", "при", "наконец", "два", "об", "другой", "хоть", "после",
        "над", "больше", "тот", "через", "эти", "нас", "про", "всего", "них", "какая", "много",
        "разве", "три", "эту", "моя", "впрочем", "хорошо", "свою", "этой", "перед", "иногда",
        "лучше", "чуть", "том", "нельзя", "такой", "им", "более", "всегда", "конечно", "всю",
        "между"}


def words(text):
    return [word.lower() for word in WORD_RE.findall(text or "")]


def content(text):
    return [word for word in words(text) if word not in STOP and len(word) > 2]


def sentences(text):
    parts = [part.strip() for part in SENT_SPLIT.split(text or "") if part.strip()]
    return parts or [text or ""]


def bm25(query, document, k1=1.2, b=0.75):
    query_tokens = content(query)
    if not query_tokens or not document:
        return 0.0
    doc_tokens = words(document)
    if not doc_tokens:
        return 0.0
    freq = {}
    for token in doc_tokens:
        freq[token] = freq.get(token, 0) + 1
    average = max(len(doc_tokens), 1)
    score = 0.0
    for token in set(query_tokens):
        if token not in freq:
            continue
        idf = math.log(1 + (average - freq[token] + 0.5) / (freq[token] + 0.5))
        score += idf * (freq[token] * (k1 + 1)) / (freq[token] + k1 * (1 - b + b * len(doc_tokens) / average))
    return score / max(len(set(query_tokens)), 1)


def question_type(question):
    lowered = (question or "").lower().strip()
    for name, patterns in QUESTION_TYPES.items():
        for pattern in patterns:
            if lowered.startswith(pattern) or f" {pattern} " in f" {lowered} ":
                return name
    return "what"


def entity_type(candidate):
    text = (candidate or "").strip()
    lowered = text.lower()
    if re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", lowered) or re.search(r"\bгод", lowered):
        return "date"
    if re.search(r"\d", lowered):
        return "number"
    if re.search(r"[«\"]", text):
        return "org"
    tokens = [token for token in text.split() if token[:1].isupper()]
    if len(tokens) >= 2:
        return "person"
    if len(tokens) == 1 and len(tokens[0]) > 2:
        return "org"
    if lowered.startswith(("в ", "на ", "под ")):
        return "place"
    return "what"


def window_text(document, candidate, size=400):
    target = words(candidate)
    best, best_hit = "", 0
    for sentence in sentences(document):
        sentence_words = set(words(sentence))
        hit = len(set(target) & sentence_words)
        if hit > best_hit:
            best, best_hit = sentence, hit
    return (best or (document or ""))[:size]


def question_features(question, answer, document, candidate, start):
    """Ровно те 15 значений и в том же порядке, что в tools/question_aware_v26.features."""
    question = question or ""
    answer = answer or ""
    document = document or ""
    candidate = candidate or ""
    window = window_text(document, candidate)
    q_content = set(content(question))
    c_words = set(words(candidate))
    w_words = set(words(window))
    overlap_candidate = len(q_content & c_words) / max(len(q_content), 1)
    overlap_window = len(q_content & w_words) / max(len(q_content), 1)
    q_type = question_type(question)
    e_type = entity_type(candidate)
    return [
        bm25(question, candidate),
        bm25(question, window),
        bm25(candidate, window),
        overlap_candidate,
        overlap_window,
        float(q_type == e_type),
        float(q_type == "what" or e_type == "what"),
        float(q_type == "number" and e_type == "number"),
        float(q_type == "date" and e_type == "date"),
        float(q_type == "person" and e_type == "person"),
        len(candidate) / max(len(answer), 1),
        len(candidate) / max(len(question), 1),
        math.log1p(len(candidate)),
        len(q_content),
        start / max(len(answer), 1),
    ]
