"""Read only aggregate evidence and create exact before / after scorecards. No product or data."""
from evidence65 import *
from html import escape
from html.parser import HTMLParser
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
import quality65 as q
HERE=Path(__file__).resolve()
PINS={'training':'d9b8e77dc0412b1049477f292fa10d52631c5403271ccbc1db30113341a04989','authored':'74b1351a28e6b0737f3869c3e90e1f61a51ae2c9c3c31dd86eb1df463517f4de',
      'history':'d66f3b98411fddcab978f32fb1ed0d244409ebdd01286166b1c01e5877c56974'}
ORDER=['D1','D2','D3','D4','D5','D6','D1.1','D1.IoU','M1','M2','M3','M4','M5','M6']
MAP={'coverage':'Покрытие','one':'Покрытие 1:1','iou':'Строгий IoU','tokens':'Токены','answers':'Ответы','audit':'Кандидаты'}
RULES={k:(level,op)for k,level,op in zip(ORDER,
    ['coverage','tokens','answers','tokens','answers','audit','one','iou','iou','tokens','answers','tokens','answers','audit'],
    ['F1']*3+['FPR']*3+['F1']*5+['FPR']*3,strict=True)}
LIMIT={**{k:Q(1,2)for k in ORDER[:3]+ORDER[6:8]},**{k:Q(2,5)for k in ORDER[3:6]},
       **dict(zip(ORDER[8:],map(Q,['11/20','29/50','13/20','7/20','3/10','1/5']),strict=True))}
