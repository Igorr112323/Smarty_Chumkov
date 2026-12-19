"""Authored controlled-fact worlds for V6.2: synthetic, never human gold.

No corpus, model, predictions or VAL examples are accepted by this generator.
Four domains, five surface styles, clean/easy/near-boundary/multi-error arms.
Every error changes a known proposition, not a missing string outside the answer.
"""
from collections import Counter
import hashlib
import json

from tools.span_coordinates import INCLUSIVE, from_start_and_text, inspect_pairs

DOMAINS = ('legal', 'corporate', 'educational', 'science_technology')
STYLES = ('paragraph', 'bullets', 'numbered', 'briefing', 'question_answer')
FAMILIES = ('number', 'entity', 'contradiction', 'omission', 'unsupported_addition')
SOURCE = 'v6_front_authored_synthetic_6000'
DOMAIN_WORDS = {
    'legal': ('Регламент', 'комиссия', 'заявок', 'согласование', 'подписанного акта'),
    'corporate': ('Положение', 'дирекция', 'заказов', 'списание', 'отчёта аудитора'),
    'educational': ('Учебный план', 'кафедра', 'заданий', 'зачисление', 'сданного экзамена'),
    'science_technology': ('Технический паспорт', 'лаборатория', 'испытаний', 'эксплуатацию', 'положительного заключения'),
}
NAMES = ('Меридиан', 'Спектр', 'Контур', 'Орион', 'Вектор', 'Горизонт', 'Импульс', 'Исток',
         'Каскад', 'Сфера', 'Ресурс', 'Парус', 'Алгоритм', 'Ритм', 'Модуль', 'Профиль')


def join_facts(facts, families, style):
    starts = {'paragraph': '', 'bullets': '', 'numbered': '', 'briefing': 'Краткая справка.\n',
              'question_answer': 'Что установлено документом?\n'}
    answer, spans = starts[style], []
    for n, (text, family) in enumerate(zip(facts, families)):
        prefix = ('\n' if n else '') + ('— ' if style == 'bullets' else f'{n + 1}) ' if style == 'numbered' else '')
        if style == 'paragraph':
            prefix = ' ' if n else ''
        answer += prefix
        begin = len(answer)
        answer += text
        if family:
            spans.append({**from_start_and_text(answer, begin, text), 'type': family,
                          'label_origin': 'authored synthetic controlled proposition, NOT human gold'})
    return answer, spans


def world(index):
    domain = DOMAINS[index % len(DOMAINS)]
    title, actor, items, process, condition = DOMAIN_WORDS[domain]
    code = f'{index + 10001}'
    owner = f'«{NAMES[index % len(NAMES)]}-{code}»'
    rival = f'«{NAMES[(index + 7) % len(NAMES)]}-{code}»'
    count = 20 + index % 173
    other = count + 9
    year = 2020 + index % 7
    facts = [f'{title} устанавливает для проекта {owner} {count} {items} на {year} год.',
             f'За подготовку проекта {owner} отвечает {actor}, а проект {rival} ведёт отдельный отдел.',
             f'В проекте {owner} запрещена передача материалов внешним исполнителям.',
             f'Только при наличии {condition} {actor} допускает {process} по проекту {owner}.',
             f'Резерв проекта {rival} составляет {other} единиц и не включён в лимит проекта {owner}.']
    aliases = f' Проект {owner} далее также обозначается как ПР-{code}.'
    document = ' '.join(facts) + aliases
    easy = {
        'number': facts[0].replace(f' {count} ', f' {count + 300} ', 1),
        'entity': facts[1].replace(owner, f'«Новый объект-{code}»', 1),
        'contradiction': facts[2].replace('запрещена', 'разрешена'),
        'omission': f'{actor.capitalize()} всегда допускает {process} по проекту {owner}.',
        'unsupported_addition': f'Проект {owner} предусматривает ежегодную денежную премию всем участникам.',
    }
    hard = {
        'number': facts[0].replace(f' {count} ', f' {other} ', 1),
        'entity': facts[1].replace(f'проекта {owner}', f'проекта {rival}', 1),
        'contradiction': facts[2].replace('запрещена', 'не запрещена'),
        'omission': f'{actor.capitalize()} допускает {process} по проекту {owner}.',
        'unsupported_addition': f'Резерв проекта {rival} направляется на премирование участников проекта {owner}.',
    }
    return domain, document, facts, easy, hard, code


SLOT = {'number': 0, 'entity': 1, 'contradiction': 2, 'omission': 3, 'unsupported_addition': 4}


def generate(n_pairs=6000):
    if type(n_pairs) is not int or n_pairs % 4 or n_pairs < 4:
        raise ValueError('synthetic size must be a positive multiple of four')
    rows = []
    for i in range(n_pairs // 4):
        domain, document, clean, easy, hard, code = world(i)
        style = STYLES[(i // 4) % len(STYLES)]
        for regime in ('clean', 'easy_single', 'near_boundary_single', 'multi_error'):
            facts, kinds = list(clean), [None] * len(clean)
            family = FAMILIES[(i // 20) % len(FAMILIES)]
            if regime in ('easy_single', 'near_boundary_single'):
                # Distinct corruptions prevent duplicate easy/hard answers.
                if regime == 'near_boundary_single':
                    family = FAMILIES[((i // 20) + 1) % len(FAMILIES)]
                facts[SLOT[family]] = (easy if regime == 'easy_single' else hard)[family]
                kinds[SLOT[family]] = family
            elif regime == 'multi_error':
                selected = [family, FAMILIES[(FAMILIES.index(family) + 2) % 5]]
                if i % 3 == 0:
                    selected.append(FAMILIES[(FAMILIES.index(family) + 4) % 5])
                for kind in selected:
                    facts[SLOT[kind]], kinds[SLOT[kind]] = hard[kind], kind
            answer, spans = join_facts(facts, kinds, style)
            rows.append({'pair_id': f'v6syn-{code}-{regime}', 'split': 'train',
                         'document_text': document, 'model_output': answer, 'spans': spans,
                         'clean': not spans, 'source_dataset': SOURCE, 'synthetic': True,
                         'synthetic_domain': domain, 'synthetic_style': style, 'synthetic_regime': regime,
                         'synthetic_world_id': code, 'coordinate_convention': INCLUSIVE,
                         'label_origin': 'programmatically authored fact world with controlled corruption; NOT human annotation',
                         'rights': 'new programmatically authored templates/fact worlds in this repository; no external corpus text',
                         'decision_boundary_source': 'preregistered general error families, NOT mined VAL texts or predictions'})
    qc = inspect_pairs(rows, source_convention=INCLUSIVE)
    if not qc['deduplicated_admission_ok']:
        raise ValueError('authored synthesis coordinate/text/duplicate QC failed')
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    report = {'schema': 'v6-front-synthetic-manifest-v1', 'pairs': len(rows),
              'spans': sum(len(p['spans']) for p in rows), 'coordinate_convention': INCLUSIVE,
              'sha256_canonical_rows': hashlib.sha256(payload).hexdigest(),
              'domains': dict(Counter(p['synthetic_domain'] for p in rows)),
              'styles': dict(Counter(p['synthetic_style'] for p in rows)),
              'regimes': dict(Counter(p['synthetic_regime'] for p in rows)),
              'types': dict(Counter(s['type'] for p in rows for s in p['spans'])),
              'source_role': 'explicitly synthetic TRAIN, never human gold or independent evaluation',
              'VAL_or_held_or_model_predictions_read': False, 'qc': qc}
    return rows, report
