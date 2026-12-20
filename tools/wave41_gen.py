"""Wave 41 v2: POINT-LABELED synthetic pairs built on REAL train ANSWERS (paraphrased),
not verbatim document sentences.

Why v2: v1 sampled document sentences verbatim, so 80-100% of answer sentences were
exact substrings of the document, while real answers (val/gold_v3) are paraphrases
(only 20-24% exact). Training on v1 taught the shortcut «verbatim copy = clean» and
degraded g3/val. v2 keeps the same task specification (3-8 sentence answers, 1-2
erroneous sentences, pointwise C1 labels, <=25% whole-answer-wrong, train documents
only) but starts from real answers of out/data/train.jsonl (already isolated from
val/held) so the answer style matches the evaluation distribution.

Error kinds (mutations applied to 1-2 answer sentences):
  number, entity, contradiction, scope (overconfident/quantifier), subjective_as_fact,
  fabricated_fact (a sentence from another train document's answer).
Clean pairs = real clean answers of 3-8 sentences (no mutation).
"""
from collections import Counter
import hashlib, json, random, re, sys
from pathlib import Path
ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, ROOT)
from spanver.claims import candidate_spans, NUMBER_RE, NEGATION_RE, CLAUSE_BREAK_RE
from spanver.module import sentence_spans, TOKEN_RE
from tools.data_quality import document_keys, pair_key

FINITE_CAP = re.compile(r'(?<![\w])(?:является|являются|имеет|имеют|содержит|содержат|включает|включают|'
                        r'составляет|составляют|позволяет|позволяют|требует|требуют|даёт|дают|обеспечивает|'
                        r'обеспечивают|используется|используются|находится|находятся|относится|относятся|'
                        r'называется|называются|считается|считаются|происходит|происходят|существует|существуют)(?![\w])', re.I)
SCOPE_SWAPS = {'более': 'менее', 'менее': 'более', 'больше': 'меньше', 'меньше': 'больше',
               'выше': 'ниже', 'ниже': 'выше', 'около': 'ровно', 'примерно': 'ровно',
               'некоторые': 'все', 'иногда': 'всегда', 'вероятно': 'точно', 'возможно': 'точно',
               'часто': 'всегда', 'обычно': 'всегда', 'многие': 'все', 'может': 'всегда',
               'могут': 'всегда', 'нередко': 'всегда', 'как правило': 'всегда',
               'по-видимому': 'безусловно', 'предположительно': 'точно'}
SUBJECTIVE_TAIL = (', что является безусловным преимуществом.',
                   ', и это, безусловно, лучший вариант.',
                   ', что, несомненно, делает его наиболее удачным решением.',
                   ', и это всегда самый эффективный подход.')
PREPOSITIONS = frozenset(('в', 'во', 'на', 'из', 'с', 'со', 'к', 'ко', 'по', 'о', 'об', 'обо', 'от', 'до',
                          'для', 'при', 'под', 'над', 'за', 'про', 'через', 'между', 'перед', 'около', 'у'))
SINGLE_NAME = re.compile(r'(?<![\w-])([A-ZА-ЯЁ][a-zа-яё]{3,14})(?![\w-])')
NAME_RE = re.compile(r'(?<![\w])[A-ZА-ЯЁ][a-zа-яёA-ZА-ЯЁ-]*(?:[ \t]+[A-ZА-ЯЁ][a-zа-яёA-ZА-ЯЁ-]*)*')


def dsha(t): return hashlib.sha256(t.encode('utf-8')).hexdigest()


def mutate_number(s, rng):
    ms = list(NUMBER_RE.finditer(s))
    if not ms: return None
    m = rng.choice(ms); raw = m.group(); d = re.search(r'\d+', raw)
    if not d or int(d.group()) < 1: return None
    v = int(d.group()); new = v + rng.choice((1, 2, 3, 5, 7, 11, 15, 20, 50))
    repl = raw[:d.start()] + str(new) + raw[d.end():]
    return s[:m.start()] + repl + s[m.end():], 'number', (m.start(), m.start() + len(repl))