def esc(t):return escape(str(t),quote=True)
def readrows(path):return list(csv.DictReader(path.read_text(encoding='utf-8-sig').splitlines()))
def divide(n,d):return Q(n,d)if d else Q(0)
def pack(name,h):
    p=O/'quality'/name
    proof=read(p/'proof.json',h)
    assert proof['name']==name and not proof['final_access']
    assert proof['script']==sha(D/'quality65.py')and proof['tools']==sha(D/'evidence65.py')
    files={k[:-4]:readrows(check(p/k,v))for k,v in proof['files'].items()}
    if name=='authored':files['exact']=readrows(check(p/'exact.csv',proof['proofs']['exact']))
    assert len(files.get('targets',()))==proof['comparisons']
    assert len(files.get('counts',()))==proof['levels']
    store={}
    for v in files.get('counts',[]):
        key=(v['method'],v['scope'],v['fold'],v['level'])
        assert key not in store
        t,f,n=map(int,(v['TP'],v['FP'],v['FN']))
        assert (v['TN']=='')==(v['level']in ('coverage','one','iou'))
        assert Q(v['precision'])==divide(t,t+f) and Q(v['recall'])==divide(t,t+n)
        assert Q(v['F1'])==divide(2*t,2*t+f+n)
        if v['TN']:assert Q(v['FPR'])==divide(f,f+int(v['TN']))
        else:assert not v['FPR']
        store[key]=v
    checks={}
    for r in files.get('targets',[]):
        key=(r['method'],r['scope'],r['fold'])
        k=r['rule']
        v=store[key+(r['level'],)]
        assert RULES[k]==(r['level'],r['measure'])and LIMIT[k]==Q(r['target'])
        assert all(v[s]==r[s]for s in ('TP','FP','FN','TN','source_sha256'))
        fpr=r['measure']=='FPR'
        t,f,n=map(int,(r['TP'],r['FP'],r['FN']))
        num,den=(f,f+int(r['TN'])) if fpr else (2*t,2*t+f+n)
        assert (num,den)==(int(r['numerator']),int(r['denominator']))
        obs=divide(num,den)
        assert obs==Q(r['value'])==Q(v[r['measure']])
        margin=(LIMIT[k]-obs)if fpr else(obs-LIMIT[k])
        assert margin==Q(r['margin']) and r['passed']==str(margin>=0)
        assert r['operator']==('<='if fpr else'>=')
        threshold=LIMIT[k]*den
        if fpr:assert int(r['excess_fp'])==max(0,f-threshold.numerator//threshold.denominator)
        else:assert int(r['missing_tp_fixed_denominator'])==max(0,-((-threshold.numerator)//(2*threshold.denominator))-t)
        assert key+(k,)not in checks
        checks[key+(k,)]=r
    intervals={}
    for i in files.get('intervals',[]):
        if i['units']!='component' or i['control']!='rule53':continue
        assert i['draws']=='20000'and i['seed']=='20261204'
        key=i['method'],i['scope'],i['metric']
        assert key not in intervals
        intervals[key]=i
    gates={(v['method'],v['scope'],v['fold']):v for v in files.get('gates',[])}
    return dict(proof=proof,counts=store,checks=checks,intervals=intervals,gates=gates,extra=files.get('exact',[]))
def pair(pack,chosen,scope,fold):
    result=[];base='rule53'
    for key in ORDER:
        level,measure=RULES[key]
        u=pack['checks'][base,scope,fold,key]
        v=pack['checks'][chosen,scope,fold,key]
        basevalue=Q(u['value']);value=Q(v['value'])
        interval=level+('_fpr'if measure=='FPR'else'')
        item=pack['intervals'].get((chosen,scope,interval))if fold=='micro'else None
        if item:assert Q(item['delta'])==value-basevalue and Q(item['point'])==value
        if fold=='micro' and scope.endswith('.T'):assert item
        label=pack['counts'][chosen,scope,fold,level]
        def seq(p):return tuple(p[k]for k in ('TP','FP','FN','TN'))
        rr=dict(scope=scope,fold=fold,method=chosen,rule=key,level=level,measure=measure,op=v['operator'],target=v['target'],
          base_TP=u['TP'],base_FP=u['FP'],base_FN=u['FN'],base_TN=u['TN'],control=base,value_before=u['value'],
          TP=v['TP'],FP=v['FP'],FN=v['FN'],TN=v['TN'],precision=label['precision'],recall=label['recall'],
          numerator=v['numerator'],denominator=v['denominator'],value=v['value'],delta=str(value-basevalue),margin=v['margin'],
          passed=v['passed'],need_tp_fixed=v['missing_tp_fixed_denominator'],excess_fp=v['excess_fp'],
          **{k:(item[k]if item else '')for k in ('lo','hi','delta_lo','delta_hi','n','draws')},
          source=v['source_sha256'],source_before=u['source_sha256'])
        if level in ('tokens','answers','audit'):
            assert int(v['TP'])+int(v['FN'])==int(u['TP'])+int(u['FN'])
            assert int(v['FP'])+int(v['TN'])==int(u['FP'])+int(u['TN'])
        else:assert int(v['TP'])+int(v['FN'])==int(u['TP'])+int(u['FN'])
        result.append(rr)
    g=pack['gates'][chosen,scope,fold]
    for flag,keys in [('pass_D',ORDER[:6]),('pass_M1_M6',ORDER[8:])]:
        assert g[flag]==str(all(r['passed']=='True'for r in result if r['rule']in keys))
    return result
STYLE="""
:root{color-scheme:light;--ink:#152f37;--muted:#4d6670;--line:#cddbd8;--green:#07665a;--pale:#e9f5ef;--rust:#923616;--amber:#fff0df;--slate:#e7eef1}
*{box-sizing:border-box}
body{margin:0;background:#f4f6f3;color:var(--ink);font:16px/1.53 system-ui,'Segoe UI',sans-serif}
header,main,footer{width:min(calc(100% - 2.5rem),1390px);margin:auto}
header{padding:2.5rem 0 .25rem}
h1,h2,h3,p{margin:0 0 .85rem} h1{font-size:clamp(2rem,4vw,3.25rem);line-height:1.16;letter-spacing:-.03em;max-width:32ch}
h2{font-size:1.35rem;line-height:1.35}h3{font-size:1.05rem}
p{max-width:90ch} a{color:#005a67;text-underline-offset:.18em;text-decoration-thickness:1px}
code{overflow-wrap:anywhere;font-size:.92em} .kicker{font-size:.76rem;letter-spacing:.12em;font-weight:700;color:var(--green)}
nav{display:flex;gap:.6rem 1.25rem;flex-wrap:wrap;padding:1rem 0 1.2rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(224px,1fr));gap:.85rem;margin:.55rem 0 1rem}
.grid>div,article,footer{background:white;padding:1.15rem;border:1px solid var(--line);border-radius:.8rem}
.grid>div b{display:block;font-size:1.7rem}.grid>div span,small,.note{color:var(--muted)}
article{margin:1rem 0;scroll-margin-top:.5rem} footer{margin-bottom:2rem}
.warn{border-left:.32rem solid #af5728;background:var(--amber);padding:.75rem .95rem;margin-bottom:1rem;max-width:100%}
details{margin:.7rem 0;border:1px solid var(--line);border-radius:.6rem;background:white}
summary{cursor:pointer;padding:.85rem 1rem;font-weight:650}
summary:hover{background:#eef4f2}summary:focus-visible,a:focus-visible,.scroller:focus-visible{outline:3px solid #925a11;outline-offset:2px}
details[open]>summary{border-bottom:1px solid var(--line)}details>.body{padding:.9rem}
p.note{font-size:.91rem}
.scroller{overflow:auto;max-width:100%;margin:.4rem 0 .9rem;}
table{width:100%;border-spacing:0;border-collapse:separate;line-height:1.4;text-align:right;font-variant-numeric:tabular-nums;font-size:.9rem}
td,th{border-bottom:1px solid #d9e1df;padding:.6rem .55rem;white-space:nowrap;background:white}
th{text-align:left}thead th{background:#eff4f1;color:#38535d;font-size:.81rem;text-align:right;vertical-align:bottom}
th:first-child,td:first-child{position:sticky;left:0;text-align:left;z-index:1}
tbody tr:hover>*{background:#f4f9f6}.group>th{background:#e6efec;letter-spacing:.02em;font-size:.83rem;padding:.44rem .55rem}
td small{display:block;font-size:.78rem}td.big{font-weight:680}td.yes{background:var(--pale);color:var(--green)}td.no{background:var(--amber);color:var(--rust)}
.tag{font-weight:650;display:inline-block;font-size:.73rem;border-radius:.28rem;margin-left:.4rem;vertical-align:.09rem;padding:.1rem .42rem;background:var(--slate)}
.mono{font-family:Consolas,monospace;font-size:.88rem}
small.hash{word-break:break-all;display:block}details.small>summary{font-size:.93rem}
@media(max-width:650px){header,main,footer{width:calc(100% - 1.1rem)}article,footer,details>.body{padding:.72rem}table{font-size:.82rem}th:first-child{position:initial}header{padding-top:1rem}}
@media print{body{background:white}header,main,footer{width:100%}header{padding-top:.5em}
details{break-before:auto}details .body{display:block}table{font-size:8.5pt}.scroller{overflow:visible}
article{border:0;padding:0}tr{break-inside:avoid}nav{display:none}button{display:none}td,th{padding:.2rem}h2,h3,summary{break-after:avoid}
th:first-child,td:first-child{position:static}@page{size:A4 landscape;margin:10mm}}
"""
def exact(x):return esc(x)if str(x)else '—'
def side(x):return ('+'if Q(x)>0 else'')+esc(x).replace('-','−')
def numeric(x):
    return f'{float(Q(x)):.6f}'.replace('.',',')
def interval(v,lo='lo',hi='hi'):
    if not v.get(lo):return '—'
    a,b=Decimal(v[lo]),Decimal(v[hi])
    # Outward rounding is for display of uncertainty only, never for decisions.
    left=str(a.quantize(Decimal('.0001'),rounding=ROUND_FLOOR))
    right=str(b.quantize(Decimal('.0001'),rounding=ROUND_CEILING))
    return ('<span title="'+esc(v[lo]+' … '+v[hi])+'">['+left+' … '+right+']</span>').replace(']',' ]').replace('−','-')
def matrix(v,prefix=''):
    return ' / '.join(exact(v[prefix+k])for k in ('TP','FP','FN','TN'))
def wrap(head,body):
    return '<div class="scroller" role="region" aria-label="Прокручиваемая таблица" tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+x+'</th>'for x in head)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div>'
def section(label,content,opened=False):
    return '<details'+(' open'if opened else'')+'><summary>'+label+'</summary><div class="body">'+content+'</div></details>'
def deficit(r):
    if r['passed']=='True':return 'да'
    return ('нет · убрать '+r['excess_fp']+' FP' if r['measure']=='FPR' else 'нет · ещё '+r['need_tp_fixed']+' TP')
def table_view(rows):
    hdr=['Показатель','Порог','Было','Стало','TP / FP / FN / TN','Сдвиг','Запас','Пройдено']
    body=[]
    assert len(rows)==14
    for i,r in enumerate(rows):
        if i in (0,6,8):
            group={0:'Шесть основных порогов на этой выборке',6:'Другие определения совпадения',8:'Более строгие пороги протокола'}[i]
            body.append('<tr class="group"><th colspan="8">'+group+'</th></tr>')
        k=r['rule']
        left=k+' · '+MAP[r['level']]+' · '+r['measure']
        op='≤' if r['op']=='<='else '≥'
        color='yes'if r['passed']=='True'else'no'
        body.append('<tr><th scope="row">'+left+'</th><td>'+op+' '+r['target']+'</td><td>'+r['value_before']+'</td><td class="big '+color+'">'+r['value']+'</td><td class="mono">'+matrix(r)+'</td><td>'+side(r['delta'])+'</td><td>'+side(r['margin'])+'</td><td class="'+color+'">'+deficit(r)+'</td></tr>')
    return wrap(hdr,body)
def matrix_view(rows):
    b=[]
    for r in (rows[i]for i in (0,6,7,1,2,5)):
        b.append('<tr><th scope="row">'+MAP[r['level']]+'</th><td class="mono">'+matrix(r,'base_')+'</td><td class="mono">'+matrix(r)+'</td><td>'+r['precision']+'</td><td>'+r['recall']+'</td></tr>')
    return wrap(['Единица','Исходный rule53 · TP / FP / FN / TN','После доработки','Точность после','Полнота после'],b)
def range_view(rows):
    b=[]
    for r in rows[:8]:
        b.append('<tr><th scope="row">'+MAP[r['level']]+' · '+r['measure']+'</th><td>'+r['value']+'</td><td>'+interval(r)+'</td><td>'+side(r['delta'])+'</td><td>'+interval(r,'delta_lo','delta_hi')+'</td></tr>')
    return wrap(['Показатель','Значение','95 % интервал','Разность','95 % парный интервал'],b)
def gatelabel(g):
    return ('ошибки '+g['failed_D'] if g['failed_D']else'6/6 основных')+' · '+('не пройдены '+g['failed_M'] if g['failed_M']else'6/6 протокола')
def comparison(data,chosen,scope,cache):
    parts=[]
    for idx in (['micro'] if scope=='val' else ['micro','0','1','2','3','4']):
        rows=pair(data,chosen,scope,idx)
        cache.extend(rows)
        g=data['gates'][chosen,scope,idx]
        title=('Все пары'if idx=='micro'else'Фолд '+idx)+' · '+g['pairs']+' пар · '+gatelabel(g)
        intro='<p class="note">Эталонов '+g['gold']+', прогнозов '+g['predictions']+', выдач вне списка кандидатов '+g['outside']+'. Верных типов среди строгих совпадений '+(g['type_correct'] or '0')+'/'+g['strict_tp']+'.</p>'
        info=intro+table_view(rows)+section('Обе матрицы, точность и полнота',matrix_view(rows))
        if rows[0]['lo']:
            info+=section('Разброс по документам и разница с исходным rule53',range_view(rows)+'<p class="note">Повторная выборка по '+esc(rows[0]['n'])+' группам документов, 20 000 повторов. Для удобства границы интервалов раздвинуты до четырёх знаков. Полная запись в CSV и подсказках. Отбор по этим интервалам не проводился.</p>')
        parts.append(section(title,info,idx=='micro'))
    return ''.join(parts)
def previous(hist):
    name,role='53/rule53','old-evaluation-aggregate'
    old=[]
    for level in MAP:
        r=hist['counts'][name,role,'micro',level]
        old.append('<tr><th scope="row">'+MAP[level]+'</th><td class="mono">'+matrix(r)+'</td>'+''.join('<td>'+exact(r[k])+'</td>'for k in ('precision','recall','F1','FPR'))+'</tr>')
    a=wrap(['Уровень','Старая версия · TP / FP / FN / TN','Точность','Полнота','F1','FPR'],old)
    return section('Историческая выборка, только опубликованный итог прежней поставки',
      '<p>Старый ZIP 0.2.3 и внешнее правило. Покрытию не хватало 5 TP, токенам 99 TP при фиксированных знаменателях. Следующие числа получены из архивных сводок. Они не относятся к текущей программе.</p>'+a+
      '<p class="note">На 351 паре с 248 эталонами проводились многочисленные оценки. В доступной истории 21 запись из 20 источников. Это не число независимых экспериментов. Новый расчёт по закрытым данным отсутствует.</p>')
def exercise(dat):
    b=[]
    for g in dat['extra']:
        m=g['method']
        v=dat['counts'][m,g['scope'],'micro','iou']
        b.append('<tr><th scope="row">'+esc(m)+'</th><td>'+g['usable']+'</td><td>'+g['clean_exact']+'/'+g['clean']+'</td><td>'+g['positive_exact']+'/'+g['errors']+'</td><td>'+g['both_exact']+'/'+g['usable']+'</td><td>'+matrix(v)+'</td><td>'+v['F1']+'</td></tr>')
    return section('Собственные задания, которые уже использовались в разработке',
        '<p>Две разные серии по 523 и 84 размеченных пары. Столбцы совпадений требуют точных границ и типа, рядом приведён строгий IoU. Строки без эталона не получают зачёт за пустой ответ. Исходный тест M7 проверяется отдельно.</p>'+
        wrap(['Метод','Пар','Чистые','С ошибкой','Всего точно','IoU · TP / FP / FN / TN','IoU F1'],b))
def links(mode):
    def a(url,title):return '<a href="'+esc(url)+'">'+title+'</a>'
    items=[('pairs.csv','Точные сравнения'),('../training/counts.csv','Матрицы фолдов'),('../training/intervals.csv','Все интервалы'),
       ('../history/counts.csv','Прежние оценки'),('../authored/exact.csv','Авторские упражнения'),
       ('../../training/weights.csv','Веса'),('../../../wave63/REQUIREMENTS.md','Формулировки ТЗ'),('../../../../work/w65/tables/vessel.html','Все методы')]
    if mode=='public'and (O/'quality/public/counts.csv').is_file():items.insert(1,('../public/counts.csv','Открытая проверка'))
    return '<nav>'+' '.join(a(k,t)for k,t in items)+'</nav>'
class CheckHTML(HTMLParser):
    def __init__(self,base):
        super().__init__();self.base=base;self.stack=[];self.references=0;self.keys=set();self.cell=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        assert tag not in ('script','img','form','iframe','embed','object','base','link','video','audio')
        if 'id'in attrs:
            assert attrs['id']not in self.keys
            self.keys.add(attrs['id'])
        assert not any(key.startswith('on')for key in attrs)
        if tag=='a':
            link=attrs['href']
            assert not any(x in link for x in (':','\\','?','#'))
            p=(self.base/link).resolve()
            assert F in p.parents and p.is_file(),link
            self.references+=1
        if tag=='td':self.cell+=1
        if tag not in ('br','meta','hr'):self.stack.append(tag)
    def handle_endtag(self,tag):assert self.stack.pop()==tag
def render(data,mode,folder):
    t=data['training'];pub=data.get('public')
    primary=q.METHOD;chosen=q.NESTED
    out=[]
    def total(m):return sum(t['gates'][m,s+'.T',str(i)]['pass_D']=='True' for s in ('v7','gkf') for i in range(5))
    assert (total('rule53'),total(primary),total(chosen))==(5,10,9)
    has=pub and (primary,'val','micro')in pub['gates'] and ('rule53','val','micro')in pub['gates']
    top='<header><p class="kicker">ПРОЕКТ 117812　 /　 ОТКРЫТАЯ ПРОВЕРКА　 /　 65</p><h1>Доработка rule53 и пороги договора</h1>'
    top+='<p>В обеих разбивках 551 пара, 213 эталонных фрагментов и 533 группы документов. В каждой оценке одна пара попадает в проверку один раз. Суммировать разбивки нельзя.</p>'
    top+='<div class="grid"><div><span>Исходное правило</span><b>5 из 10</b>фолдов прошли 6 порогов</div><div><span>Общая настройка</span><b>10 из 10</b>фолдов прошли 6 порогов</div><div><span>Вложенная настройка</span><b>9 из 10</b>фолдов прошли 6 порогов</div><div><span>Отложенные 351</span><b>Нет проверки</b>договор не подтверждён</div></div>'
    top+='<p class="warn"><b>Статус разработки.</b> Пороговые решения по точным дробям. Общая настройка подбиралась по двум C. Роль T использует те же открытые 551 пары в другом назначении. Вложенная проверка изолирует лишь последний выбор внутри ранее выбранного семейства.</p>'+links(mode)+'</header>'
    body=[]
    if has:
        body.append('<article><h2>Отдельная открытая проверка на 150 парах</h2><p>Эта часть использовалась ранее. Один согласованный запуск закреплённой версии и исходного rule53 с теми же полными весами. Результат не является независимым подтверждением.</p>'+comparison(pub,primary,'val',out)+'</article>')
    else:
        body.append('<article><h2>Отдельная проверка на 150 открытых парах</h2><p>В этой ведомости нет разрешённого результата для полной пары программ. Ранее полученные значения других версий сюда не перенесены.</p></article>')
    body.append('<article><h2>Как читать числа</h2><p>«Было» обозначает исходный алгоритм с переобученными весами того же фолда. «Стало» соответствует доработке. Сдвиг равен разности нового и старого значения. Для FPR улучшение даёт отрицательный сдвиг. Положительный запас всегда означает прохождение порога.</p><p>Недобор TP выражен при прежнем знаменателе. У покрытия он зависит и от того, скольким прогнозам не нашлось эталона. Прочерк означает, что TN не определён.</p>')
    body.append(section('Определения и правила сопоставления','<p>Координаты Unicode включают оба конца. Покрытие требует, чтобы хотя бы один прогноз пересекал не меньше половины длины эталона. Один прогноз может покрыть несколько эталонов. Лишний прогноз не покрывает ни одного. В варианте 1 к 1 на каждом шаге остаются свободные эталоны. В строгом варианте делим пересечение на объединение, порог также 1/2.</p><p>Токеном служит непробельная последовательность. Достаточно попадания одного из концов в интервал. Для ответа учитывается непустота выделения. Для FPR фрагментов используются только фиксированные кандидаты. Приведено число выдач вне этого списка.</p><p>Точность = TP/(TP+FP), полнота = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), FPR = FP/(FP+TN). При заданных величинах и нулевом знаменателе проект возвращает ноль. Сначала суммируются целые счётчики. Цель D соответствует выбранному чтению с. 12, п. 4.1, характеристики 5–6. M1–M6 заданы отдельно протоколом.</p>')+'</article>')
    for scope in ('v7.T','gkf.T','v7.C','gkf.C'):
        first=comparison(t,primary,scope,out)
        nested=comparison(t,chosen,scope,out)
        is_t=scope.endswith('.T')
        summary=('Оценка по фолдам' if is_t else 'Данные настройки')+' · '+scope
        info=first+section('Вложенный выбор только последнего шага',nested)
        body.append('<article>'+('<h2>'+summary+'</h2>'+info if is_t else section(summary,info))+'</article>')
    body.append('<article><h2>Контекст и ограничения</h2>'+exercise(data['authored'])+previous(data['history'])+'</article>')
    footer='<footer><p>Алгоритм <code>rule53-vessel-2</code>. Архивы и EXE проверяются отдельными квитанциями. Отображение сводок не запускает программу, не вычисляет новые прогнозы и не обращается в сеть.</p>'
    for name,report in data.items():
        footer+='<small class="hash">'+esc(name)+'　SHA-256　'+sha(O/'quality'/name/'proof.json')+'</small>'
    footer+='</footer>'
    html='<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>Проверка rule53 · этап 65</title><style>'+STYLE+'</style></head><body>'+top+'<main>'+''.join(body)+'</main>'+footer+'</body></html>'
    assert len(out)==672+(14 if has else 0)
    return html,out
def build(mode,key=None):
    validate()
    check(D/'scorecard/plan.md','b8e75e6f40a15b2bb4bdc28e215b4e4ad145e8f91930339bebB78b4fbe679beb'.lower())
    assert mode in ('training','public') and bool(key)==(mode=='public')
    pins=dict(PINS)
    if key:pins['public']=key
    data={name:pack(name,pin)for name,pin in pins.items()}
    folder=O/'quality'/('final-view'if key else'train-view')
    page,blocks=render(data,mode,folder)
    pairs=save(folder/'pairs.csv',table(blocks))
    parser=CheckHTML(folder);parser.feed(page);parser.close()
    assert not parser.stack and parser.references>=8 and parser.cell>4000
    assert page.count('<details')==page.count('</details>') and 'undefined'not in page and 'http:'not in page
    chart=save(folder/'index.html',page.encode())
    result=dict(inputs=pins,script=sha(HERE),plan=sha(D/'scorecard/plan.md'),rows=len(blocks),links=parser.references,
        cells=parser.cell,html=chart,csv=pairs,fresh_measurement=False,acceptance=False)
    print('Checked',mode,len(blocks),chart,save(folder/'proof.json',encoded(result)+b'\n'))
if __name__=='__main__':build(*sys.argv[1:])
