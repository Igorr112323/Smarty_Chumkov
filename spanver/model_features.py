import hashlib
import json
import math
import pickle
from pathlib import Path

from . import local_model
from .claims import candidate_spans

from .module import (
    LONG_ANSWER,
    SENTENCE_RE,
    document_context,
    feature_vector,
    score,
    stem,
    tokens,
)

# Bind an encoder to all weights/config/tokenizer bytes, never to a claimed
# pretrained brand or a directory name. Changing feature semantics requires a
# new schema; the existing aggregate features are still NOT M9-accepted.
ENCODER_ID_VERSION = "encoder-bundle-v1"
FEATURE_SCHEMA_VERSION = "token-five-v2"
MAX_MODEL_CANDIDATES = 50
TOP_SEGMENTS = 2
SEGMENT_TOKENS = 256
FRAGMENT_TOKENS = 128
ATTENTION_LAYERS = 4
MODEL_THREADS = 4
MODEL_SEED = 0
DOC_CHUNK_CHARS = 1000
STREAM_CHARS = 5000
CACHE_FILE = "artifacts/model_cache.jsonl"
WEIGHT_SUFFIXES = (".safetensors", ".bin")

ATTENTION_FEATURES = (
    "doc_attention_share",
    "attention_entropy",
    "cos_proximity",
    "doc_overlap",
    "uncertainty",
)
HEAD_FEATURES = (
    "bias",
    "doc_attention_share_mean",
    "doc_attention_share_max",
    "attention_entropy_mean",
    "attention_entropy_max",
    "cos_mean",
    "cos_max",
    "doc_overlap",
    "uncertainty",
    "lexical_risk",
)


class ModelUnavailable(RuntimeError):
    pass


def runtime():
    try:
        import torch
    except ImportError as error:
        raise ModelUnavailable("torch не установлен") from error
    torch.set_num_threads(MODEL_THREADS)
    torch.manual_seed(MODEL_SEED)
    return torch


def weights_files(directory):
    path = Path(directory)
    if not path.is_dir():
        raise ModelUnavailable(f"веса не найдены: {path}")
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
        raise ModelUnavailable("encoder bundle directory/parents must not be symlinks")
    local = path / local_model.LOCAL_FILE
    if local.exists():
        files = [local]  # config/vocabulary are inside this checkpoint
    else:
        weights = [item for item in path.iterdir() if item.suffix in WEIGHT_SUFFIXES]
        config = path / "config.json"
        if not config.is_file() or not weights:
            raise ModelUnavailable(f"веса не найдены: {path}")
        # Include every supported tokenizer input and shard index, not just
        # tensors. A changed vocabulary/config is a different encoder bundle.
        tokenizer_names = ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "added_tokens.json",
                           "vocab.txt", "vocab.json", "merges.txt", "tokenizer.model", "spiece.model", "sentencepiece.bpe.model")
        indexes = ("pytorch_model.bin.index.json", "model.safetensors.index.json")
        files = [config, *weights, *(path / name for name in (*tokenizer_names, *indexes)
                                     if (path / name).exists() or (path / name).is_symlink())]
    if any(item.is_symlink() or not item.is_file() for item in files):
        raise ModelUnavailable("encoder bundle requires regular non-symlink files")
    return sorted(set(files), key=lambda item: item.name)