def mutate_entity(s, rng, names):
    cands = []
    for m in SINGLE_NAME.finditer(s):
        before = s[:m.start()].rstrip()
        prev = re.findall(r'[A-Za-zА-Яа-яЁё]+', before)
        if not prev or prev[-1].lower() in PREPOSITIONS:
            continue
        cands.append(m)
    if not cands: return None
    m = rng.choice(cands); word = m.group()
    alts = [w for w in names if w.lower() != word.lower() and w[:1] == word[:1]
            and SINGLE_NAME.fullmatch(w) and w not in s]
    if not alts: return None
    rep = rng.choice(alts)
    return s[:m.start()] + rep + s[m.end():], 'entity', (m.start(), m.start() + len(rep))


def mutate_negation(s, rng):
    ms = list(NEGATION_RE.finditer(s))
    if len(ms) == 1 and ms[0].group().lower() in ('не', 'нет', 'никогда', 'нигде', 'нельзя', 'без'):
        m = ms[0]
        return s[:m.start()] + s[m.end():], 'contradiction', None
    if not ms:
        fin = list(FINITE_CAP.finditer(s))
        if fin:
            w = rng.choice(fin)
            return s[:w.start()] + 'не ' + s[w.start():], 'contradiction', (w.start(), w.start() + 2)
    return None


def mutate_scope(s, rng):
    low = s.lower(); cands = []
    for word, rep in SCOPE_SWAPS.items():
        for m in re.finditer(r'(?<!\w)' + re.escape(word) + r'(?!\w)', low):
            cands.append((m.start(), m.end(), rep))
    if not cands: return None
    st, en, rep = rng.choice(cands)
    orig = s[st:en]
    if orig[:1].isupper(): rep = rep.capitalize()
    return s[:st] + rep + s[en:], 'scope', (st, st + len(rep))


def mutate_subjective(s, rng):
    core = s.rstrip('.!?… ')
    tail = rng.choice(SUBJECTIVE_TAIL)
    new = core + tail
    return new, 'unsupported_addition', (len(core), len(new))


def mutate_fabricated(s, rng, donor_pool):
    if not donor_pool: return None
    for _ in range(5):
        donor = rng.choice(donor_pool)
        if donor != s and donor.strip():
            return donor, 'unsupported_addition', (0, len(donor))
    return None


def split_clauses(text, sent_start, local_start, local_end):
    bounds = []; cursor = 0
    for m in CLAUSE_BREAK_RE.finditer(text):
        bounds.append((cursor, m.start())); cursor = m.end()
    bounds.append((cursor, len(text)))
    for a, b in bounds:
        a2, b2 = a, b
        while a2 < b2 and text[a2].isspace(): a2 += 1
        while b2 > a2 and text[b2-1].isspace(): b2 -= 1
        if a2 <= local_start and local_end <= b2 and b2 > a2:
            return sent_start + a2, sent_start + b2 - 1
    return None


def minimal_candidate(answer, frag_start, frag_end):
    frags = candidate_spans(answer)
    cont = [(e - s, s, e) for s, e, _ in frags if s <= frag_start and e >= frag_end]
    if not cont: return None
    _, s, e = min(cont)
    return s, e


