"""MX65. Mechanical source mixtures only. No file access, corpus loaders or product imports."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import chain
import math
import random
import re
import unicodedata


GRID = tuple(F(k, 4) for k in range(5))
BOUND = F(3, 20)
GROUPS = {'train': 12, 'val': 6}
PROFILES = ('separated', 'normalized', 'quotation', 'reverse')
NAMES = ('validation', 'leave_one_mixture_out', 'leave_one_source_group_out')
SENTENCE = re.compile(r'[^.!?\n]+[.!?]?')
DEFINITION = 'response-source sentence count / total sampled sentence count; not true AI-origin share'


class CheckFailure(Exception):
    """Only static labels, never raw strings or identifiers, in diagnostics."""


def require(ok, label):
    if not ok:
        raise CheckFailure(label)


def units(text):
    return [re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', item).casefold()).strip()
            for item in SENTENCE.findall(text) if item.strip()]


def candidates(text):
    return [x.strip() for x in SENTENCE.findall(text) if 40 <= len(x.strip()) <= 220]


def assemble(pool):
    chunks = []
    size = 0
    for source in pool:
        text = source['document_text']
        if text:
            chunks.append(text)
            size += len(text)+1
            if size >= 12000:
                break
    return ' '.join(chunks)[:12000]


def select(pool, count, rng):
    require(0 <= count <= len(pool), 'insufficient_pool')
    return [pool[i] for i in sorted(rng.sample(range(len(pool)), count))]


def blend(left, right):
    n = len(left)+len(right)
    require(n, 'empty_sources')
    share = len(right)/n
    i = j = 0
    for k in range(n):
        take = round((k+1)*share) > round(k*share)
        if (take or i == len(left)) and j < len(right):
            yield 'response', right[j]
            j += 1
        else:
            yield 'document', left[i]
            i += 1
    require(i == len(left) and j == len(right), 'interleave_incomplete')


def mixtures(rows, role):
    """Same source assignment, draw, order and labels as the original generator."""
    pools = [[] for _ in range(GROUPS[role])]
    ordered = sorted(rows, key=lambda x: sha256(x['pair_id'].encode('utf8')).hexdigest())
    for i, item in enumerate(ordered):
        pools[i % len(pools)].append(item)
    for group, pool in enumerate(pools):
        document = assemble(pool)
        docs = candidates(document)
        replies = [s for row in pool for s in candidates(row['model_output'])]
        n = 4*(min(40, len(docs), len(replies))//4)
        require(n >= 4, 'insufficient_candidates')
        for target in GRID:
            rng = random.Random(1009*group + int(float(target)*100))
            r = round(n*float(target))
            pairs = list(blend(select(docs,n-r,rng), select(replies,r,rng)))
            yield dict(group=role+'-'+str(group), share=r/n, text=' '.join(t for _,t in pairs),
                       document=document, n_response=r, n_document=n-r,
                       source_pair_ids=[p['pair_id'] for p in pool],
                       components=[dict(source=label,text=q) for label,q in pairs],
                       share_definition=DEFINITION, ai_origin_ground_truth=False)


def fictional_sources():
    result = {}
    for role, groups in GROUPS.items():
        rows = []
        name = 'Люфира' if role == 'train' else 'Озирен'
        for g in range(groups):
            size = 12 if g%2 == 0 else 40
            docs, responses = [], []
            for j in range(size):
                serial = f'{name}‑{g+1}‑{j+1}'
                end = ('', '.', '!', '?')[j%4] if j == size-1 else ('.', '!', '?')[j%3]
                if g % 3 == 0 and j+1 == size:
                    end = ''
                docs.append(f'Запись {serial} фиксирует сборку узора из серебристых треугольников'+end)
                responses.append(f'В варианте {serial} художник расположил охристые полосы вокруг ромба'+end)
            if role == 'val':
                responses[g % size] = docs[g % size]
            rows.append(dict(split=role, pair_id='MX65-'+name+'-'+str(g),
                             document_text='\n'.join(docs), model_output='\n'.join(responses)))
        result[role] = rows
    return result


def source_separation(roles, document_keys, pair_key):
    require(list(roles) == list(GROUPS), 'role_order')
    doc_sets, pair_sets, id_sets = [], [], []
    for role, rows in roles.items():
        require(type(rows) in (list,tuple) and len(rows)>=GROUPS[role], 'source_list')
        docs, pairs, ids = set(), set(), set()
        for row in rows:
            require(type(row) is dict and row.get('split') == role, 'source_split')
            require(all(type(row.get(n)) is str and row[n] for n in
                        ('pair_id','document_text','model_output')), 'source_fields')
            identifiers = document_keys(row)
            require(not isinstance(identifiers,(str,bytes)), 'document_keys')
            identifiers = set(identifiers)
            require(identifiers, 'no_document_keys')
            docs.update(identifiers)
            pairs.add(pair_key(row))
            ids.add(row['pair_id'])
        require(len(ids)==len(rows), 'duplicate_source_id')
        doc_sets.append(docs)
        pair_sets.append(pairs)
        id_sets.append(ids)
    counts = dict(common_doc_keys=len(set.intersection(*doc_sets)),
                  common_pair_keys=len(set.intersection(*pair_sets)),
                  common_pair_ids=len(set.intersection(*id_sets)))
    require(not any(counts.values()), 'overlapping_sources')
    return counts


def observe(role, group, target, answer, document):
    source = set(units(document))
    response = units(answer)
    require(source and response, 'empty_mixture')
    extra = sum(q not in source for q in response)
    signal = F(extra, len(response))
    return dict(role=role, group=group, target=target, raw=signal, answer=answer, document=document,
                total=len(response), new=extra, expect=round(float(signal),4), components=response)


def controls():
    for profile in PROFILES:
        for i in range(12):
            base = [f'Артель Ривана‑{i+1} ведёт учёт голубых витражей в секции {j+1}.' for j in range(4)]
            fresh = [f'В павильоне Юстик‑{i+1} восстановили часть резной арки номер {j+1}.' for j in range(4)]
            doc = '\n'.join(base)
            for k,target in enumerate(GRID):
                n = 0 if profile=='quotation' else 4-k if profile=='reverse' else k
                text = fresh[:n]+base[n:]
                if profile=='normalized':
                    text = [q.upper().replace(' ', '\u00a0\u202f') for q in text]
                yield observe(profile,i,target,'\n'.join(text),doc)


def identity(rows):
    """Exact normal-equation certificate that the unique affine optimum is y=x."""
    require(len(rows)>=3, 'observation_count')
    x = [r['raw'] for r in rows]
    errors = [r['raw']-r['target'] for r in rows]
    det = len(x)*sum(z*z for z in x)-sum(x)**2
    sse = sum(e*e for e in errors)
    eq0 = sum(errors)
    eq1 = sum(a*b for a,b in zip(x,errors,strict=True))
    require(det>0, 'zero_signal_variance')
    require(sse==0 and eq0==0 and eq1==0, 'nonidentity_leaveout')
    return dict(n=len(x),determinant=str(det),SSE=str(sse),sum_residuals=str(eq0),
                sum_x_residuals=str(eq1))


def leaveouts(rows):
    require(len(rows)==60 and {r['group'] for r in rows}==set(range(12)), 'loo_structure')
    for i in range(12):
        require(tuple(r['target'] for r in rows if r['group']==i)==GRID, 'loo_grid')
    all_points = identity(rows)
    omitted = [identity(rows[:i]+rows[i+1:]) for i in range(60)]
    groups = [identity([r for r in rows if r['group']!=i]) for i in range(12)]
    require(all(b['n']==59 for b in omitted) and all(b['n']==55 for b in groups),'loo_size')
    return dict(complete=all_points,single=omitted,groups=groups,distinct_subsets=1+len(omitted)+len(groups),
                excluded_observations=60,excluded_group_observations=60,local_fit=False)


def repetition(rows):
    groups = [r['group'] for r in rows]
    whole = Counter(q for r in rows for q in r['components'])
    local = {g:Counter(q for r in rows if r['group']==g for q in r['components']) for g in set(groups)}
    also = same = other = 0
    for r in rows:
        own = Counter(r['components'])
        for q in r['components']:
            also += whole[q]>own[q]
            same += local[r['group']][q]>own[q]
            other += whole[q]>local[r['group']][q]
    return dict(units=sum(whole.values()),distinct_normalized=len(whole),also_in_another_mixture=also,
                also_in_other_mixture_same_group=same,also_outside_group=other)


def prepare(roles,document_keys,pair_key,source_name):
    sep = source_separation(roles,document_keys,pair_key)
    obs = {name:[] for name in (*GROUPS,*PROFILES)}
    for role, rows in roles.items():
        for index, m in enumerate(mixtures(rows,role)):
            n = m['n_document']+m['n_response']
            group, step = divmod(index, len(GRID))
            expected = F(m['n_response'],n)
            require(n%4==0 and 4<=n<=40 and expected==F(str(m['share']))==GRID[step] and
                    m['group']==role+'-'+str(group) and len(m['components'])==n and
                    sum(t['source']=='response' for t in m['components'])==m['n_response'],'mixture_shape')
            # Newlines preserve every unit, including terminals without punctuation.
            text = '\n'.join(t['text'] for t in m['components'])
            row = observe(role,group,expected,text,m['document'])
            require(row['total']==n,'serialization')
            obs[role].append(row)
        require(len(obs[role])==5*GROUPS[role], 'mixture_count')
    proof = leaveouts(obs['train'])
    for row in controls():
        obs[row['role']].append(row)
    require(all(len(obs[k])==60 for k in PROFILES), 'profile_count')
    counts = {k:dict(Counter(r['total'] for r in obs[k])) for k in GROUPS}
    common = set.intersection(*[{x for r in obs[k] for x in r['components']} for k in GROUPS])
    source = dict(protocol_source=source_name, groups=dict(GROUPS), separation=sep,unit_distributions=counts,
                  common_normalized_sentences=len(common),repetition={k:repetition(obs[k]) for k in GROUPS},
                  rows={k:len(v) for k,v in roles.items()},calibration_observations=proof)
    return obs, source


def fictional():
    obs, source = prepare(fictional_sources(),lambda r:{r['document_text']},
                          lambda r:(r['document_text'],r['model_output']),'new-fictional-90')
    require(source['common_normalized_sentences']==0,'fictional_separation')
    require(source['unit_distributions']=={'train':{12:30,40:30},'val':{12:15,40:15}},'fictional_sizes')
    return obs, source


def from_authorized_lists(train_rows, validation_rows, *, document_keys, pair_key, authorized=False):
    """Caller owns authorization and exact legacy key functions. No I/O or registry fallback."""
    require(authorized is True and callable(document_keys) and callable(pair_key),'explicit_caller_required')
    return prepare({'train':train_rows,'val':validation_rows},document_keys,pair_key,'caller-rows-unverified')


def check_public(row, answer):
    require(type(answer) is dict and type(answer.get('meta')) is dict,'public_schema')
    meta = answer['meta']
    estimate, raw = answer.get('ai_share'), meta.get('ai_share_raw')
    for value in (estimate,raw):
        require(type(value) in (float,int) and math.isfinite(value) and 0<=value<=1,'signal_range')
    checks = dict(accepted=meta.get('ai_share_validation_accepted') is True,
                  calibrated=meta.get('ai_share_calibrated') is True,
                  non_authorship=meta.get('ai_authorship_verified') is False,
                  lexical=meta.get('ai_share_estimator')=='lexical',
                  schema=meta.get('ai_share_signal_schema')=='sentence-copy-novelty-v1',
                  unit=meta.get('ai_share_definition')=='noncopy_sentence_fraction',
                  backend=meta.get('backend')=='compact',
                  lengths=(meta.get('answer_len')==len(row['answer']) and
                           meta.get('doc_len')==len(row['document'])))
    for name, valid in checks.items():
        require(valid, 'metadata_'+name)
    require(raw==float(row['raw']) and estimate==row['expect'],'signal_disagreement')
    return dict(row, estimate=F(str(estimate)), number=estimate)


def summarize(rows):
    n = len(rows)
    require(n>0, 'empty_slice')
    diffs = [r['estimate']-r['target'] for r in rows]
    raw = [abs(r['raw']-r['target']) for r in rows]
    maximum = max(abs(r['number']-float(r['target'])) for r in rows)
    errors = [abs(x) for x in diffs]
    count = sum(e>BOUND for e in errors)
    return dict(n=n,mean_target=str(sum(r['target'] for r in rows)/n),
                mean_estimate=str(sum(r['estimate'] for r in rows)/n),
                mean_signal=str(sum(r['raw'] for r in rows)/n),max_error=str(max(errors)),
                max_error_float=maximum,max_signal_error=str(max(raw)),bias=str(sum(diffs)/n),
                mae=str(sum(errors)/n),above=count,above_fraction=str(F(count,n)),
                within=(count==0 and maximum<=float(BOUND)),signal_within=max(raw)<=BOUND,
                unit_count=sum(r['total'] for r in rows),noncopy_units=sum(r['new'] for r in rows))


def by_step(rows):
    return dict(total=summarize(rows),steps={str(k):summarize([r for r in rows if r['target']==k]) for k in GRID})


def collisions(rows):
    buckets = {}
    for r in rows:
        buckets.setdefault((r['answer'],r['document']),[]).append((r['target'],r['estimate']))
    count = conflicted = 0
    widths = []
    for records in buckets.values():
        require(len({q for _,q in records})==1,'non_deterministic_estimate')
        targets = [q for q,_ in records]
        width = max(targets)-min(targets)
        widths.append(width)
        if width:
            count += 1
            conflicted += len(records)
    return dict(distinct_inputs=len(buckets),conflicting_input_classes=count,records_in_conflict=conflicted,
                necessary_max_error_at_least=str(max(widths)/2))


def contrast(rows):
    stats = by_step(rows)
    constants = 0
    ends = []
    for i in range(12):
        group = [r for r in rows if r['group']==i]
        require(tuple(r['target'] for r in group)==GRID,'contrast_grid')
        ends.append(group[-1]['estimate']-group[0]['estimate'])
        constants += len({r['estimate'] for r in group})==1
    return dict(stats,groups=len(ends),constant_groups=constants,mean_end_delta=str(sum(ends)/len(ends)),
                collisions=collisions(rows))


def assess(results):
    mechanical = {k:by_step(results[r]) for k,r in zip(NAMES,('val','train','train'),strict=True)}
    diagnostics = {p:contrast(results[p]) for p in PROFILES}
    return dict(scope='mechanical sentence-source mixtures',confusion_matrix=None,authorship_verified=False,
                limit=str(BOUND),protocol_passed=None,all_ci_gates=None,mechanical=mechanical,
                synthetic_only=diagnostics,
                synthetic_collisions=collisions(chain.from_iterable(results[p] for p in PROFILES)))


def measure(verify, prepared):
    obs, source = prepared
    rows = {k:[] for k in obs}
    for role, items in obs.items():
        for row in items:
            response = verify(row['answer'],row['document'],backend='compact')
            rows[role].append(check_public(row,response))
    count = sum(len(v) for v in rows.values())
    require(count==330,'call_count')
    metrics = assess(rows)
    passed = [metrics['mechanical'][key]['total']['within'] for key in NAMES]
    return dict(official_m8=False,source=source,calls=count,metrics=metrics,
                diagnostic_max_and_loo=all(passed[:2]),diagnostic_group=passed[-1])