def weights_sha(directory):
    manifest = {}
    for path in weights_files(directory):
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        manifest[path.name] = digest.hexdigest()
    raw = json.dumps({"schema": ENCODER_ID_VERSION, "files_sha256": manifest}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def load_local(directory):
    try:
        torch, model, tokenizer, config, sha = local_model.load(directory)
    except FileNotFoundError as error:
        raise ModelUnavailable(str(error)) from error
    except (RuntimeError, ValueError, KeyError, TypeError, EOFError, pickle.UnpicklingError) as error:
        raise ModelUnavailable("local encoder checkpoint is invalid or unsafe") from error

    def encode(segment_text, fragment_text, segment_limit, fragment_limit):
        return local_model.encode(tokenizer, segment_text, fragment_text, segment_limit, fragment_limit)

    def forward(ids):
        tensor = torch.tensor([ids], dtype=torch.long)
        with torch.no_grad():
            _, attentions, hidden = model(tensor)
        return attentions, hidden[0]

    return {
        "torch": torch,
        "model": model,
        "tokenizer": tokenizer,
        "config": config,
        "sha": weights_sha(directory),
        "checkpoint_sha256": sha,
        "encoder_id_version": ENCODER_ID_VERSION,
        "name": f"{local_model.MODEL_NAME}:{config['dim']}x{config['layers']}",
        "kind": "local",
        "encode": encode,
        "forward": forward,
        "directory": str(directory),
    }


def load_hf(directory):
    torch = runtime()
    try:
        from transformers import AutoModel, AutoTokenizer
    except ImportError as error:
        raise ModelUnavailable("transformers не установлен") from error
    weights_files(directory)
    try:
        tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True)
        model = AutoModel.from_pretrained(str(directory), local_files_only=True, attn_implementation="eager")
    except (OSError, ValueError, RuntimeError) as error:
        raise ModelUnavailable("HF encoder/tokenizer cannot be loaded from the local bundle") from error
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)

    def encode(segment_text, fragment_text, segment_limit, fragment_limit):
        segment = tokenizer(segment_text, truncation=True, max_length=segment_limit, add_special_tokens=False)["input_ids"]
        fragment = tokenizer(fragment_text, truncation=True, max_length=fragment_limit, add_special_tokens=False)["input_ids"]
        if not segment or not fragment:
            return None
        sequence = [tokenizer.cls_token_id] + segment + [tokenizer.sep_token_id] + fragment + [tokenizer.sep_token_id]
        limit = int(getattr(model.config, "max_position_embeddings", 512))
        sequence = sequence[:limit]
        answer_start = len(segment) + 2
        answer_stop = min(answer_start + len(fragment), len(sequence))
        return {"ids": sequence, "doc": (1, 1 + len(segment)), "ans": (answer_start, answer_stop)}

    def forward(ids):
        input_ids = torch.tensor([ids], dtype=torch.long)
        attention_mask = torch.ones_like(input_ids)
        with torch.no_grad():
            output = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                output_attentions=True,
                output_hidden_states=True,
            )
        return output.attentions, output.last_hidden_state[0]

    return {
        "torch": torch,
        "model": model,
        "tokenizer": tokenizer,
        "sha": weights_sha(directory),
        "encoder_id_version": ENCODER_ID_VERSION,
        "name": f"hf-architecture:{model.config.model_type}",
        "kind": "hf",
        "encode": encode,
        "forward": forward,
        "directory": str(directory),
    }


def load_model(directory):
    path = Path(directory)
    weights_files(directory)
    if (path / local_model.LOCAL_FILE).is_file():
        return load_local(path)
    return load_hf(path)


def chunk_text(text, size=DOC_CHUNK_CHARS):
    pieces = []
    buffer = ""
    for match in SENTENCE_RE.finditer(text or ""):
        piece = match.group(0)
        if buffer and len(buffer) + len(piece) > size:
            pieces.append(buffer)
            buffer = piece
        else:
            buffer += piece
    if buffer.strip():
        pieces.append(buffer)
    return [piece for piece in pieces if piece.strip()]


def index_chunks(document, size=DOC_CHUNK_CHARS):
    pieces = chunk_text(document, size)
    stems = [{stem(token) for token in tokens(piece)} for piece in pieces]
    return pieces, stems


def retrieve(fragment, pieces, stems, top=TOP_SEGMENTS):
    wanted = {stem(token) for token in tokens(fragment)}
    ranked = []
    for index, chunk_stems in enumerate(stems):
        if not chunk_stems or not wanted:
            continue
        overlap = len(wanted & chunk_stems)
        if overlap == 0:
            continue
        ranked.append((-overlap / len(chunk_stems), index))
    ranked.sort()
    chosen = sorted(index for _, index in ranked[:top])
    if chosen:
        return chosen
    return [0] if pieces else []


def select_candidates(answer, document, limit=MAX_MODEL_CANDIDATES):
    text = answer or ""
    doc = document or ""
    document_tokens, document_stems, document_ngrams = document_context(doc)
    scored = []
    windows = []
    if len(text) <= LONG_ANSWER:
        windows.append((0, len(text)))
    else:
        start = 0
        while start < len(text):
            end = min(len(text), start + STREAM_CHARS)
            while end < len(text) and text[end] not in ".!?\n":
                end += 1
            if end <= start:
                end = min(len(text), start + STREAM_CHARS)
            windows.append((start, end))
            start = end
    seen = set()
    for window_start, window_end in windows:
        window = text[window_start:window_end]
        for start, end, fragment in candidate_spans(window):
            absolute_start = window_start + start
            absolute_end = window_start + end
            key = (absolute_start, absolute_end)
            if key in seen:
                continue
            seen.add(key)
            whole = absolute_start == 0 and absolute_end == len(text) - 1
            values, _ = feature_vector(
                fragment, len(text), document_tokens, whole, document_stems, document_ngrams, absolute_start, len(doc)
            )
            scored.append((score(values), absolute_start, absolute_end, fragment))
    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen = sorted(scored[:limit], key=lambda item: item[1])
    return [(start, end, fragment) for _, start, end, fragment in chosen]


def mean_max(values):
    if not values:
        return 0.0, 0.0
    return sum(values) / len(values), max(values)