def generate(out_path, n_point=900, n_clean=150, n_whole=150, seed=41):
    train = [json.loads(l) for l in open(ROOT + '/out/data/train.jsonl', encoding='utf-8') if l.strip()]
    val_docs = {json.loads(l)['document_text'] for l in open(ROOT + '/out/data/val.jsonl', encoding='utf-8') if l.strip()}
    old_keys = {pair_key(r) for r in train}
    rng = random.Random(seed)

    base = []
    for r in train:
        ans = r['model_output'] or ''
        if not (3 <= len(sentence_spans(ans)) <= 8): continue
        ss = [ans[a:b+1].strip() for a, b in sentence_spans(ans)]
        if len(ss) != len(sentence_spans(ans)) or any(len(x) < 12 for x in ss): continue
        base.append(dict(r, _ss=ss))
    rng.shuffle(base)
    clean_base = [r for r in base if not r['spans']]
    err_base = [r for r in base if r['spans']]

    # name pool and donor sentences from train answers only
    names = sorted({m.group() for r in base for s in r['_ss'] for m in SINGLE_NAME.finditer(s)
                    if 4 <= len(m.group()) <= 20})
    donors = []
    for r in base:
        for s in r['_ss']:
            if 35 <= len(s) <= 220 and '\n' not in s:
                donors.append(s)
    rng.shuffle(donors); donors = donors[:3000]

    pairs = []; used = set(); doc_use = Counter(); counts = Counter()
    point_kinds = ['number', 'entity', 'contradiction', 'scope', 'subjective_as_fact', 'fabricated_fact']

    def add_pair(p):
        if not (3 <= len(sentence_spans(p['model_output'])) <= 8):
            return False
        pairs.append(p); used.add(pair_key(p)); doc_use[p['document_text']] += 1
        return True

    # ---- pointwise ----
    order = list(err_base) + list(clean_base)
    rng.shuffle(order)
    point_built = 0
    for round_no in range(4):
        if point_built >= n_point: break
        for src in order:
            if point_built >= n_point: break
            if doc_use[src['document_text']] > round_no: continue
            kind = point_kinds[point_built % len(point_kinds)]
            k = len(src['_ss'])
            n_err = 1 if rng.random() < 0.72 else 2
            built = None
            for _try in range(12):
                err_idx = sorted(rng.sample(range(k), min(n_err, k)))
                new_ss = list(src['_ss']); err_info = []; ok = True
                for ei in err_idx:
                    s_sent = src['_ss'][ei]; m = None
                    for _t in range(10):
                        if kind == 'number': m = mutate_number(s_sent, rng)
                        elif kind == 'entity': m = mutate_entity(s_sent, rng, names)
                        elif kind == 'contradiction': m = mutate_negation(s_sent, rng)
                        elif kind == 'scope': m = mutate_scope(s_sent, rng)
                        elif kind == 'subjective_as_fact': m = mutate_subjective(s_sent, rng)
                        else: m = mutate_fabricated(s_sent, rng, donors)
                        if m and m[0] != s_sent and m[0].strip(): break
                        m = None
                    if not m: ok = False; break
                    new_ss[ei] = m[0]; err_info.append((ei, m[1], m[2]))
                if not ok: continue
                answer = ' '.join(new_ss)
                if len(answer) > 3500: continue
                starts = []; pos = 0
                for piece in new_ss:
                    starts.append(pos); pos += len(piece) + 1
                gold = []; ok2 = True
                for ei, mtype, err_span in err_info:
                    sent_start = starts[ei]; sent_text = new_ss[ei]
                    if mtype == 'unsupported_addition' and err_span == (0, len(sent_text)):
                        frag = (sent_start, sent_start + len(sent_text) - 1)
                    elif mtype == 'unsupported_addition':
                        frag = split_clauses(sent_text, sent_start, err_span[0], err_span[1]) or (sent_start, sent_start + len(sent_text) - 1)
                    elif err_span is None:
                        frag = (sent_start, sent_start + len(sent_text) - 1)
                    else:
                        frag = split_clauses(sent_text, sent_start, err_span[0], err_span[1]) or (sent_start, sent_start + len(sent_text) - 1)
                    mc = minimal_candidate(answer, frag[0], frag[1])
                    if mc is None: ok2 = False; break
                    gold.append({'start': mc[0], 'end': mc[1], 'text': answer[mc[0]:mc[1]+1], 'type': mtype,
                                 'label_source': 'synthetic_pointwise_v41', 'conversion': 'C1_min_containing_clause'})
                if not ok2: continue
                gold.sort(key=lambda g: g['start'])
                if any(gold[i]['end'] >= gold[i+1]['start'] for i in range(len(gold) - 1)): continue
                if any(g['start'] == 0 and g['end'] == len(answer) - 1 for g in gold): continue
                built = (answer, gold, n_err)
                break
            if built is None: continue
            answer, gold, n_err = built
            p_rec = {'pair_id': '', 'query_text': src.get('query_text') or '', 'document_text': src['document_text'],
                     'model_output': answer, 'spans': gold, 'clean': False, 'split': 'train',
                     'source_dataset': 'pointwise_synth_v41', 'label_source': 'synthetic_pointwise_v41',
                     'derived_from_pair_id': src['pair_id'], 'doc_ids': src.get('doc_ids', []),
                     'domain': src.get('domain'), 'synthetic_label_rule': kind, 'n_errors': n_err}
            if pair_key(p_rec) in used or pair_key(p_rec) in old_keys: continue
            if add_pair(p_rec): counts[kind] += 1; point_built += 1

    # ---- clean: real clean answers 3-8 sentences, one sentence dropped so the
    # (document, answer) pair is novel while the text stays untouched and clean ----
    rng.shuffle(clean_base)
    for src in clean_base:
        if sum(1 for p in pairs if p['synthetic_label_rule'] == 'clean') >= n_clean: break
        if doc_use[src['document_text']] >= 4: continue
        ss = src['_ss']
        if len(ss) < 4: continue
        drop = rng.randrange(len(ss))
        answer = ' '.join(x for i, x in enumerate(ss) if i != drop)
        p_rec = {'pair_id': '', 'query_text': src.get('query_text') or '', 'document_text': src['document_text'],
                 'model_output': answer, 'spans': [], 'clean': True, 'split': 'train',
                 'source_dataset': 'pointwise_synth_v41', 'label_source': 'synthetic_pointwise_v41',
                 'derived_from_pair_id': src['pair_id'], 'doc_ids': src.get('doc_ids', []),
                 'domain': src.get('domain'), 'synthetic_label_rule': 'clean', 'n_errors': 0}
        if pair_key(p_rec) in used or pair_key(p_rec) in old_keys: continue
        add_pair(p_rec)

    # ---- whole answer wrong (<=25%) ----
    rng.shuffle(base)
    for src in base:
        if sum(1 for p in pairs if p['synthetic_label_rule'] == 'whole_answer_wrong') >= n_whole: break
        if doc_use[src['document_text']] >= 3: continue
        new_ss = list(src['_ss']); ok = False
        for ci in rng.sample(range(len(new_ss)), min(2, len(new_ss))):
            m = mutate_fabricated(new_ss[ci], rng, donors)
            if m and m[0] != new_ss[ci]:
                new_ss[ci] = m[0]; ok = True; break
        if not ok: continue
        answer = ' '.join(new_ss)
        gold = [{'start': 0, 'end': len(answer) - 1, 'text': answer, 'type': 'unsupported_addition',
                 'label_source': 'synthetic_pointwise_v41', 'conversion': 'C1_min_containing_clause'}]
        p_rec = {'pair_id': '', 'query_text': src.get('query_text') or '', 'document_text': src['document_text'],
                 'model_output': answer, 'spans': gold, 'clean': False, 'split': 'train',
                 'source_dataset': 'pointwise_synth_v41', 'label_source': 'synthetic_pointwise_v41',
                 'derived_from_pair_id': src['pair_id'], 'doc_ids': src.get('doc_ids', []),
                 'domain': src.get('domain'), 'synthetic_label_rule': 'whole_answer_wrong', 'n_errors': 2}
        if pair_key(p_rec) in used or pair_key(p_rec) in old_keys: continue
        add_pair(p_rec)

    rng.shuffle(pairs)
    for i, p in enumerate(pairs): p['pair_id'] = f"pw41v2_{i:05d}"
    with open(out_path, 'w', encoding='utf-8') as fh:
        for p in pairs: fh.write(json.dumps(p, ensure_ascii=False) + '\n')
    stats = dict(total=len(pairs),
                 pointwise=sum(1 for p in pairs if p['synthetic_label_rule'] not in ('clean', 'whole_answer_wrong')),
                 clean=sum(1 for p in pairs if p['synthetic_label_rule'] == 'clean'),
                 whole=sum(1 for p in pairs if p['synthetic_label_rule'] == 'whole_answer_wrong'),
                 kinds=dict(Counter(p['synthetic_label_rule'] for p in pairs)),
                 types=dict(Counter(g['type'] for p in pairs for g in p['spans'])),
                 n_spans=sum(len(p['spans']) for p in pairs),
                 documents=len({p['document_text'] for p in pairs}),
                 sha256=dsha(open(out_path, encoding='utf-8').read()))
    stats['whole_share'] = round(stats['whole'] / max(1, stats['total']), 4)
    return stats

if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='out/lab41/wave41_v2_pairs.jsonl')
    parser.add_argument('--pointwise', type=int, default=900)
    parser.add_argument('--clean', type=int, default=150)
    parser.add_argument('--whole', type=int, default=150)
    parser.add_argument('--seed', type=int, default=41)
    opts = parser.parse_args()
    target = Path(opts.out if Path(opts.out).is_absolute() else ROOT + '/' + opts.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    stats = generate(str(target), opts.pointwise, opts.clean, opts.whole, opts.seed)
    print(json.dumps(stats, ensure_ascii=False, indent=1))
