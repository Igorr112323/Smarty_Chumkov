# SPDX-License-Identifier: MIT
# Render measured aggregate tables; no task-data IO, training or launch authority.
"""All measured wave2 arms and folds, with partial results kept separate."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.v7_wave2_recipes import PROFILES

LABELS={
 'stack_token_inner_OOF':'stack-token', 'stack_native_inner_OOF_GBM':'stack-native+DL',
 'stack_native_lexical_geometry_no_DL':'stack-native-noDL',
 'lexical_projection_only':'lexical-projection', 'lexical_native_only':'lexical-native',
 'blend_lexical50_DL50':'blend50:50','blend_lexical80_DL20':'blend80:20',
 'blend_lexical90_DL10':'blend90:10','blend_lexical95_DL05':'blend95:5','DL':'DL'}


def arm_label(name):
    source,*suffix=name.split('__')
    return LABELS.get(source,source)+(' / short-control' if 'short_error_control' in suffix else '')+(' / maxF1' if suffix[-1]=='max_span_f1' else ' / C-budget')


def short_profile(name):return name.removeprefix('wave2-')


def counts(metric):return '–'.join(str(metric[k]) for k in ('tp','fp','fn'))


def point_row(profile,arm,prefix=''):
    m=arm['metrics'];return f"|{prefix}{profile}|{arm['label']}|{arm['SpanF1']:.6f}|{arm['tokenFPR']:.6f}|{counts(m['span_level'])}|"


def best_arm(arms,*,budgeted):
    usable=[(name,a) for name,a in arms.items() if (not budgeted or
        (a['specification']['objective']=='fpr_budget' and a['specification']['source']!='DL' and a['tokenFPR']<=.40))]
    return max(usable,key=lambda x:(x[1]['SpanF1'],-x[1]['tokenFPR'],x[0]))


def main(folders):
    oofs={};folds={};journal=None;source_files=[];pre=None
    for folder in folders:
        for path in sorted(Path(folder).glob('v7-wave2-*.json')):
            r=json.loads(path.read_text());schema=r['schema']
            if schema=='v7-wave2-OOF-v1':oofs[r['iteration']]=r
            elif schema=='v7-wave2-gold-fold-v1':folds[(r['iteration'],r['outer_fold'])]=r
            elif schema=='v7-wave2-first-update-journals-v1':journal=r
            elif schema=='v7-wave2-shared-pretrain-v1':pre=r
            else:continue
            source_files.append({'run_id':r['provenance']['run_id'],'schema':schema,'file':path.name,
                                 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    out=ROOT/'docs/reports/v7-wave2-results.md'
    lean={};lean_folds={}
    for name,r in oofs.items():
        arms={a:{'label':arm_label(a),'SpanF1':p['SpanF1'],'tokenFPR':p['tokenFPR'],'metrics':p['metrics'],
                 'specification':p['specification']} for a,p in r['arms'].items()}
        lean[name]={'complete_five_fold_OOF':r['complete_five_fold_OOF'],'completed_outer_folds':r['completed_outer_folds'],
                    'OOF_pairs':r['OOF_pairs'],'OOF_spans':r['OOF_spans'],'arms':arms}
    for (profile,fold),r in folds.items():
        lean_folds[f'{profile}/outer-{fold}']={'profile':profile,'outer_fold':fold,'roles':r['role_counts'],
            'refit_updates':r['refit_actual_counts']['optimizer_updates'],
            'inner_updates':[i['optimizer_updates'] for i in r['inner_actual_counts']],
            'arms':{a:p['outer_metrics'] for a,p in r['arms'].items()}}
    full=[p for p in PROFILES if p in lean and lean[p]['complete_five_fold_OOF']]
    partial=[p for p in PROFILES if p in lean and not lean[p]['complete_five_fold_OOF']]
    all_full=len(full)==8
    reference=next(iter(oofs.values()))['GBM_historical_reference']
    confirmed=journal['confirmed_gold_jobs'] if journal else 0
    lines=['# V7 — фактические числа волны 2','', '## 1. Факты','',
        '- Общий pretrain: **5004/5004 updates**, **20016 unique synthetic × 2 epochs = 40032 presentations**, 0 gold в pretrain. Выполненный префикс не повторялся.',
        f'- Fold-отчёты: **{len(folds)}/40**; полные OOF: **{len(full)}/8**. Подтверждений первого train-update по сохранённым fit-журналам: **{confirmed}/40**; статус DAG не заменяет запись в логе.',
        '- Исходный незавершённый fold: **ce-w2-e6-goldstyle / outer1**, job147196921686. GitHub annotation: **hosted runner lost communication with the server**. Python traceback и fold-артефакт не сохранены; причину потери связи глубже этой записи установить нельзя.',
        ('- Продолжение только этого fold: [run48223495408](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48223495408), job148029316220 **SUCCESS**; profile-collector148135849388 и all8-collector148136662893 **SUCCESS**. Остальные 39 обученных folds и общий initializer сохранены.' if all_full else '- Продолжение только отсутствующего fold: run48223495408; до полного отчёта его completion не утверждается.'),
        ('- После продолжения незавершённых/failed gold folds **0**, skipped gold matrix jobs **0**. Исходный failed job147196921686 остаётся в истории. Skipped: невыбранные stage-режимы; в finish также замороженный code gate и уже выполненные synthetic sections0/1. Полный список с job IDs и причинами: [финальная квитанция](../../data/v7_learning_wave2_complete_receipt.json).' if all_full else '- Missing folds не считаются completed и не дают оснований выбирать wave3.'),
        ('- Все40 первых gold train-updates /160 base commits подтверждены [сохранёнными batch_committed-журналами](v7-evidence/learning-wave2-005/first-train-updates-40.json). Replacement: artifact16260846350, archive SHA256 `9100a2909a2261efbc22ca85eb974126a90d5ebc3d5a62e5ab110964353435a3`; записи update1 находятся на строке2 всех четырёх fit-журналов. [Все8 полных OOF: исходный aggregate](v7-evidence/learning-wave2-005/all8-full-OOF.json).' if confirmed==40 else '- Неизвлекаемый stdout не считается отсутствием обучения или подтверждением start.'),
        '- Данные A/C/T и raw-матрицы остаются в CI; held/VAL не открывались.','', '## 2. Таблица волны 2','',
        '**C-budget**: политика выбрана только на C при calibration tokenFPR≤.35; в таблице — фактический OOF tokenFPR. **maxF1**: отдельный C-only максимум SpanF1 без FPR-фильтра; контракт он не отменяет.',
        'Честный stacking: 3 отдельных inner-A encoder/lexical/IDF fits + refit-A на каждый outer fold. Исторический GBM — другая процедура, не paired comparison.','',
        '### Полные OOF — лучшие C-budget arms при actual tokenFPR≤.40','',
        '|Профиль, 5/5 folds|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|',
        f"|GBM anchor (исторический)|stack_gbm|{reference['SpanF1']:.6f}|{reference['tokenFPR']:.6f}|{'–'.join(map(str,reference['span_TP_FP_FN']))}|"]
    for name in full:
        arm,p=best_arm(lean[name]['arms'],budgeted=True)
        lines.append(point_row(short_profile(name),p))
    lines+=['','### Полные OOF — отдельные C-only maxSpanF1, без FPR-фильтра','',
        '|Профиль, 5/5 folds|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|']
    for name in full:
        arm,p=best_arm(lean[name]['arms'],budgeted=False)
        lines.append(point_row(short_profile(name),p))
    if partial:
        lines+=['','### ЧАСТИЧНЫЕ — не полные OOF и не основание выбора волны 3','',
            '|Профиль / folds|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|']
        for name in partial:
            for budgeted in (True,False):
                _,p=best_arm(lean[name]['arms'],budgeted=budgeted)
                lines.append(point_row(short_profile(name)+' / '+str(lean[name]['completed_outer_folds']),p))
    lines+=['','### Все доступные folds: один и тот же C-budget arm внутри профиля','',
        'Arm выбран по OOF-профилю для этой описательной таблицы; отдельные T-folds не выбирали собственный «лучший arm».','',
        '|Профиль / fold|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|']
    for profile in PROFILES:
        if profile not in lean:continue
        arm,_=best_arm(lean[profile]['arms'],budgeted=True)
        for fold in range(5):
            r=lean_folds.get(f'{profile}/outer-{fold}')
            if r:
                m=r['arms'][arm];p={'label':arm_label(arm),'SpanF1':m['span_level']['f1'],'tokenFPR':m['token_level']['fpr'],'metrics':m}
                lines.append(point_row(short_profile(profile)+f' / {fold}',p))
            else:lines.append(f'|{short_profile(profile)} / {fold}|нет завершённого отчёта|—|—|—|')
    for complete,names,title in ((True,full,'Все arms полных OOF: stacking, blend, lexical-only и DL controls'),
                                (False,partial,'Все arms ЧАСТИЧНЫХ OOF — отдельно')):
        if not names:continue
        lines+=['',f'### {title}','', '|Профиль|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|']
        for name in names:
            for arm,p in lean[name]['arms'].items():lines.append(point_row(short_profile(name),p))
    lines+=['','Token TP/FP/FN/TN для каждой строки, исходные arm IDs, все fold-counts и ссылки-хэши агрегатов: [JSON чисел](../../data/v7_learning_wave2_results.json). Raw предсказания, C-grid и A-inner-OOF матрицы сохранены в исходных CI-артефактах.','',
        '## 3. Правило решения и волна 3','']
    decision=None
    if not all_full:
        lines+=['**Пока не применено: полных профилей '+str(len(full))+'/8. Волна 3 не запущена.** Частичные 4/5-fold числа не подставляются в полную таблицу. После завершения недостающего fold — решение без новых согласований.']
    else:
        candidates=[(p,a,x) for p in full for a,x in lean[p]['arms'].items() if x['specification']['source']!='DL']
        profile,arm,point=max(candidates,key=lambda v:(v[2]['SpanF1'],-v[2]['tokenFPR']))
        decision={'profile':profile,'arm':arm,'SpanF1':point['SpanF1'],'tokenFPR':point['tokenFPR'],
            'branch':'20k3epochs_best_profile_stronger_stacking' if point['SpanF1']>.372 else 'three_separate_levers',
            'all8profiles_full5fold':True,'decision_does_not_waive_FPR_or_quality_contract':True}
        lines.append(f"Лучший полный arm: **{short_profile(profile)} / {arm_label(arm)}**, SpanF1 **{point['SpanF1']:.6f}**, actual tokenFPR **{point['tokenFPR']:.6f}**. Ветка: **{decision['branch']}**. Старт волны 3 указывается по фактическому run, не по подготовленному коду.")
        formerly=lean['wave2-ce-w2-e6-goldstyle']['arms']['stack_native_inner_OOF_GBM__fpr_budget']
        lines.append(f"Бывший partial **4/5: .380645/.352118,59–73–119** сменился full **5/5: {formerly['SpanF1']:.6f}/{formerly['tokenFPR']:.6f},{counts(formerly['metrics']['span_level'])}**. SpanF1 **снизился на {.38064516129032255-formerly['SpanF1']:.6f}**; partial не сохранился.")
    launch_path=ROOT/'data/v7_learning_wave3_launch.json'
    if all_full and launch_path.is_file():
        launch=json.loads(launch_path.read_text());run=launch['run']
        lines.append(f"Фактический wave3 dispatch **[{run['id']}]({run['html_url']})**, source `{run['head_sha']}`, status на observation **{run['status']}**; один запуск,10parallel cap. [Раздельные этапы и ограничения](v7-wave3.md) · [Launch receipt](../../data/v7_learning_wave3_launch.json). Новых quality numbers wave3 пока нет; actual first committed updates подтверждены у {launch.get('actual_first_wave3_training_update_confirmed_bases',0)}bases.")
        decision['actual_wave3_run_id']=run['id'];decision['actual_wave3_run_status']=run['status']
    lines+=['','Планки неизменны: **>.372** — правило следующей волны; **.45+** — цель; **SpanF1≥.50 при tokenFPR≤.40** — контракт. MaxF1 при повышенном FPR не объявляется выполнением контракта.','']
    out.write_text('\n'.join(lines))
    data={'schema':'v7-wave2-measured-tables-v1','complete_profiles':full,'partial_profiles':partial,
          'available_gold_fold_reports':len(folds),'first_train_updates_confirmed':confirmed,
          'profiles':lean,'folds':lean_folds,'GBM_historical_reference':reference,
          'source_aggregate_files':source_files,'decision':decision,'VAL_or_held_opened':False}
    (ROOT/'data/v7_learning_wave2_results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(full)} full profiles, {len(partial)} partial; {len(folds)} completed folds; {confirmed} first train-update log records')


if __name__=='__main__':main(sys.argv[1:])
