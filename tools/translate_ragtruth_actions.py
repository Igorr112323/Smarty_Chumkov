"""RAGTruth_en → ru: перевод целых полей на раннере GitHub Actions + перенос span-разметки.

Почему раннер: в песочнице внешние переводчики и HF недоступны (TLS EOF), у runner'а GitHub Actions
интернет есть (в v22 там скачивался rubert-base). Поэтому модель качается и работает в workflow
`.github/workflows/translate_ragtruth.yml`, а в ветку попадают только данные и статистика.

Схема:
  1. `plan`     — объём, разбиение на шарды (детерминированно, баланс по символам);
  2. `translate`— один шард: документы и ответы переводятся **целиком**, ответ при необходимости
                  режется на крупные куски (NLLB упирается в 1024 позиции) на границах предложений,
                  куски сохраняются с координатами в английском тексте — это нужно для переноса спанов;
                  спаны переводятся отдельными короткими вызовами как подсказка для выравнивания;
  3. `align`    — склейка шардов, перенос спанов: точное совпадение → регистронезависимое →
                  нормализованное → нечёткое (difflib) в пределах своего куска → по всему ответу;
                  иначе спан помечается `unverified`;
  4. `verify`   — самопроверка инвариантов готового датасета;
  5. `mock`     — локальный тест конвейера без модели (ru = en), проверка, что выравнивание
                  находит 100 % спанов при идентичном тексте.

Разметка (`label_type`, `meta`) не переводится. `end` в исходном RAGTruth НЕ включается, в выходном
датасете приводится к включительному (конвенция репозитория: `response_ru[start:end+1] == text`).
Held-out не читается, документы из mFAVA/наших корпусов проверяются на пересечение и отбрасываются.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

RESP_PATH = ROOT / "Dataset/RAGTruth_en/response.jsonl"
SRC_PATH = ROOT / "Dataset/RAGTruth_en/source_info.jsonl"
OUT_DIR = ROOT / "artifacts/ragtruth_ru"
SHARD_DIR = OUT_DIR / "shards"

CHUNK_CHARS = 700          # документы: куски по предложениям ≤ 700 знаков
RESPONSE_UNIT = "sentence"  # ответы: единица перевода — предложение (нужно для переноса спанов)
SENT_RE = re.compile(r"[^.!?…]+[.!?…]*\s*")
WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+(?:[-'][0-9A-Za-zА-Яа-яЁё]+)*")
LABEL_TYPES = ("Evident Conflict", "Evident Baseless Info", "Subtle Baseless Info", "Subtle Conflict")


# ------------------------------------------------------------------ чтение данных
def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def sha256_text(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_sources():
    return {row["source_id"]: row for row in read_jsonl(SRC_PATH)}


def source_text(source):
    """Текст документа: строка как есть, словарь — JSON-текст (Data2txt в RAGTruth structured).

    В RAGTruth 2 022 из 2 965 документов — словари (name/address/city/...). Их нельзя отдать в
    переводчик как есть, поэтому сериализуем в JSON-строку и переводим как текст.
    """
    value = (source or {}).get("source_info")
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value or ""


def load_responses():
    return read_jsonl(RESP_PATH)


def scope_responses(responses, scope):
    """scope=spans — только ответы с разметкой (то, что даёт новые метки); all — все."""
    if scope == "all":
        return list(responses)
    return [row for row in responses if row.get("labels")]


def split_chunks(text, limit=CHUNK_CHARS):
    """Режет текст на куски ≤ limit знаков, по возможности на границах предложений.

    Возвращает список (start, end) в исходном тексте (end исключительный).
    """
    text = text or ""
    if not text:
        return []
    bounds = [(match.start(), match.end()) for match in SENT_RE.finditer(text)]
    if not bounds or bounds[-1][1] < len(text):
        bounds.append((bounds[-1][1] if bounds else 0, len(text)))
    chunks = []
    start = None
    end = None
    for left, right in bounds:
        if start is None:
            start, end = left, right
            continue
        if right - start <= limit:
            end = right
        else:
            chunks.append((start, end))
            start, end = left, right
    chunks.append((start, end))
    # слишком длинные куски режем по пробелам
    final = []
    for left, right in chunks:
        while right - left > limit:
            cut = text.rfind(" ", left, left + limit)
            if cut <= left:
                cut = left + limit
            final.append((left, cut))
            left = cut
        final.append((left, right))
    return [(left, right) for left, right in final if text[left:right].strip()]


def split_sentences(text, min_chars=12):
    """Предложения с координатами (end исключительный), соседние короткие склеиваются.

    Единица перевода. Склеиваются только совсем короткие обрывки (< min_chars): склейка «до N знаков»
    здесь непригодна — предложения короче N, и тогда весь документ схлопывается в один кусок.
    """
    text = text or ""
    if not text:
        return []
    raw = [(match.start(), match.end()) for match in SENT_RE.finditer(text)]
    if not raw or raw[-1][1] < len(text):
        raw.append(((raw[-1][1] if raw else 0), len(text)))
    merged = []
    for left, right in raw:
        if merged:
            left = merged[-1][1]  # закрываем возможные зазоры (обрывки пунктуации) — покрытие без дыр
            if right <= left:
                continue
        if merged and (right - left < min_chars or merged[-1][1] - merged[-1][0] < min_chars):
            merged[-1] = (merged[-1][0], right)
        else:
            merged.append((left, right))
    return [(left, right) for left, right in merged if text[left:right].strip()]


def build_plan(responses, sources, scope, shards, limit=0):
    """Детерминированный план: элементы (документ / ответ / спан) и их шарды."""
    chosen = scope_responses(responses, scope)
    if limit:
        chosen = chosen[:limit]
    items = []
    docs = {}
    for row in chosen:
        source = sources.get(row["source_id"])
        if source is not None:
            docs[row["source_id"]] = source
    for source_id in sorted(docs, key=lambda value: int(value) if str(value).isdigit() else value):
        items.append({"kind": "doc", "key": str(source_id), "chars": len(source_text(docs[source_id]))})
    for row in chosen:
        items.append({"kind": "response", "key": str(row["id"]), "chars": len(row.get("response") or "")})
        for index, label in enumerate(row.get("labels") or []):
            items.append({"kind": "span", "key": f"{row['id']}:{index}",
                          "chars": len(label.get("text") or "")})
    # баланс: тяжёлые элементы первыми, каждому — наименее загруженный шард
    order = sorted(range(len(items)), key=lambda index: (-items[index]["chars"], items[index]["kind"],
                                                         items[index]["key"]))
    load = [0] * shards
    for index in order:
        target = min(range(shards), key=lambda value: (load[value], value))
        items[index]["shard"] = target
        load[target] += items[index]["chars"]
    return chosen, items, load


# ------------------------------------------------------------------ переводчики
class BaseTranslator:
    name = "base"
    max_batch = 8
    max_chars = 3500

    def sub_batches(self, texts):
        """Дробит список текстов: не больше `max_batch` последовательностей и `max_chars` знаков.

        Без этого батч из ~180 коротких предложений (документ, нарезанный по предложениям) роняет
        процесс по памяти: энкодер NLLB-600M на таком батче занимает десятки гигабайт.
        """
        batch, chars = [], 0
        for text in texts:
            if batch and (len(batch) >= self.max_batch or chars + len(text) > self.max_chars):
                yield batch
                batch, chars = [], 0
            batch.append(text)
            chars += len(text)
        if batch:
            yield batch

    def translate_batch(self, texts):
        results = []
        for part in self.sub_batches(texts):
            results.extend(self.translate_part(part))
        return results

    def translate_part(self, texts):
        raise NotImplementedError


class Ct2Nllb(BaseTranslator):
    """NLLB-200-distilled-600M, сконвертированный в CTranslate2 int8 (быстро на CPU)."""

    def __init__(self, hub_id, workdir, threads=4, quantization="int8"):
        import ctranslate2
        from transformers import AutoTokenizer

        workdir = Path(workdir)
        model_dir = workdir / f"{hub_id.replace('/', '_')}-{quantization}"
        if not (model_dir / "model.bin").is_file():
            model_dir.mkdir(parents=True, exist_ok=True)
            converter = ctranslate2.converters.TransformersConverter(hub_id)
            converter.convert(str(model_dir), quantization=quantization, force=True)
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
        self.tokenizer.src_lang = "eng_Latn"
        self.target = self.tokenizer.convert_tokens_to_ids("rus_Cyrl")
        self.engine = ctranslate2.Translator(str(model_dir), device="cpu", compute_type=quantization,
                                             intra_threads=threads, inter_threads=1)
        self.name = f"ct2-nllb-{quantization}"
        self.max_batch = 16

    def translate_part(self, texts):
        batches = [self.tokenizer(text, truncation=True, max_length=508)["input_ids"] for text in texts]
        tokens = [self.tokenizer.convert_ids_to_tokens(batch) for batch in batches]
        results = self.engine.translate_batch(tokens, target_prefix=[[self.target]] * len(tokens),
                                              beam_size=1, max_decoding_length=520,
                                              batch_type="examples", replace_unknowns=True)
        return [self.tokenizer.decode(self.tokenizer.convert_tokens_to_ids(hypothesis[0]["tokens"]),
                                      skip_special_tokens=True) for hypothesis in results]


class HfNllb(BaseTranslator):
    """Запасной вариант: NLLB в transformers (медленнее, но без конвертации)."""

    def __init__(self, hub_id, threads=4):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        torch.set_num_threads(threads)
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(hub_id)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(hub_id)
        self.model.eval()
        self.bos = self.tokenizer.convert_tokens_to_ids("rus_Cyrl")
        self.tokenizer.src_lang = "eng_Latn"
        self.name = "hf-nllb"
        self.max_batch = 24
        self.max_chars = 5000

    def translate_part(self, texts):
        batch = self.tokenizer(texts, return_tensors="pt", padding=True, truncation=True, max_length=508)
        longest = int(batch["input_ids"].shape[1])
        limit = max(32, min(512, int(longest * 2.2) + 8))
        with self.torch.no_grad():
            output = self.model.generate(**batch, forced_bos_token_id=self.bos, num_beams=1,
                                         max_length=limit)
        return self.tokenizer.batch_decode(output, skip_special_tokens=True)


class Ct2Marian(BaseTranslator):
    """Альтернатива поменьше и побыстрее: Helsinki-NLP/opus-mt-en-ru через CTranslate2."""

    def __init__(self, hub_id, workdir, threads=4, quantization="int8"):
        import ctranslate2
        from transformers import MarianTokenizer

        workdir = Path(workdir)
        model_dir = workdir / f"{hub_id.replace('/', '_')}-{quantization}"
        if not (model_dir / "model.bin").is_file():
            model_dir.mkdir(parents=True, exist_ok=True)
            converter = ctranslate2.converters.TransformersConverter(hub_id)
            converter.convert(str(model_dir), quantization=quantization, force=True)
        self.tokenizer = MarianTokenizer.from_pretrained(str(model_dir))
        self.engine = ctranslate2.Translator(str(model_dir), device="cpu", compute_type=quantization,
                                             intra_threads=threads, inter_threads=1)
        self.name = f"ct2-{hub_id.split('/')[-1]}-{quantization}"
        self.max_batch = 16

    def translate_part(self, texts):
        batches = [self.tokenizer(text, truncation=True, max_length=504)["input_ids"] for text in texts]
        tokens = [self.tokenizer.convert_ids_to_tokens(batch) for batch in batches]
        results = self.engine.translate_batch(tokens, beam_size=1, max_decoding_length=520,
                                              batch_type="examples", replace_unknowns=True)
        return [self.tokenizer.decode(self.tokenizer.convert_ids_to_tokens(hypothesis[0]["tokens"]),
                                      skip_special_tokens=True) for hypothesis in results]


class HfMarian(BaseTranslator):
    def __init__(self, hub_id, threads=4):
        import torch
        from transformers import MarianMTModel, MarianTokenizer

        torch.set_num_threads(threads)
        self.torch = torch
        self.tokenizer = MarianTokenizer.from_pretrained(hub_id)
        self.model = MarianMTModel.from_pretrained(hub_id)
        self.model.eval()
        self.name = "hf-opus-mt-en-ru"
        self.max_batch = 8

    def translate_part(self, texts):
        batch = self.tokenizer(texts, return_tensors="pt", padding=True, truncation=True, max_length=504)
        longest = int(batch["input_ids"].shape[1])
        limit = max(32, min(512, int(longest * 2.2) + 8))
        with self.torch.no_grad():
            output = self.model.generate(**batch, num_beams=1, max_length=limit)
        return self.tokenizer.batch_decode(output, skip_special_tokens=True)


def build_translator(engine, threads=4, workdir=None):
    workdir = Path(workdir or (Path.home() / ".cache/ragtruth_ct2"))
    workdir.mkdir(parents=True, exist_ok=True)
    attempts = []
    order = {"auto": ["ct2-nllb", "hf-nllb", "ct2-opus", "hf-opus"],
             "nllb": ["ct2-nllb", "hf-nllb"],
             "opus": ["ct2-opus", "hf-opus"]}.get(engine, [engine])
    for name in order:
        started = time.time()
        try:
            if name == "ct2-nllb":
                translator = Ct2Nllb("facebook/nllb-200-distilled-600M", workdir, threads)
            elif name == "hf-nllb":
                translator = HfNllb("facebook/nllb-200-distilled-600M", threads)
            elif name == "ct2-opus":
                translator = Ct2Marian("Helsinki-NLP/opus-mt-en-ru", workdir, threads)
            elif name == "hf-opus":
                translator = HfMarian("Helsinki-NLP/opus-mt-en-ru", threads)
            else:
                raise ValueError(name)
        except Exception as error:  # noqa: BLE001 — важен любой сбой загрузки/конвертации
            attempts.append({"engine": name, "error": f"{type(error).__name__}: {error}",
                             "seconds": round(time.time() - started, 1)})
            print(f"  движок {name} недоступен: {type(error).__name__}: {error}", flush=True)
            continue
        attempts.append({"engine": name, "error": None, "seconds": round(time.time() - started, 1)})
        translator.attempts = attempts
        return translator
    raise RuntimeError(f"не удалось поднять ни один движок: {json.dumps(attempts, ensure_ascii=False)}")


# ------------------------------------------------------------------ normalisation / выравнивание
DROP_CHARS = set("«»\"'“”„.,;:!?()[]{}—–-…/\\|*_`~^<>=+$%#@&\r\n\t")
SPACES = set(" \u00a0\u202f")


def normalize_with_map(text):
    """Нормализованная строка + карта «индекс в нормализованной → индекс в исходной»."""
    out = []
    mapping = []
    pending_space = False
    for index, char in enumerate(text):
        if char in SPACES:
            pending_space = bool(out)
            continue
        lowered = char.lower()
        if lowered in DROP_CHARS:
            continue
        if pending_space:
            out.append(" ")
            mapping.append(index)
            pending_space = False
        out.append(lowered)
        mapping.append(index)
    return "".join(out), mapping


def find_unique(haystack, needle):
    first = haystack.find(needle)
    if first < 0:
        return -1
    if haystack.find(needle, first + 1) >= 0:
        return -2  # неоднозначно
    return first


def match_span(ru_text, candidate, exact_only=False):
    """Ищет перевод английского спана в русском тексте. Возвращает (start, end, method, score)."""
    if not ru_text or not candidate:
        return None
    candidate = candidate.strip()
    if not candidate:
        return None
    # 1. точное вхождение (в исходном регистре)
    position = find_unique(ru_text, candidate)
    if position >= 0:
        return position, position + len(candidate), "exact", 1.0
    if exact_only:
        return None
    # 2. без учёта регистра
    lowered_text = ru_text.lower()
    position = find_unique(lowered_text, candidate.lower())
    if position >= 0:
        return position, position + len(candidate), "casefold", 1.0
    # 3. нормализованное совпадение (пунктуация, кавычки, пробелы)
    norm_text, mapping = normalize_with_map(ru_text)
    norm_candidate, _ = normalize_with_map(candidate)
    if norm_candidate:
        position = find_unique(norm_text, norm_candidate)
        if position >= 0:
            start = mapping[position]
            end = mapping[position + len(norm_candidate) - 1] + 1
            return start, end, "normalized", 1.0
    # 4. нечёткое выравнивание по словам внутри текста
    words = [(match.start(), match.end(), match.group(0).lower()) for match in WORD_RE.finditer(ru_text)]
    needle_words = [match.group(0).lower() for match in WORD_RE.finditer(candidate)]
    if not words or not needle_words:
        return None
    size = len(needle_words)
    best = (0.0, None, None)
    second = 0.0
    variants = {max(2, size - 2), max(2, size - 1), size, size + 1, size + 2}
    for width in variants:
        if width > len(words):
            continue
        for offset in range(0, len(words) - width + 1):
            window = " ".join(word for _, _, word in words[offset:offset + width])
            score = SequenceMatcher(None, " ".join(needle_words), window).ratio()
            if score > best[0]:
                second = best[0]
                best = (score, words[offset][0], words[offset + width - 1][1])
            elif score > second:
                second = score
    if best[0] >= 0.75 and best[0] - second >= 0.05:
        return best[1], best[2], "fuzzy", round(best[0], 4)
    return None


def positions_of(haystack, needle):
    found = []
    index = haystack.find(needle)
    while index >= 0:
        found.append(index)
        if len(found) > 200:
            break
        index = haystack.find(needle, index + 1)
    return found


def nearest_position(text, needle, expected):
    """Ближайшее к ожидаемой позиции вхождение (в т.ч. нечувствительное к регистру)."""
    needle = (needle or "").strip()
    if not needle:
        return None
    spots = positions_of(text, needle)
    if not spots:
        spots = positions_of(text.lower(), needle.lower())
    if not spots:
        return None
    return min(spots, key=lambda value: abs(value - expected))


def fuzzy_ratio_window(text, needle, low, high, threshold):
    """Нечёткое окно в пределах [low, high): возвращает (start, end, score) или None."""
    needle = (needle or "").strip()
    if not needle or not text:
        return None
    words = [(match.start(), match.end(), match.group(0).lower())
             for match in WORD_RE.finditer(text) if low <= match.start() < high]
    tokens = [match.group(0).lower() for match in WORD_RE.finditer(needle)]
    if not words or not tokens:
        return None
    size = len(tokens)
    best = (0.0, None, None)
    target = " ".join(tokens)
    for width in {max(2, size - 2), max(2, size - 1), size, size + 1, size + 2}:
        if width > len(words):
            continue
        for offset in range(0, len(words) - width + 1):
            window = " ".join(item[2] for item in words[offset:offset + width])
            score = SequenceMatcher(None, target, window).ratio()
            if score > best[0]:
                best = (score, words[offset][0], words[offset + width - 1][1])
    if best[0] >= threshold:
        return best[1], best[2], best[0]
    return None


def cyrillic_share(text):
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return 0.0
    cyrillic = sum(1 for char in letters if "а" <= char.lower() <= "я" or char.lower() == "ё")
    return round(cyrillic / len(letters), 4)


# ------------------------------------------------------------------ translate
def translate_shard(args):
    sources = load_sources()
    responses = load_responses()
    chosen, items, _load = build_plan(responses, sources, args.scope, args.shards, args.limit)
    mine = [item for item in items if item["shard"] == args.shard and item["chars"] > 0]
    if args.kind != "all":
        mine = [item for item in mine if item["kind"] == args.kind]
    if args.max_chars:
        picked, total = [], 0
        for item in mine:
            if total + item["chars"] > args.max_chars:
                continue
            picked.append(item)
            total += item["chars"]
        mine = picked
    by_response = {str(row["id"]): row for row in chosen}
    print(f"шард {args.shard}/{args.shards}: элементов {len(mine)}, "
          f"символов {sum(item['chars'] for item in mine)}", flush=True)

    translator = build_translator(args.engine, args.threads, args.workdir)
    print(f"движок: {translator.name}", flush=True)
    SHARD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SHARD_DIR / f"shard_{args.shard:03d}.jsonl"
    done = set()
    shared = set() if args.ignore_progress else load_progress()
    if shared:
        print(f"  общий прогресс: уже переведено {len(shared)} элементов", flush=True)
    if out_path.exists() and not args.fresh:
        for row in read_jsonl(out_path):
            done.add((row["kind"], row["key"]))
        print(f"  уже переведено {len(done)} элементов — продолжаю", flush=True)
    handle = open(out_path, "a", encoding="utf-8")

    started = time.time()
    chars_done = 0
    translated_items = 0
    pending = []  # (item, chunks, pieces)

    def flush():
        nonlocal chars_done, translated_items
        if not pending:
            return
        texts = [piece for _item, _chunks, pieces in pending for piece in pieces]
        results = translator.translate_batch(texts)
        cursor = 0
        for item, chunks, _pieces in pending:
            ru_parts = results[cursor:cursor + len(chunks)]
            cursor += len(chunks)
            chunks_out = []
            for index, ((left, right), value) in enumerate(zip(chunks, ru_parts)):
                piece = (value or "").strip()
                if index < len(chunks) - 1:
                    piece += " "
                chunks_out.append({"start": left, "end": right, "ru": piece})
            record = {"kind": item["kind"], "key": item["key"], "en_chars": item["chars"],
                      "chunks": chunks_out, "ru": "".join(part["ru"] for part in chunks_out),
                      "engine": translator.name}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            chars_done += item["chars"]
            translated_items += 1
        pending.clear()
        handle.flush()

    last_report = time.time()

    def en_text(item):
        if item["kind"] == "doc":
            return source_text(sources[item["key"]])
        if item["kind"] == "response":
            return by_response[item["key"]].get("response") or ""
        response_id, index = item["key"].split(":")
        return (by_response[response_id].get("labels") or [])[int(index)].get("text") or ""

    for item in mine:
        if (item["kind"], item["key"]) in done:
            continue
        if f"{item['kind']}:{item['key']}" in shared:
            continue
        text = en_text(item)
        if item["kind"] == "span":
            chunks, pieces = [(0, len(text))], [text]
        else:
            # и документы, и ответы переводим по предложениям: NLLB теряет содержимое на длинных
            # кусках (отношение длин 0.71 при кусках 700 знаков и 1.00 при переводе по предложениям),
            # а длинный «кусок» к тому же не влезает в 508 токенов и обрезается вместе с содержимым
            chunks = split_sentences(text)
            pieces = [text[left:right] for left, right in chunks]
        if not pieces:
            continue
        pending.append((item, chunks, pieces))
        pieces_total = sum(len(parts) for _, _, parts in pending)
        if len(pending) >= 12 or pieces_total >= 24 or \
                sum(len(piece) for _, _, parts in pending for piece in parts) >= 9000:
            flush()
        if time.time() - last_report > 30:
            elapsed = time.time() - started
            rate = chars_done / elapsed if elapsed else 0.0
            print(f"  {translated_items}/{len(mine)} элементов, {chars_done} знаков, "
                  f"{rate:.0f} знаков/с", flush=True)
            last_report = time.time()
        if args.max_minutes and (time.time() - started) / 60 > args.max_minutes:
            print("  достигнут лимит времени шарда — останавливаюсь аккуратно", flush=True)
            break
    flush()
    handle.close()
    elapsed = time.time() - started
    meta = {"shard": args.shard, "shards": args.shards, "engine": translator.name,
            "engine_attempts": getattr(translator, "attempts", []),
            "seconds": round(elapsed, 1), "chars": chars_done, "items": translated_items,
            "chars_per_second": round(chars_done / elapsed, 1) if elapsed else 0.0,
            "file": str(out_path.relative_to(ROOT)), "file_sha256": sha256_file(out_path)}
    (SHARD_DIR / f"shard_{args.shard:03d}.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("итог шарда:", json.dumps(meta, ensure_ascii=False), flush=True)
    return meta


def text_of(item, sources, by_response):
    if item["kind"] == "doc":
        return source_text(sources[item["key"]])
    return by_response[item["key"]].get("response") or ""


# ------------------------------------------------------------------ align
def progress_path():
    return OUT_DIR / "progress.json"


def load_progress():
    path = progress_path()
    if not path.is_file():
        return set()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    return {f"{item['kind']}:{item['key']}" for item in payload.get("items", [])}


def _bundle_row(row):
    """Reject incomplete translations before a current bundle can be touched."""
    if not isinstance(row, dict) or row.get("kind") not in {"doc", "response", "span"}:
        raise ValueError("invalid translation bundle row kind")
    if not isinstance(row.get("key"), str) or not row["key"]:
        raise ValueError("translation bundle requires nonempty string keys")
    if not isinstance(row.get("ru"), str) or not row["ru"].strip():
        raise ValueError("empty translation cannot replace or enter a bundle")
    if type(row.get("en_chars")) is not int or row["en_chars"] <= 0:
        raise ValueError("translation bundle requires positive source length")
    return row["kind"], row["key"]


def bundle_shards():
    """Lossless, atomic union of the previous bundle and completed shard rows.

    Empty/duplicate-only shards are a byte-preserving no-op. Malformed,
    empty-translation or conflicting rows fail before writing. A partial run
    can append new keys, never remove old ones or silently replace a translation.
    """
    rows = {}
    if BUNDLE_PATH.is_file():
        with gzip.open(BUNDLE_PATH, "rt", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    key = _bundle_row(row)
                    if key in rows and rows[key] != row:
                        raise ValueError("conflicting translation keys in existing bundle")
                    rows[key] = row
    before = len(rows)
    for path in sorted(SHARD_DIR.glob("shard_*.jsonl")):
        for row in read_jsonl(path):
            key = _bundle_row(row)
            if key in rows and rows[key] != row:
                raise ValueError("conflicting translation cannot overwrite existing bundle key")
            rows[key] = row
    if not rows:
        raise ValueError("no completed translations; refuse an empty bundle")
    changed = len(rows) != before or not BUNDLE_PATH.is_file()
    if changed:
        BUNDLE_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=BUNDLE_PATH.parent,
                                             prefix=".translations-", suffix=".tmp", delete=False) as handle:
                temporary = Path(handle.name)
                # Fixed gzip metadata makes a completed union reproducible.
                with gzip.GzipFile(filename="", fileobj=handle, mode="wb", mtime=0) as compressed:
                    for key in sorted(rows):
                        compressed.write((json.dumps(rows[key], ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, BUNDLE_PATH)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return {"file": str(BUNDLE_PATH.relative_to(ROOT)), "rows": len(rows), "rows_before": before,
            "rows_added": len(rows) - before, "byte_preserving_noop": not changed,
            "bytes": BUNDLE_PATH.stat().st_size, "sha256": sha256_file(BUNDLE_PATH)}


def save_progress(keys):
    items = []
    for value in sorted(keys):
        kind, _, key = value.partition(":")
        items.append({"kind": kind, "key": key})
    payload = {"items": items,
               "count": len(keys), "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    progress_path().write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


BUNDLE_PATH = OUT_DIR / "translations.jsonl.gz"


def load_shards(shard_filter=None):
    data = {"doc": {}, "response": {}, "span": {}}
    metas = []
    # переводы прошлых прогонов: гзип-сборка из merge-джобы (артефакты Actions из песочницы недоступны)
    if BUNDLE_PATH.is_file():
        with gzip.open(BUNDLE_PATH, "rt", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    data[row["kind"]][row["key"]] = row
    for path in sorted(SHARD_DIR.glob("shard_*.jsonl")):
        index = int(path.stem.split("_")[1])
        if shard_filter is not None and index not in shard_filter:
            continue
        for row in read_jsonl(path):
            data[row["kind"]][row["key"]] = row
    for path in sorted(SHARD_DIR.glob("shard_*.meta.json")):
        metas.append(json.loads(path.read_text(encoding="utf-8")))
    return data, metas


def our_documents():
    """Нормализованные хэши документов наших корпусов — для проверки пересечения."""
    hashes = {}
    paths = [("gold_v3", ROOT / "artifacts/gold_v3.jsonl"),
             ("mfava_v3", ROOT / "artifacts/mfava_train_v3.jsonl"),
             ("v19_clause", ROOT / "artifacts/ru_clause_gen_v19.jsonl"),
             ("v26_rushallu_style", ROOT / "artifacts/rushallu_style_v26.jsonl")]
    for name, path in paths:
        if not path.is_file():
            continue
        for row in read_jsonl(path):
            document = row.get("document_text") or ""
            if document:
                hashes.setdefault(sha256_text(normalize_with_map(document)[0]), []).append(name)
    csv_dir = ROOT / "Dataset/1_rushallu_rag_gold"
    if csv_dir.is_dir():
        import csv

        for path in sorted(csv_dir.glob("*.csv")):
            with open(path, encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    document = row.get("document_text") or row.get("context") or ""
                    if document:
                        hashes.setdefault(sha256_text(normalize_with_map(document)[0]), []).append(
                            f"rushallu:{path.name}")
    return hashes


def align(args):
    sources = load_sources()
    responses = load_responses()
    chosen = scope_responses(responses, args.scope)
    if args.limit:
        chosen = chosen[:args.limit]
    data, metas = load_shards()
    keys = {f"doc:{key}" for key in data["doc"]} | {f"response:{key}" for key in data["response"]} \
        | {f"span:{key}" for key in data["span"]}
    progress = load_progress() | keys
    try:
        payload = save_progress(progress)
    except OSError as exc:  # прогресс — вспомогательный файл, из-за него прогон не теряем
        print(f"прогресс не сохранён: {exc}", flush=True)
        payload = {"count": len(progress)}
    print(f"прогресс: {payload['count']} элементов (в этом прогоне {len(keys)})", flush=True)
    foreign = our_documents()
    print(f"шардов: {len(metas)}, документов переведено {len(data['doc'])}, "
          f"ответов {len(data['response'])}, спанов-подсказок {len(data['span'])}", flush=True)

    rows = []
    stats = {
        "method": {}, "by_label_type": {}, "unverified_by_label_type": {},
        "pairs_total": len(chosen), "pairs_written": 0, "pairs_dropped": {},
        "spans_total": 0, "spans_verified": 0, "spans_unverified": 0, "spans_relaxed": 0,
        "overlap_discarded": [], "documents_missing": 0, "responses_missing": 0,
        "cyrillic": {"lt_0.6": 0, "lt_0.85": 0, "samples": []},
        "length_ratio": [], "response_ratio": [], "score_fuzzy": [],
    }
    for row in chosen:
        response_record = data["response"].get(str(row["id"]))
        document_record = data["doc"].get(str(row["source_id"]))
        if response_record is None:
            stats["responses_missing"] += 1
            stats["pairs_dropped"]["ответ не переведён"] = stats["pairs_dropped"].get("ответ не переведён", 0) + 1
            continue
        if document_record is None:
            stats["documents_missing"] += 1
            stats["pairs_dropped"]["документ не переведён"] = stats["pairs_dropped"].get("документ не переведён", 0) + 1
            continue
        document_ru = document_record["ru"]
        document_en = source_text(sources.get(row["source_id"]))
        key = sha256_text(normalize_with_map(document_en)[0])
        if key in foreign:
            stats["overlap_discarded"].append({"id": row["id"], "source_id": row["source_id"],
                                               "match": sorted(set(foreign[key]))})
            stats["pairs_dropped"]["пересечение документа с нашими корпусами"] = \
                stats["pairs_dropped"].get("пересечение документа с нашими корпусами", 0) + 1
            continue
        text_ru = response_record["ru"]
        chunks = response_record["chunks"]
        spans_out = []
        for index, label in enumerate(row.get("labels") or []):
            stats["spans_total"] += 1
            label_type = label.get("label_type") or ""
            hint = (data["span"].get(f"{row['id']}:{index}") or {}).get("ru") or ""
            start_en = int(label.get("start", 0))
            # кусок русского ответа, в который попал спан
            owner_index = None
            for position, chunk in enumerate(chunks):
                if chunk["start"] <= start_en < chunk["end"]:
                    owner_index = position
                    break
            starts = [0]
            for chunk in chunks[:-1]:
                starts.append(starts[-1] + len(chunk["ru"]))
            span_ru_len = max(len((label.get("text") or "")) , 1)
            found = None
            if owner_index is not None:
                # 1) своё предложение/кусок: точное → нормализованное → нечёткое
                lo = starts[owner_index]
                hi = lo + len(chunks[owner_index]["ru"])
                found = match_span(chunks[owner_index]["ru"], hint)
                if found is not None:
                    found = (found[0] + lo, found[1] + lo, found[2], found[3], "own")
                else:
                    # 2) окно из соседних предложений (±1): локальный поиск по позиции
                    left = starts[max(0, owner_index - 1)]
                    right = starts[min(len(chunks) - 1, owner_index + 1)] + \
                        len(chunks[min(len(chunks) - 1, owner_index + 1)]["ru"])
                    local = fuzzy_ratio_window(text_ru, hint, left, right, 0.65)
                    if local is not None:
                        found = (local[0], local[1], "fuzzy_local", round(local[2], 4), "window")
                    else:
                        # 3) весь ответ, но привязка к ожидаемой позиции
                        expected = lo + int(len(chunks[owner_index]["ru"]) *
                                            (start_en - chunks[owner_index]["start"]) /
                                            max(chunks[owner_index]["end"] - chunks[owner_index]["start"], 1))
                        near = nearest_position(text_ru, hint, expected)
                        if near is not None:
                            found = (near, near + len(hint), "nearest", 1.0, "response")
                        else:
                            far = fuzzy_ratio_window(text_ru, hint, 0, len(text_ru), 0.78)
                            if far is not None:
                                found = (far[0], far[1], "fuzzy_global", round(far[2], 4), "response")
            entry = {"label_type": label_type, "meta": label.get("meta") or "",
                     "implicit_true": bool(label.get("implicit_true")),
                     "due_to_null": bool(label.get("due_to_null")),
                     "start_en": start_en, "end_en_exclusive": int(label.get("end", 0)),
                     "text_en": label.get("text") or "", "text_hint_ru": hint}
            if found is not None:
                start, end, method, score, where = found
                entry.update({"start": start, "end": end - 1, "text": text_ru[start:end],
                              "verified": True, "method": method, "where": where, "score": score,
                              "relaxed": bool(method.startswith("fuzzy") and score < 0.75)})
                stats["spans_verified"] += 1
                if entry["relaxed"]:
                    stats["spans_relaxed"] = stats.get("spans_relaxed", 0) + 1
                stats["method"][method] = stats["method"].get(method, 0) + 1
                if method == "fuzzy":
                    stats["score_fuzzy"].append(score)
            else:
                entry.update({"start": None, "end": None, "text": None, "verified": False,
                              "method": "unverified", "where": None, "score": 0.0, "relaxed": False})
                stats["spans_unverified"] += 1
                stats["unverified_by_label_type"][label_type] = \
                    stats["unverified_by_label_type"].get(label_type, 0) + 1
            stats["by_label_type"][label_type] = stats["by_label_type"].get(label_type, 0) + 1
            spans_out.append(entry)
        share = cyrillic_share(text_ru)
        if share < 0.6:
            stats["cyrillic"]["lt_0.6"] += 1
            if len(stats["cyrillic"]["samples"]) < 10:
                stats["cyrillic"]["samples"].append({"id": row["id"], "share": share,
                                                     "head": text_ru[:200]})
        elif share < 0.85:
            stats["cyrillic"]["lt_0.85"] += 1
        if document_en:
            stats["length_ratio"].append(round(len(document_ru) / max(len(document_en), 1), 3))
            stats["response_ratio"].append(round(len(text_ru) / max(len(row.get("response") or ""), 1), 3))
        rows.append({
            "pair_id": f"rtmt-{row['id']}", "source_id": str(row["source_id"]),
            "model": row.get("model"), "split": row.get("split"), "quality": row.get("quality"),
            "task_type": (sources.get(row["source_id"]) or {}).get("task_type"),
            "source": (sources.get(row["source_id"]) or {}).get("source"),
            "document_text": document_ru, "model_output": text_ru,
            "spans": [{key: span[key] for key in ("start", "end", "text", "label_type", "meta",
                                                  "verified", "method", "where", "score", "relaxed",
                                                  "text_hint_ru", "text_en")}
                      for span in spans_out],
            "n_spans": len(spans_out),
            "n_verified": sum(1 for span in spans_out if span["verified"]),
        })
        stats["pairs_written"] += 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "data_ru.jsonl", "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    by_pair = {f"rtmt-{item['id']}": item for item in chosen}
    with open(OUT_DIR / "original_en.jsonl", "w", encoding="utf-8") as handle:
        for row in rows:
            original = by_pair[row["pair_id"]]
            handle.write(json.dumps({
                "pair_id": row["pair_id"], "id": original["id"], "source_id": str(original["source_id"]),
                "model": original.get("model"), "split": original.get("split"),
                "quality": original.get("quality"),
                "document_text": source_text(sources.get(original["source_id"])),
                "model_output": original.get("response") or "",
                "spans": [{"start": int(label.get("start", 0)),
                           "end_exclusive": int(label.get("end", 0)),
                           "text": label.get("text") or "",
                           "label_type": label.get("label_type") or "",
                           "meta": label.get("meta") or ""}
                          for label in (original.get("labels") or [])],
                "sha256_response": sha256_text(original.get("response") or ""),
            }, ensure_ascii=False) + "\n")

    stats["span_match_rate"] = round(stats["spans_verified"] / stats["spans_total"], 4) \
        if stats["spans_total"] else 0.0
    stats["pairs_written"] = len(rows)
    for key in ("length_ratio", "response_ratio"):
        ratios = sorted(stats[key])
        stats[key] = {"median": ratios[len(ratios) // 2] if ratios else None,
                      "min": ratios[0] if ratios else None,
                      "max": ratios[-1] if ratios else None,
                      "samples": len(ratios)}
    fuzzy = sorted(stats["score_fuzzy"])
    stats["score_fuzzy"] = {"median": fuzzy[len(fuzzy) // 2] if fuzzy else None,
                            "min": fuzzy[0] if fuzzy else None, "samples": len(fuzzy)}
    stats["progress_count"] = payload["count"]
    stats["engines"] = [{key: meta.get(key) for key in ("shard", "engine", "chars", "items", "seconds",
                                                        "chars_per_second", "engine_attempts")}
                        for meta in metas]
    stats["sha256"] = {
        "response_en": sha256_file(RESP_PATH), "source_info_en": sha256_file(SRC_PATH),
        "data_ru": sha256_file(OUT_DIR / "data_ru.jsonl"),
        "original_en": sha256_file(OUT_DIR / "original_en.jsonl"),
    }
    stats["generated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUT_DIR / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    write_report(stats, rows)
    print("спанов:", stats["spans_total"], "совпало:", stats["spans_verified"],
          f"({stats['span_match_rate'] * 100:.1f}%)", "unverified:", stats["spans_unverified"],
          "методы:", stats["method"], flush=True)
    return stats


def write_report(stats, rows, samples=60):
    """Человекочитаемый отчёт: числа, методы выравнивания, примеры для ручной проверки."""
    import random

    verified = [span for row in rows for span in (row.get("spans") or []) if span["verified"]]
    unverified = [span for row in rows for span in (row.get("spans") or []) if not span["verified"]]
    rng = random.Random(0)
    picked = rng.sample(verified, min(samples, len(verified)))
    lines = ["# RAGTruth_en → ru: проверка перевода и переноса разметки", ""]
    lines.append(f"Сгенерировано: {stats['generated']}")
    lines.append("")
    lines.append("## Числа")
    lines.append("")
    lines.append("| показатель | значение |")
    lines.append("|---|---|")
    lines.append(f"| пар в области перевода | {stats['pairs_total']} |")
    lines.append(f"| переведено и записано пар | {stats['pairs_written']} |")
    lines.append(f"| отброшено пар | {sum(stats['pairs_dropped'].values())} |")
    lines.append(f"| спанов всего | {stats['spans_total']} |")
    lines.append(f"| спанов перенесено (verified) | {stats['spans_verified']} |")
    lines.append(f"| спанов unverified | {stats['spans_unverified']} |")
    lines.append(f"| из перенесённых — низкая уверенность (fuzzy < 0.75) | {stats.get('spans_relaxed', 0)} |")
    lines.append(f"| доля перенесённых | {stats['span_match_rate'] * 100:.2f}% |")
    lines.append(f"| методы сопоставления | {json.dumps(stats['method'], ensure_ascii=False)} |")
    lines.append(f"| нечёткие совпадения, медиана score | {stats['score_fuzzy']['median']} |")
    lines.append(f"| отношение длин документ ru/en, медиана | {stats['length_ratio']['median']} |")
    lines.append(f"| отношение длин ответ ru/en, медиана | {stats['response_ratio']['median']} |")
    lines.append(f"| ответов с долей кириллицы < 0.6 | {stats['cyrillic']['lt_0.6']} |")
    lines.append(f"| ответов с долей кириллицы < 0.85 | {stats['cyrillic']['lt_0.85']} |")
    lines.append(f"| движки | {json.dumps(stats['engines'], ensure_ascii=False)} |")
    lines.append("")
    lines.append("## Почему пары отброшены")
    lines.append("")
    for reason, count in sorted(stats["pairs_dropped"].items(), key=lambda item: -item[1]):
        lines.append(f"- {reason}: {count}")
    if not stats["pairs_dropped"]:
        lines.append("- отброшенных пар нет")
    lines.append("")
    lines.append("## Пересечение документов с нашими корпусами")
    lines.append("")
    if stats["overlap_discarded"]:
        for item in stats["overlap_discarded"][:20]:
            lines.append(f"- id {item['id']} (source_id {item['source_id']}): совпал с {item['match']}")
    else:
        lines.append("- совпадений нет: документы RAGTruth (CNN/DM, QA, Data2txt) не пересекаются "
                     "с RusHallu-RAG, mFAVA и синтетикой v19/v26")
    lines.append("")
    lines.append("## Unverified по типам разметки")
    lines.append("")
    for label_type, count in sorted(stats["unverified_by_label_type"].items(), key=lambda item: -item[1]):
        lines.append(f"- {label_type}: {count}")
    if not stats["unverified_by_label_type"]:
        lines.append("- unverified спанов нет")
    lines.append("")
    lines.append(f"## Примеры для ручной проверки ({len(picked)} из {len(verified)})")
    lines.append("")
    lines.append("| # | тип | метод | score | английский спан | русский спан |")
    lines.append("|---|---|---|---|---|---|")
    for index, span in enumerate(picked, 1):
        en = (span["text_en"] or "").replace("|", "/")[:160]
        ru = (span["text"] or "").replace("|", "/")[:160]
        lines.append(f"| {index} | {span['label_type']} | {span['method']} | {span['score']} | {en} | {ru} |")
    lines.append("")
    if unverified:
        lines.append(f"## Примеры unverified ({min(30, len(unverified))})")
        lines.append("")
        lines.append("| тип | английский спан | подсказка перевода |")
        lines.append("|---|---|---|")
        for span in unverified[:30]:
            en = (span["text_en"] or "").replace("|", "/")[:140]
            hint = (span.get("text_hint_ru") or "").replace("|", "/")[:140]
            lines.append(f"| {span['label_type']} | {en} | {hint} |")
        lines.append("")
    (OUT_DIR / "check_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ verify
def verify(args):
    path = OUT_DIR / "data_ru.jsonl"
    rows = read_jsonl(path)
    problems = {"span_bounds": 0, "span_text_mismatch": 0, "unknown_label": 0, "dup_pair_id": 0,
                "empty_response": 0, "no_cyrillic": 0, "document_missing": 0}
    spans = verified = 0
    seen = set()
    for row in rows:
        if row["pair_id"] in seen:
            problems["dup_pair_id"] += 1
        seen.add(row["pair_id"])
        if not row.get("model_output"):
            problems["empty_response"] += 1
            continue
        if cyrillic_share(row["model_output"]) < 0.3:
            problems["no_cyrillic"] += 1
        if not row.get("document_text"):
            problems["document_missing"] += 1
        for span in row.get("spans") or []:
            spans += 1
            if span.get("label_type") not in LABEL_TYPES:
                problems["unknown_label"] += 1
            if not span.get("verified"):
                continue
            verified += 1
            start, end = span.get("start"), span.get("end")
            if start is None or end is None or not (0 <= start <= end < len(row["model_output"])):
                problems["span_bounds"] += 1
                continue
            if row["model_output"][start:end + 1] != span.get("text"):
                problems["span_text_mismatch"] += 1
    report = {"pairs": len(rows), "spans": spans, "verified": verified,
              "span_match_rate": round(verified / spans, 4) if spans else 0.0,
              "problems": problems, "ok": all(value == 0 for key, value in problems.items()
                                              if key not in ("no_cyrillic",))}
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    (OUT_DIR / "verify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
    return report


# ------------------------------------------------------------------ mock (локальный тест)
def mock(args):
    """Пишет шарды с ru = en: проверка, что выравнивание даёт 100 % exact."""
    sources = load_sources()
    responses = load_responses()
    chosen, items, _load = build_plan(responses, sources, args.scope, args.shards, args.limit)
    by_response = {str(row["id"]): row for row in chosen}
    SHARD_DIR.mkdir(parents=True, exist_ok=True)
    handles = {}
    for item in items:
        text = text_of(item, sources, by_response) if item["kind"] != "span" else None
        if item["kind"] == "span":
            response_id, index = item["key"].split(":")
            text = (by_response[response_id].get("labels") or [])[int(index)].get("text") or ""
        chunks = [(0, len(text))] if item["kind"] in ("span", "doc") else split_chunks(text)
        chunks_out = [{"start": left, "end": right, "ru": text[left:right]} for left, right in chunks]
        if item["shard"] not in handles:
            handles[item["shard"]] = open(SHARD_DIR / f"shard_{item['shard']:03d}.jsonl", "w",
                                          encoding="utf-8")
        handle = handles[item["shard"]]
        handle.write(json.dumps({"kind": item["kind"], "key": item["key"], "en_chars": item["chars"],
                                 "chunks": chunks_out, "ru": "".join(c["ru"] for c in chunks_out),
                                 "engine": "mock-identity"}, ensure_ascii=False) + "\n")
    for shard, handle in handles.items():
        handle.close()
        (SHARD_DIR / f"shard_{shard:03d}.meta.json").write_text(json.dumps(
            {"shard": shard, "engine": "mock-identity", "chars": 0, "items": 0, "seconds": 0},
            ensure_ascii=False), encoding="utf-8")
    print(f"mock: шардов {len(handles)}", flush=True)


def plan(args):
    sources = load_sources()
    responses = load_responses()
    chosen, items, load = build_plan(responses, sources, args.scope, args.shards, args.limit)
    kinds = {}
    for item in items:
        entry = kinds.setdefault(item["kind"], {"items": 0, "chars": 0})
        entry["items"] += 1
        entry["chars"] += item["chars"]
    report = {"scope": args.scope, "shards": args.shards, "responses_in_scope": len(chosen),
              "responses_with_spans": sum(1 for row in chosen if row.get("labels")),
              "spans": sum(len(row.get("labels") or []) for row in chosen),
              "kinds": kinds, "shard_chars": load,
              "shard_chars_max": max(load) if load else 0,
              "total_chars": sum(load),
              "documents": len({item["key"] for item in items if item["kind"] == "doc"})}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "plan.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("bundle").set_defaults(
        func=lambda args: print(json.dumps(bundle_shards(), ensure_ascii=False)))
    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--scope", default="spans", choices=("spans", "all"))
    p_plan.add_argument("--shards", type=int, default=16)
    p_plan.add_argument("--limit", type=int, default=0)
    p_plan.set_defaults(func=plan)

    p_tr = sub.add_parser("translate")
    p_tr.add_argument("--shard", type=int, default=0)
    p_tr.add_argument("--shards", type=int, default=16)
    p_tr.add_argument("--scope", default="spans", choices=("spans", "all"))
    p_tr.add_argument("--kind", default="all", choices=("all", "doc", "response"))
    p_tr.add_argument("--limit", type=int, default=0)
    p_tr.add_argument("--max-chars", type=int, default=0, dest="max_chars")
    p_tr.add_argument("--max-minutes", type=float, default=0.0, dest="max_minutes")
    p_tr.add_argument("--engine", default="auto",
                      choices=("auto", "nllb", "opus", "ct2-nllb", "hf-nllb", "ct2-opus", "hf-opus"))
    p_tr.add_argument("--threads", type=int, default=4)
    p_tr.add_argument("--workdir", default=None)
    p_tr.add_argument("--fresh", action="store_true")
    p_tr.add_argument("--ignore-progress", action="store_true", dest="ignore_progress")
    p_tr.set_defaults(func=translate_shard)

    p_al = sub.add_parser("align")
    p_al.add_argument("--scope", default="spans", choices=("spans", "all"))
    p_al.add_argument("--limit", type=int, default=0)
    p_al.set_defaults(func=align)

    p_ve = sub.add_parser("verify")
    p_ve.set_defaults(func=verify)

    p_mo = sub.add_parser("mock")
    p_mo.add_argument("--scope", default="spans", choices=("spans", "all"))
    p_mo.add_argument("--shards", type=int, default=4)
    p_mo.add_argument("--limit", type=int, default=200)
    p_mo.set_defaults(func=mock)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    main()