def token_attention(bundle, segment_text, fragment_text):
    encoded = bundle["encode"](segment_text, fragment_text, SEGMENT_TOKENS, FRAGMENT_TOKENS)
    if encoded is None:
        return None
    doc_start, doc_stop = encoded["doc"]
    answer_start, answer_stop = encoded["ans"]
    if answer_stop <= answer_start or doc_stop <= doc_start:
        return None
    torch = bundle["torch"]
    attentions, hidden_full = bundle["forward"](encoded["ids"])
    layers = attentions[-ATTENTION_LAYERS:]
    stacked = torch.stack([layer[0].mean(dim=0) for layer in layers])
    doc_matrix = stacked[:, answer_start:answer_stop, doc_start:doc_stop].mean(dim=0)
    share = doc_matrix.sum(dim=1).clamp(0.0, 1.0)
    normalised = doc_matrix / doc_matrix.sum(dim=1, keepdim=True).clamp_min(1e-9)
    doc_tokens = doc_matrix.shape[1]
    if doc_tokens > 1:
        entropy = -(normalised * normalised.clamp_min(1e-9).log()).sum(dim=1) / math.log(doc_tokens)
    else:
        entropy = torch.zeros_like(share)
    entropy = entropy.clamp(0.0, 1.0)
    hidden = hidden_full
    segment_vector = hidden[doc_start:doc_stop].mean(dim=0)
    answer_vectors = hidden[answer_start:answer_stop]
    cosines = torch.nn.functional.cosine_similarity(answer_vectors, segment_vector.unsqueeze(0), dim=1)
    cosines = cosines.clamp(-1.0, 1.0)
    if cosines.numel() == 0 or share.numel() == 0:
        return None
    return {
        "share": [float(value) for value in share],
        "entropy": [float(value) for value in entropy],
        "cos": [float(value) for value in cosines],
    }


def fragment_attention(bundle, fragment, pieces, stems):
    best_key = None
    best_values = None
    for index in retrieve(fragment, pieces, stems):
        values = token_attention(bundle, pieces[index], fragment)
        if values is None:
            continue
        key = sum(values["cos"]) / len(values["cos"])
        if best_key is None or key > best_key:
            best_key = key
            best_values = values
    return best_values


def head_vector(values, doc_overlap, uncertainty, lexical_risk):
    if values is None:
        share_mean = share_max = entropy_mean = entropy_max = cos_mean = cos_max = 0.0
    else:
        share_mean, share_max = mean_max(values["share"])
        entropy_mean, entropy_max = mean_max(values["entropy"])
        cos_mean, cos_max = mean_max(values["cos"])
    return [
        1.0,
        share_mean,
        share_max,
        entropy_mean,
        entropy_max,
        cos_mean,
        cos_max,
        doc_overlap,
        uncertainty,
        lexical_risk,
    ]


def pair_features(bundle, answer, document, limit=MAX_MODEL_CANDIDATES):
    text = answer or ""
    doc = document or ""
    pieces, stems = index_chunks(doc)
    document_tokens, document_stems, document_ngrams = document_context(doc)
    token_rows = answer_token_features(bundle, text, doc)
    rows = []
    for start, end, fragment in select_candidates(text, doc, limit):
        values, support = feature_vector(
            fragment, len(text), document_tokens, False, document_stems, document_ngrams, start, len(doc)
        )
        selected = [row for row in token_rows if row['start'] <= end and row['end'] >= start]
        attention = {'share': [row['values'][0] for row in selected],
                     'entropy': [row['values'][1] for row in selected],
                     'cos': [row['values'][2] for row in selected]} if selected else None
        overlap = sum(row['values'][3] for row in selected) / max(1, len(selected))
        uncertainty = sum(row['values'][4] for row in selected) / max(1, len(selected))
        rows.append(
            {
                "start": start,
                "end": end,
                "support": round(support, 6),
                "values": [round(value, 6) for value in head_vector(attention, overlap, uncertainty, score(values))],
            }
        )
    return rows


def cache_key(pair_id, sha):
    return f"{pair_id}|{FEATURE_SCHEMA_VERSION}|{sha}"


