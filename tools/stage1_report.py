"""CI-only editorial consolidation of existing aggregate evidence; no models/data.

This copies measured values and conditional CIs; it does not re-evaluate a
corpus, rebootstrap, retune, refit, publish a Release, or certify current HEAD.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools import auto_v6_evidence as transport

SOURCES = {
    'phaseS': 'docs/reports/v6-parallel-evidence/v6-front-study.json',
    'noise': 'docs/reports/v6-next-evidence/v6-next-noise.json',
    'curriculum': 'docs/reports/v6-next-evidence/v6-next-experiment.json',
    'oof': 'docs/reports/v6-oof-evidence/v6-oof-selection.json',
    'contract': 'docs/reports/v6-contract40-evidence/completed-selection.json',
    'qc': 'docs/reports/v6-qc-evidence/ordinary-completed-selection.json',
    'final_silver': 'docs/reports/v6-final-evidence/silver.json',
    'final_stack': 'docs/reports/v6-final-evidence/stack.json',
    'final_freeze': 'docs/reports/v6-final-evidence/freeze.json',
    'final_val': 'docs/reports/v6-final-evidence/val.json',
    'adapter': 'docs/reports/negative-results-evidence/adapter-training.json',
    'encoder177': 'docs/reports/negative-results-evidence/encoder-comparison.json',
    'paired': 'docs/reports/negative-results-evidence/paired-training.json',
    'v5_control': 'docs/reports/model-session-v5-control-ci.json',
    'v5_repair': 'docs/reports/model-session-v5-part4-ci.json',
    'data': 'data/frozen_manifest.json',
    'gate31': 'docs/reports/gate-31-01-status.md',
    'browser': 'data/v6_authored_browser_incident.json',
    'release': 'docs/releases/windows-publication-readiness.md',
    'curve': 'docs/reports/stage1-evidence/tradeoff.json',
}
OPTIONAL_SOURCES = {
    'modern': 'docs/reports/stage1-evidence/modern-encoder.json',
    'modern_preflight': 'docs/reports/stage1-evidence/modern-preflight.json',
    'modern_fixtures': 'docs/reports/stage1-evidence/modern-fixtures.json',
    'modern_fixture_incident': 'docs/reports/stage1-evidence/modern-authored-failure-diagnostic.json',
    'registration_scope': 'data/stage1_registration_PR_scope_audit.json',
}


def source_paths():
    return {**SOURCES, **{k:v for k,v in OPTIONAL_SOURCES.items() if (ROOT/v).is_file()}}


CONTROLS = {
    'phaseS': {'original_reference', 'coordinate_control'},
    'curriculum': {'fresh_common_control', 'matched_gold_only_HGB', 'matched_gold_only_GBT'},
    'oof': {'common_control'}, 'contract': {'common_control', 'native_lexical'},
    'qc': {'retained_SELECT_winner'}, 'final_silver': {'baseline', 'winner'}, 'final_stack': set(),
}


def load(path):
    return transport.strict_json(transport.regular(path).read_bytes())


def fmt(v): return 'null' if v is None else f'{v:.6f}'
def bounds(v): return 'не рассчитан' if v is None else '[' + '; '.join(fmt(x) for x in v) + ']'
def ci_fmt(point, ci=None): return fmt(point) + (' ' + bounds(ci) if ci is not None else '')
def clean(s): return str(s).replace('|', '\\|').replace('\n', ' ')


def ci_from(stats):
    if not stats: return None, None
    return stats['SpanF1']['CI95_percentile'], stats['tokenFPR']['CI95_percentile']


def catalog(s):
    """Protocol-scoped measured arms/cells, NOT independent architectures/refits."""
    rows = []
    for group in ('phaseS', 'curriculum', 'oof', 'contract', 'qc', 'final_silver', 'final_stack'):
        source = s[group]; key = 'arms' if group in {'phaseS','curriculum','final_silver','final_stack'} else 'OOF_arms'
        for name, arm in source[key].items():
            metrics = arm['val' if group in {'phaseS','curriculum'} else 'OOF']
            if group == 'phaseS':
                stats = s['noise']['pair_bootstrap']['arms'][name]; scope = 'conditional pair / reused VAL'
            elif group == 'curriculum':
                u = source['uncertainty']
                stats = u['control'] if name == 'fresh_common_control' else u['paired_comparisons'][name+'__vs__fresh_common_control']
                scope = 'conditional pair / VAL-selected'
            else:
                u = source['primary_uncertainty' if group == 'qc' else 'uncertainty']
                stats = u['primary_document_source_components']['arms'][name]; scope = 'conditional components / outer OOF'
            a,b = ci_from(stats)
            decision = 'control/reference' if name in CONTROLS[group] else 'измерено; не product promotion'
            if group == 'curriculum' and name == 'curriculum_RuFacts': decision = 'historical research inclusion only; not significant / not product'
            if group == 'final_silver' and name == 'silver': decision = 'не улучшил point vs winner; не принят'
            if group == 'final_stack': decision = 'все honest point gates FAIL; GBM выбран лишь development freeze'
            rows.append({'group':group,'configuration':name,'metric':metrics,'F1_CI':a,'FPR_CI':b,
                         'scope':scope,'decision':decision,'control':name in CONTROLS[group],
                         'unit':'arm','source':SOURCES[group]})
    # Active adapter blend cells share one fitted adapter; no zero-weight
    # disabled component is counted as a successful new model.
    for cell in s['adapter']['cells']:
        if cell['adapter_weight'] <= 0: continue
        rows.append({'group':'V2 adapter','configuration':f"anchored active beta={cell['adapter_weight']}",
            'metric':cell['val'],'F1_CI':None,'FPR_CI':None,'scope':'historical VAL-selected; no own bootstrap',
            'decision':'active blend не принят','control':False,'unit':'blend cell, shared adapter fit','source':SOURCES['adapter']})
    rows.append({'group':'V3 encoder','configuration':'DeepPavlov/rubert-base-cased, frozen 177M historical',
        'metric':s['encoder177']['val'],'F1_CI':None,'FPR_CI':None,'scope':'historical VAL-selected matched encoder study',
        'decision':'не принят: нет gain, speed/rights blockers','control':False,'unit':'encoder study','source':SOURCES['encoder177']})
    rows.append({'group':'V5 genuine CE','configuration':'best active last-block+CLS verifier (not beta0)',
        'metric':s['paired']['best_positive']['val'],'F1_CI':None,'FPR_CI':None,'scope':'historical VAL-selected best active cell',
        'decision':'не принят; TRAIN learning и exact repeat не равны downstream gain','control':False,
        'unit':'best active cell; not all15 distinct fits','source':SOURCES['paired']})
    if 'modern' in s:
        for slot,arm in s['modern']['candidates'].items():
            if arm['status']!='measured':continue  # Infeasible is NOT a zero-score experiment.
            a,b=ci_from(arm['uncertainty']['document_source_components'])
            rows.append({'group':'modern candidate CE','configuration':arm['model_id']+' / '+slot,
                'metric':arm['quality'],'F1_CI':a,'FPR_CI':b,
                'scope':'conditional components /3outer folds; family selected on reused TRAIN',
                'decision':'research inclusion only; no product promotion' if arm['research_inclusion'] else 'не прошёл inclusion; сохранён отрицательный point',
                'control':False,'unit':'fixed candidate arm;6exact refits not separate experiments','source':OPTIONAL_SOURCES['modern']})
    if len(rows) < 50: raise ValueError('report must retain at least50 measured configurations, including negative results')
    return rows


def catalog_markdown(rows, s):
    controls = sum(r['control'] for r in rows)
    lines = [f'В каталоге **{len(rows)} измеренных protocol-scoped конфигураций**, из них {controls} controls/references. '
        'Это arms и явно обозначенные blend cells, **не** столько независимых studies/архитектур. '
        'Одна гипотеза может повторяться под другим split/контролем; exact process refits не добавляются к этому числу. '
        'Исторические unmeasured позиции не включены. Полный machine-readable каталог: '
        '[experiments.json](stage1-evidence/experiments.json).', '',
        '| ID | Протокол / конфигурация | Span TP/FP/FN | SpanF1 [95%CI] | tokenFPR [95%CI] | Решение |',
        '|---|---|---|---|---|---|']
    for i,r in enumerate(rows,1):
        m = r['metric']; a = m['span_level']; t = m['token_level']
        lines.append(f"|E{i:03d}|{clean(r['group'])}: `{clean(r['configuration'])}`|{a['tp']}/{a['fp']}/{a['fn']}|"
                     f"{ci_fmt(a['f1'],r['F1_CI'])}|{ci_fmt(t['fpr'],r['FPR_CI'])}|{clean(r['decision'])}|")
    lines += ['', 'Phase S/C/T: conditional **pair** intervals, repeatedly reused/selected VAL; '
        'document sensitivity остаётся в первичных JSON. OOF/contract/QC/final: conditional '
        '**document/source-component** intervals. У исторических adapter/encoder/CE собственные '
        'CI здесь не рассчитывались: отсутствие скобок означает «не рассчитан», не нулевую uncertainty. '
        'Для всех строк raw token/pair/fragment matrices и provenance сохранены в machine-readable каталоге/источниках.']
    return '\n'.join(lines)


def final_quality(s):
    val, silver, stack, freeze = (s[k] for k in ('final_val','final_silver','final_stack','final_freeze'))
    lines = ['| Конфигурация / протокол | Span TP/FP/FN | F1 [95% component CI] | tokenFPR [95% component CI] |',
             '|---|---|---|---|']
    for source,name in [(silver,'baseline'),(silver,'winner'),(silver,'silver'),(stack,'stack_average'),(stack,'stack_logistic'),(stack,'stack_gbm')]:
        m=source['arms'][name]['OOF']; a,b=ci_from(source['uncertainty']['primary_document_source_components']['arms'][name])
        lines.append(f"|honest disjoint-policy outer OOF · {name}|{m['span_level']['tp']}/{m['span_level']['fp']}/{m['span_level']['fn']}|{ci_fmt(m['span_level']['f1'],a)}|{ci_fmt(m['token_level']['fpr'],b)}|")
    for label,m,u in [
        ('selected freeze OOF-development — selection-optimistic',freeze['OOF_development_selected_point'],freeze['OOF_development_conditional_CI_NOT_selection_corrected']['primary_document_source_components']['arms']['selected_OOF_development_point']),
        ('sole final reused VAL — NOT independent held',val['VAL'],val['uncertainty']['primary_document_source_components']['arms']['final_frozen'])]:
        a,b=ci_from(u);c=m['span_level']
        lines.append(f"|{label}|{c['tp']}/{c['fp']}/{c['fn']}|{ci_fmt(c['f1'],a)}|{ci_fmt(m['token_level']['fpr'],b)}|")
    m=val['VAL'];t=m['token_level']
    lines += ['', f"Final VAL token TP/FP/FN/TN: **{t['tp']}/{t['fp']}/{t['fn']}/{t['tn']}**; span precision {fmt(m['span_level']['precision'])}, recall {fmt(m['span_level']['recall'])}. "
        f"Run [{val['provenance']['run_id']}]({val['provenance']['run_url']}), source `{val['provenance']['sha']}`. "
        '**Обе договорные point цели FAIL.** `all_pass=true` у stage означает корректное исполнение/архивирование, не выполнение целей. '
        'Chosen family и development operating point не являются независимой outer оценкой. '
        'Никакого rescue после VAL, переобучения по его ошибкам или held-прогона не выполнено.']
    return '\n'.join(lines)


def curve_markdown(s):
    c=s['curve']; lines=[f"Анализ: [{c['provenance']['run_id']}]({c['provenance']['run_url']}), **{c['grid_points']} точек**. "
        'Модель — финальный `stack_gbm`, не историческая база `winner`. Только сохранённые TRAIN OOF scores; '
        'uniform shift всех type cuts, остальные knobs фиксированы. Разрешение .001; это весь зарегистрированный конечный путь, '
        'не глобальный optimum всех decoder policies.', '',
        '![OOF development trade-off](stage1-evidence/frozen-winner-curve.svg)', '',
        '[Все точки, counts и обе серии CI — CSV](stage1-evidence/frozen-winner-curve.csv). '
        'В таблице — максимум F1 при реализованном FPR≤бюджета **на этом пути**, без интерполяции.', '',
        '| Бюджет | Development F1 [95% CI] | Фактический FPR [95% CI] | λ | Потеря F1 к best того же пути |',
        '|---|---|---|---|---|']
    for budget,p in c['development_budget_maxima'].items():
        ci=p['CI95_pointwise_document_source']
        lines.append(f"|{budget}|{ci_fmt(p['SpanF1'],ci['SpanF1'])}|{ci_fmt(p['tokenFPR'],ci['tokenFPR'])}|{p['cut_shift']:.6f}|{fmt(p['loss_vs_best_on_same_scalar_path'])}|")
    best=c['best_on_scalar_path'];ci=best['CI95_pointwise_document_source']
    lines += ['', f"Лучшая F1-точка **этого же** scalar path: F1 {ci_fmt(best['SpanF1'],ci['SpanF1'])}, "
        f"tokenFPR {ci_fmt(best['tokenFPR'],ci['tokenFPR'])}, λ={best['cut_shift']:.6f}. "
        'Она не проходит FPR≤.40. Потери в таблице — абсолютная разность F1 с этой точкой, не причинный эффект '
        'и не отличие от глобально лучшего возможного decoder. Отдельный selection-corrected CI разности не рассчитан.',
        '', '**Selection-optimistic:** frozen full-OOF policy и бюджетные максимумы используют те же OOF labels. '
        'Это описательная достижимость на development сетке, не обещание внешнего качества.', '',
        '| Calibration budget | Disjoint-policy outer F1 [95% CI] | Реализованный outer tokenFPR [95% CI] |',
        '|---|---|---|']
    for budget,p in c['disjoint_policy_outer_points'].items():
        m=p['metrics'];a,b=ci_from(p['CI95_document_source'])
        lines.append(f"|{budget}|{ci_fmt(m['span_level']['f1'],a)}|{ci_fmt(m['token_level']['fpr'],b)}|")
    lines += ['', 'Вторая таблица выбирает λ только на сохранённых inner whole-chain calibration scores и их own inner policies, '
        'не на full-OOF policy. Calibration и outer components исключены из соответствующих fits всей цепочки. '
        '**Calibration budget не гарантирует outer FPR.** Само семейство stack_gbm уже выбрано по всем outer labels, '
        'поэтому даже эта таблица chosen-family conditional, не полностью selection-corrected. '
        'Все интервалы pointwise; не simultaneous bands, не model/annotation-selection uncertainty и не population FPR guarantee.']
    return '\n'.join(lines)


def evidence_link(key,s):
    if key=='modern' and key not in s:
        return '[ограниченный протокол](../protocol/modern-encoder-stage1.md); измерение см. §7'
    path={**SOURCES,**OPTIONAL_SOURCES}[key]
    rel=('../../'+path if path.startswith('data/') else '../releases/windows-publication-readiness.md' if key=='release'
         else Path(path).name if Path(path).parent.as_posix()=='docs/reports' else Path(path).relative_to('docs/reports').as_posix())
    own=s.get(key)
    if isinstance(own,dict) and 'provenance' in own:
        p=own['provenance'];return f"[{key}]({rel}), [CI{p['run_id']}]({p['run_url']}) / `{p['sha'][:10]}`"
    return f'[{key}]({rel})'


def matrix(s, issues=None):
    registry=load(ROOT/'data/stage1_requirements.json');entries=registry['items'];ids=[r['id'] for r in entries]
    required={*(f'M{i}' for i in range(1,21)),*(f'D{i}' for i in range(1,13)),*(f'I{i}' for i in range(1,11)),*(f'ТЗ{i}' for i in range(1,10)),*(f'Э{i}' for i in range(1,4))}
    if set(ids)!=required or len(ids)!=len(required):raise ValueError('complete unique ТЗ/M/D/I/additional matrix required')
    lines=['| Пункт / требование | Статус и scope | Доказательство / что не закрыто |','|---|---|---|']
    machine=[]
    for entry in entries:
        r=copy.deepcopy(entry);n=r.get('issue');tracker=''
        if 'modern' in s and s['modern'].get('all_candidates_terminal') is True:
            modern=s['modern'];measured=[c for c in modern['candidates'].values() if c['status']=='measured']
            if r['id']=='Э2':
                r['status']='COMPLETED LIMITED TRACK / RESEARCH ONLY' if modern['selected_research_candidate'] else 'COMPLETED LIMITED TRACK / NO INCLUSION'
                r['scope_and_remaining']='Ровно два зафиксированных кандидата имеют terminal measured/infeasible исходы. ' \
                    'Technical infeasible не называется отрицательным F1; нет третьего кандидата/VAL rescue/product promotion.'
            elif r['id']=='Э3':
                good=measured and all(c['all_actual_int8_weight_budgets_met'] for c in measured)
                r['status']='ACTUAL WEIGHTS CHECKED / SCOPED' if good else 'ARTIFACT INFEASIBLE / NOT QUALIFIED'
                outcomes='; '.join(c['model_id']+': '+str(c['maximum_actual_combined_weight_bytes'])+' B' for c in measured)
                r['scope_and_remaining']='Фактические combined inference weights: '+(outcomes or 'нет task-qualified экспорта')+'. ' \
                    'Strict offline reload и float embeddings/norms раскрыты в §7/preflight. ' \
                    'Byte budget <530000000 B не означает прохождение качества, tokenFPR, RAM/speed или договорного ориентира.'
        if n is not None:
            state=(issues or {}).get(n,{}).get('state','not queried')
            tracker=f' · [#{n}](https://github.com/Igorr112323/Smarty_Chumkov/issues/{n}) tracker:{state}'
            r['tracker_state']=state
        links='; '.join(evidence_link(k,s) for k in r['evidence_sources'])
        lines.append(f"|**{r['id']}** {clean(r['requirement'])}{tracker}|**{clean(r['status'])}**|{clean(r['scope_and_remaining'])}<br>{links}|")
        machine.append(r)
    return '\n'.join(lines),machine


def speed_markdown(s):
    source=s['v5_repair'];variants=source['bases']['retained-ensemble']['variants']
    lines=['Ниже — конкретная историческая compiled-repair серия, **не текущая квалификация V6/modern**. '
        'Все варианты сохранили feature equality, но не закрыли model warm1k/cold50k. '
        'Более поздний известный failed speed gate не заменён этой таблицей и не объявлен исправленным.', '',
        '| Вариант | Cold50k, gate timer | Worst warm1k | Worst warm50k |','|---|---|---|---|']
    for name,v in variants.items():
        bench=v['benchmark']
        # Schema is deliberately strict; a different speed report cannot be
        # silently relabelled or have a missing scenario filled with zero.
        if bench['backend'] != 'model': raise ValueError('model speed evidence required')
        def scenario(n):
            return next(x for x in bench['scenarios'] if x['scenario']==n)
        a=scenario('answer-1000');b=scenario('answer-50000')
        lines.append(f"|{name}|{fmt(b['cold_seconds'])}с|{fmt(a['max_seconds'])}с|{fmt(b['max_seconds'])}с|")
    lines += ['', f"[Полные scenarios/samples/profiles/SHA]({Path(SOURCES['v5_repair']).name}), [CI{source['provenance']['run_id']}]({source['provenance']['run_url']}). "
        'Неизменённые исходные warm gates: .025/.8/45с; дополнительные .03/1/60с и cold50k≤1с. '
        'Ни benchmark rerun, ни новая speed-оптимизация в отчётной фазе не выполнялись.']
    return '\n'.join(lines)


def modern_summary(s):
    if 'modern' not in s:return '**Современный encoder-трек пока не завершён.**'
    result=s['modern'];measured=[c for c in result['candidates'].values() if c['status']=='measured']
    selected=result['selected_research_candidate']
    conclusion=('Research inclusion: '+selected+'; это не runtime promotion.') if selected else 'Ни один кандидат не включён в research pipeline.'
    return (f"Ограниченный modern-encoder трек завершён:2terminal исхода, из них измерено {len(measured)}. "
        +conclusion+' Technical infeasible не означает F1=0 или невозможность будущего улучшения. VAL/held не открывались.')


def modern_markdown(s):
    if 'modern' not in s:
        return ('**Не завершён / не измерен.** Разрешён только один ограниченный трек; '
            'современный encoder не объявляется обученным по одному shortlist или upstream benchmark. '
            '[Протокол](../protocol/modern-encoder-stage1.md) фиксирует кандидатов, OOF/refits, '
            'actual-byte budget и критерий +.005. До терминальной CI-квитанции этот пункт остаётся незавершённым; '
            'весь этап не объявляется полностью завершённым.')
    result=s['modern']
    if (result['schema']!='stage1-modern-encoder-result-v1' or result.get('all_candidates_terminal') is not True
            or set(result['candidates'])!={'small','base'} or result['fixed_candidates']!=2):
        raise ValueError('exact two terminal fixed-candidate outcomes required, not a shortlist')
    p=result['provenance']
    lines=[modern_summary(s),'',f"[Итоговый CI{p['run_id']}]({p['run_url']}), source `{p['sha']}`. "
        '[Протокол](../protocol/modern-encoder-stage1.md); [preflight aggregate](stage1-evidence/modern-preflight.json).',
        '', 'Intervention: native Russian ModernBERT в joint document–candidate CE;2epochs, trainable last block + новая CLS head, '
        'до1024unique encoded TRAIN windows/fit. Остальной encoder frozen. Fixed β=.10 к сохранённым stack_gbm risks; '
        'candidate coordinates, lexical/five-channel features, evidence и decoder не менялись. '
        'Это двухветочная CE-добавка, **не** замена всех пяти каналов новым encoder и не полноразмерное fine-tuning.', '',
        '| Slot / модель | Immutable pretrained SHA | Terminal scope | Task fit invocations completed/started | Max actual combined weight bytes |',
        '|---|---|---|---|---|']
    for slot,body in result['candidates'].items():
        attempts=body.get('fit_invocations_started',0);done=body.get('fit_invocations_completed',0)
        size=body.get('maximum_actual_combined_weight_bytes')
        lines.append(f"|{slot} · `{body['model_id']}`|`{body.get('upstream_commit_sha') or 'не подтверждён'}`|{body['status']}|{done}/{attempts}|{size if size is not None else 'нет task-qualified экспорта'}|")
    lines += ['', 'Int8 означает dynamic qint8 Linear; embeddings/norms остаются float. '
        'Лимит **530000000decimal bytes** применяется к новому CE state плюс фактические существующие tiny2/frozen-base inference assets; '
        'config/tokenizer bytes раскрыты отдельно в preflight. Номинальные parameters не заменяют export measurement; RAM и новые speed gates не измерялись.', '',
        '| Измеренный кандидат | Span TP/FP/FN | SpanF1 [95% component CI] | ΔF1 vs frozen stack [paired95%CI] | tokenFPR [95% component CI] | Inclusion |',
        '|---|---|---|---|---|---|']
    measured=[];notes=[]
    for slot,body in result['candidates'].items():
        if body['status']!='measured':continue
        measured.append(slot);u=body['uncertainty']['document_source_components'];m=body['quality'];f=u['SpanF1']
        lines.append(f"|{slot}|{m['span_level']['tp']}/{m['span_level']['fp']}/{m['span_level']['fn']}|"
            f"{ci_fmt(m['span_level']['f1'],f['CI95_percentile'])}|{ci_fmt(f['delta_vs_control'],f['paired_delta_CI95_percentile'])}|"
            f"{ci_fmt(m['token_level']['fpr'],u['tokenFPR']['CI95_percentile'])}|{body['research_inclusion']}|")
        t=m['token_level']
        notes.append(f"\n{slot}: token TP/FP/FN/TN={t['tp']}/{t['fp']}/{t['fn']}/{t['tn']}; "
            f"fresh fits={body['fresh_fit_bundles']}, independent-process refits={body['independent_process_refits']}, "
            f"all exact={body['all_refits_exact']}; Holm family2 p(F1)={fmt(f['Holm_p_family2'])}, "
            f"p(FPR)={fmt(u['tokenFPR']['Holm_p_family2'])}.\n")
    lines.extend(notes)
    if not measured:lines += ['','**Ни один кандидат не имеет task quality measurement.** Таблица пуста намеренно; F1/FPR/CI не выдумываются.']
    for slot,body in result['candidates'].items():
        if body['status']!='measured':
            lines += ['',f"**{slot}: {body['status']}.** Фаза: {clean(body.get('phase',body.get('preflight_phase','corpus-free preflight')))}. "
                'Совместимость/доступность/ресурсный исход не является измерением quality; подробный technical traceback остаётся в raw CI artifact.']
    lines += ['', 'Primary20000bootstrap resamples whole document/source components, seed20261204; '
        'whole-pair sensitivity seed20261203 в JSON. Shared draws и paired comparisons к тому же frozen honest-policy stack control. '
        'Holm family=2 на каждом metric; infeasible slots не сокращают multiplicity. '
        'Практическое inclusion: ΔF1≥+.005 absolute и outer tokenFPR≤.40, все refit/int8/offline/bytes gates; '
        'p-value сам по себе не заменяет это правило. CI conditional, не включают refit/annotation/adaptive-selection uncertainty. '
        'Chosen stack family ранее выбрана по тем же outer labels; это не independent held.', '',
        '**Новых full-TRAIN/base fits, VAL inference/rescue, held, runtime promotion или Release не выполнялось.** '
        '`all_pass=true` означает завершённую фиксацию исходов, не product acceptance. Ограниченный трек на этом закрыт; '
        'третьего кандидата, расширения сетки или благоприятного ретрая нет.']
    if 'modern_fixture_incident' in s:
        incident=s['modern_fixture_incident'];green=s.get('modern_fixtures')
        lines += ['',f"**Сохранённый corpus-free технический инцидент:** first authored CI{incident['source_authored_run_id']} "
            f"имел {incident['saved_failure_count']} failures. Upstream ModernBertConfig.to_dict не сохраняет reference_compile; "
            'исправлено явным manifest-bound CPU/eager loader до любого pretrained/task доступа, не сменой параметров/кандидатов. '
            '[Неудачные проверки и их saved diagnostic](stage1-evidence/modern-authored-failure-diagnostic.json), '
            '[техническая поправка с неизменными scientific knobs](../../data/stage1_modern_encoder_technical_amendment.json).']
        if green:
            lines += [f"После поправки: authored tests={green['tests']}, failures={green['failures']}, errors={green['errors']}, skipped={green['skipped']}; "
                f"[CI{green['provenance']['run_id']}]({green['provenance']['run_url']}). Это synthetic mechanics, не pretrained/task quality."]
    return '\n'.join(lines)


def data_markdown(s):
    d=s['data'];f=s['final_silver'];a=f['admission']
    # Registry layouts are checked in CI before rendering, not guessed from
    # nominal corpus names or historical report prose.
    outputs=d['outputs']
    lines=['| Frozen роль | Пар | Spans | Допустимый scope |','|---|---|---|---|']
    for name,scope in [('train.jsonl','обучение/fit-local derivatives'),('val.jsonl','исторически reused development; не независимый test'),('held351_v4.jsonl','только structural manifest metadata; новая оценка не открыта')]:
        item=outputs[name]
        lines.append(f"|{name}|{item['pairs']}|{item['spans']}|{scope}|")
    lines += ['', f"V6 evaluation reference: **{a['human_origin_reference_pairs']} existing human-origin TRAIN pairs / {a['human_origin_reference_spans']} spans**. "
        f"Консервативно исключено {sum(a['parent_sources_excluded_for_incomplete_lineage'].values())} parent rows с неполной donor lineage. "
        f"Silver: {a['TRAIN_admitted_pairs']} pairs / {a['silver_spans']} spans; genuine new human labels={a['genuine_human_new_labels']}. "
        f"Точно {a['old_natural_weak_observations_retired']} weak duplicates retired; оставшиеся625 не добавлялись к winner. "
        'Original silver relative weight .2, source/donor/ancestor exclusions и unchanged human-origin QC reference сохранены. '
        'Это TRAIN admission, не расширение evaluation gold.']
    return '\n'.join(lines)


def validate_sources(s, *, live=True):
    seen={};records={}
    for key,path in source_paths().items():
        p=ROOT/path
        if not p.is_file():raise ValueError('missing registered report input: '+path)
        own=s.get(key);entry={'path':path,'sha256':sha256(p)}
        if isinstance(own,dict) and isinstance(own.get('provenance'),dict):
            prov=own['provenance'];rid=int(prov['run_id']);entry['CI_run_id']=rid;entry['CI_source_sha']=prov['sha']
            if live:
                run=seen.setdefault(rid,transport.gh('actions/runs/'+str(rid))) if rid not in seen else seen[rid]
                if (run['status']!='completed' or run['conclusion']!='success' or run['head_sha']!=prov['sha'] or run['run_attempt']!=1):
                    raise ValueError('terminal source CI identity differs: '+path)
        records[key]=entry
    return records


def validate_final_archives(*, root=None):
    """Authenticate historical reports, NOT the current execution source tree.

    verify_archive checks receipt status/attempt, exact report bytes and body
    run/SHA. V6 execution guards remain unchanged and are not editorial guards.
    """
    from tools.final_campaign_v6 import verify_archive
    root = ROOT if root is None else Path(root)
    for stage in ('silver', 'stack', 'freeze', 'val'):
        receipt, _ = verify_archive(f'data/v6_final_campaign/{stage}-receipt.json', root=root)
        if receipt['report_path'] != SOURCES['final_' + stage]:
            raise ValueError('historical final receipt points to another report: ' + stage)


def render(out, *, live=True):
    s={key:load(ROOT/path) for key,path in source_paths().items() if path.endswith('.json')}
    if 'modern' in s:
        receipt=load(ROOT/'data/stage1_modern_encoder_receipt.json')
        if (receipt['report_sha256']!=sha256(ROOT/OPTIONAL_SOURCES['modern'])
                or receipt['run_id']!=int(s['modern']['provenance']['run_id'])
                or s['modern']['all_pass'] is not True or s['modern']['VAL_or_held_payload_opened'] is not False
                or s['modern']['runtime_promoted'] is not False):
            raise ValueError('authenticated terminal modern aggregate receipt required')
    if not (ROOT/'data/stage1_tradeoff_receipt.json').is_file():raise ValueError('finish/archive part1 before report consolidation')
    r=load(ROOT/'data/stage1_tradeoff_receipt.json')
    if r['report_sha256']!=sha256(ROOT/SOURCES['curve']):raise ValueError('authenticated curve receipt/report differs')
    for name,contract in s['curve']['public_files'].items():
        path=ROOT/'docs/reports/stage1-evidence'/name
        if sha256(path)!=contract['sha256'] or path.stat().st_size!=contract['bytes']:
            raise ValueError('CI curve CSV/SVG bytes differ')
    validate_final_archives()
    source_records=validate_sources(s,live=live)
    issues={}
    if live:
        response=transport.gh('issues?state=all&per_page=100')
        if len(response)>=100:raise ValueError('explicit issue pagination needed; do not silently omit statuses')
        issues={int(i['number']):{'state':i['state'],'title':i['title'],'updated_at':i['updated_at']} for i in response if not i.get('pull_request')}
    rows=catalog(s);requirements,items=matrix(s,issues)
    out=Path(out);(out/'docs/reports/stage1-evidence').mkdir(parents=True,exist_ok=False)
    evidence=out/'docs/reports/stage1-evidence'
    write_json(evidence/'experiments.json',{'schema':'stage1-CI-copied-configurations-v1','provenance':provenance(),'entries':rows,
        'configuration_count':len(rows),'independent_study_count':None,'exact_refits_counted_as_new_experiments':False,'limits':'scoped arms / blend cells; no pooled cross-protocol causal ranking'})
    machine={'schema':'stage1-evidence-compliance-v1','provenance':provenance(),'sources':source_records,'items':items,
             'full_product_acceptance':False,'all_closed':False,'all_pass':False,
             'snapshot_kind':'multi-source scoped reporting, NOT same-source runtime acceptance or legacy nine-item CLI compliance',
             'held_result':None,'historical_legacy_held_pair_claim_is_current_acceptance':False,
             'release_status':'ждёт permissions','release_retry_or_publication_performed':False,
             'modern_track_complete':'modern' in s and s['modern'].get('all_candidates_terminal') is True,
             'modern_selected_research_candidate':s.get('modern',{}).get('selected_research_candidate')}
    write_json(out/'artifacts/compliance.json',machine)
    replacements={'PROVENANCE':f"Сборка: [CI{provenance()['run_id']}]({provenance()['run_url']}), report-source `{provenance()['sha']}`. "
        'Это SHA **редакционной сборки**, не единый заново квалифицированный model/runtime SHA. У каждой таблицы свой исходный CI scope.',
        'DATA':data_markdown(s),'FINALQUALITY':final_quality(s),'CURVE':curve_markdown(s),'EXPERIMENTS':catalog_markdown(rows,s),
        'MODERN':modern_markdown(s),'SPEED':speed_markdown(s),'COMPLIANCE':requirements,
        'SOURCES':'\n'.join('- '+evidence_link(k,s)+f"; SHA256 `{record['sha256']}`" for k,record in source_records.items())}
    text=(ROOT/'docs/templates/stage1-technical-report.md.in').read_text(encoding='utf-8')
    for key,value in replacements.items():text=text.replace('@'+key+'@',value)
    if re.search(r'@[A-Z_]+@',text):raise ValueError('unresolved report insertion')
    report=out/'docs/reports/stage1-technical-report.md';report.write_text(text,encoding='utf-8')
    # README/STATUS share this one generated compliance snapshot. They never
    # substitute old held/pair figures for a current span-quality acceptance.
    val=s['final_val'];a,b=ci_from(val['uncertainty']['primary_document_source_components']['arms']['final_frozen'])
    summary=(f"Финальный V6 (reused VAL, не held): SpanF1 **{ci_fmt(val['VAL']['span_level']['f1'],a)}**, "
        f"tokenFPR **{ci_fmt(val['VAL']['token_level']['fpr'],b)}**. **Обе цели .50/.40 FAIL**. "
        f"[CI{val['provenance']['run_id']}]({val['provenance']['run_url']}), source `{val['provenance']['sha']}`. "
        'V6 закрыт; research stack не продвинут в runtime. Held не открыт; отдельная явная команда обязательна.')
    scope='Stage1 snapshot от 06.12.2026 дополнен отдельным post-stage1 V7 addendum за 07–14.12.2026; он не описывает весь текущий HEAD как V6. '
    scope+='[Текущий research ledger](docs/reports/current-research-ledger.md) разделяет протоколы и фиксирует остановку после WAVE8; новых исследований не разрешает.'
    status='# SpanVer · подтверждённое состояние этапа 1\n\n'+replacements['PROVENANCE']+'\n\n'+scope+'\n\n'+summary+'\n\n'+modern_summary(s)+'\n\n'+requirements+'\n\nПолный [технический отчёт](docs/reports/stage1-technical-report.md) и [machine snapshot](artifacts/compliance.json).\n'
    # Matrix links above are relative to docs/reports. Convert for root STATUS.
    status=status.replace('](../../data/','](data/').replace('](../protocol/','](docs/protocol/').replace('](../releases/','](docs/releases/')
    for path in source_paths().values():
        if path.startswith('docs/reports/'):
            rel=Path(path).relative_to('docs/reports').as_posix()
            status=status.replace(']('+rel+')',']('+path+')')
    (out/'STATUS.md').write_text(status,encoding='utf-8')
    readme=(ROOT/'docs/templates/stage1-readme.md.in').read_text(encoding='utf-8').replace('@SUMMARY@',summary).replace('@REPORT_CI@',replacements['PROVENANCE']).replace('@MODERN_SUMMARY@',modern_summary(s))
    (out/'README.md').write_text(readme,encoding='utf-8')
    generated={str(p.relative_to(out)):{'sha256':sha256(p),'bytes':p.stat().st_size} for p in out.rglob('*') if p.is_file()}
    write_json(evidence/'report-build.json',{'schema':'stage1-report-build-v1','provenance':provenance(),'source_files':source_records,
        'configuration_count':len(rows),'requirements_count':len(items),'all_pass':True,
        'numerical_recomputation_performed':False,'model_operations_performed':False,'VAL_or_held_payload_opened':False,
        'release_operations_performed':False,'public_files':generated})
    print('CI editorial generation complete; no corpus/model/evaluation/release operations',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',default='out/stage1-report');a=p.parse_args()
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT')!='1' or os.environ.get('GITHUB_REF')!='refs/heads/arena/a09b0669-smarty-chumkov'
            or os.environ.get('SPANVER_ACCEPTANCE')):raise ValueError('editorial aggregate generation through manual CI only')
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens();render(ROOT/a.out)


if __name__=='__main__':main()