def read_cache(path=CACHE_FILE):
    target = Path(path)
    rows = {}
    if not target.exists():
        return rows
    with open(target, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            rows[row["key"]] = row
    return rows


def write_cache(rows, path=CACHE_FILE):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        for key in sorted(rows):
            handle.write(json.dumps(rows[key], ensure_ascii=False) + "\n")
    return target


# Offsets below refer to original answer characters, end inclusive. These are
# encoder subword tokens, not the frozen evaluator's whitespace tokens. Three
# channels are transformer-derived; overlap and epistemic cues are explicitly
# lexical. They are not probabilities of hallucination or AI authorship.
def lexical_token_channels(answer, document, offsets):
    from .module import TOKEN_RE, UNCERTAINTY_WORDS, normalize
    import re
    document_words = set(tokens(document))
    words = [(m.start(), m.end(), float(normalize(m.group()) in document_words))
             for m in TOKEN_RE.finditer(answer)]
    expression = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(cue) for cue in UNCERTAINTY_WORDS) + r')(?!\w)', re.I)
    cues = [(m.start(), m.end()) for m in expression.finditer(answer)]
    # Whole-word support, not subword/vocabulary coincidences and not the
    # number_missing or stem_support aggregate vector indices.
    result = []
    for start, stop in offsets:
        overlap = max((value for left, right, value in words if left < stop and start < right), default=0.0)
        uncertain = float(any(left < stop and start < right for left, right in cues))
        result.append((overlap, uncertain))
    return result


def answer_token_features(bundle, answer, document):
    """Exactly five channels for EVERY answer encoder-token; no answer truncation.

    Fixed non-overlapping answer windows; retrieve up to two document segments
    for each window and choose max mean cosine. Document chunks and their
    truncation, and answer windows, are part of the versioned feature schema.
    Empty documents produce zero document attention/cosine/overlap, not NaN.
    No global user-text feature cache and no legacy fitted cache is used.
    """
    tokenizer = bundle['tokenizer']
    if bundle['kind'] == 'local':
        encoded_chars = [(tokenizer.index.get(char, tokenizer.unk_id), (i, i+1))
                         for i, original in enumerate(answer) for char in original.lower()]
        ids = [item[0] for item in encoded_chars]
        offsets = [item[1] for item in encoded_chars]
        cls_id, sep_id = tokenizer.cls_id, tokenizer.sep_id
    else:
        encoded = tokenizer(answer, add_special_tokens=False, return_offsets_mapping=True, truncation=False)
        ids, offsets = encoded['input_ids'], encoded['offset_mapping']
        cls_id, sep_id = tokenizer.cls_token_id, tokenizer.sep_token_id
    if not ids:
        return []
    pieces, stems = index_chunks(document)
    lexical = lexical_token_channels(answer, document, offsets)
    torch = bundle['torch']
    rows = []
    for begin in range(0, len(ids), FRAGMENT_TOKENS):
        end = min(len(ids), begin + FRAGMENT_TOKENS)
        fragment = answer[offsets[begin][0]:offsets[end-1][1]]
        best = None
        for index in retrieve(fragment, pieces, stems):
            doc_ids = (tokenizer.ids(pieces[index], SEGMENT_TOKENS) if bundle['kind'] == 'local' else
                       tokenizer(pieces[index], add_special_tokens=False, truncation=True, max_length=SEGMENT_TOKENS)['input_ids'])
            if not doc_ids:
                continue
            sequence = [cls_id] + doc_ids + [sep_id] + ids[begin:end] + [sep_id]
            doc_start, doc_stop = 1, 1 + len(doc_ids)
            answer_start, answer_stop = doc_stop + 1, doc_stop + 1 + end - begin
            attentions, hidden = bundle['forward'](sequence)
            matrix = torch.stack([layer[0].mean(dim=0) for layer in attentions[-ATTENTION_LAYERS:]]).mean(dim=0)
            doc_matrix = matrix[answer_start:answer_stop, doc_start:doc_stop]
            share = doc_matrix.sum(dim=1).clamp(0.0, 1.0)
            distribution = doc_matrix / doc_matrix.sum(dim=1, keepdim=True).clamp_min(1e-12)
            entropy = -(distribution * distribution.clamp_min(1e-12).log()).sum(dim=1)
            entropy = (entropy / math.log(len(doc_ids))).clamp(0.0, 1.0) if len(doc_ids) > 1 else torch.zeros_like(share)
            cosine = torch.nn.functional.cosine_similarity(hidden[answer_start:answer_stop], hidden[doc_start:doc_stop].mean(dim=0).unsqueeze(0), dim=1).clamp(-1.0, 1.0)
            values = list(zip(share.tolist(), entropy.tolist(), cosine.tolist()))
            quality = sum(row[2] for row in values) / len(values)
            if best is None or quality > best[0]:
                best = quality, values
        neural = best[1] if best else [(0.0, 0.0, 0.0)] * (end - begin)
        for index, channels in zip(range(begin, end), neural):
            start, stop = offsets[index]
            if stop <= start:
                raise ModelUnavailable('answer tokenizer returned a zero-width token')
            rows.append({'start': start, 'end': stop-1, 'values': [round(float(v), 6) for v in (*channels, *lexical[index])]})
    if len(rows) != len(ids):
        raise ModelUnavailable('not all answer tokens received five channels')
    return rows
