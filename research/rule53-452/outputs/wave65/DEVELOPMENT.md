# Как воспроизвести сверку

Офлайн, с контрольными суммами на F. Время в журналах — UTC. Имена каталогов и версии являются частью проверки. Не переносить численные результаты между окружениями.

## Пересчёт без обучения и открытия корпусов

Следующие команды для PowerShell 7.4 и новее используют только сохранённые доказательства. На этом компьютере нужны F:/Smarty_Chumkov_work и локальный CPython 3.12.14, штатный скрипт среды указывает на него. В режиме сверки нет обращений к GitHub, CI, Фонду или выборкам. Все промежуточные файлы созданы на F. Переменные сеанса устанавливаются только в текущем процессе.

~~~powershell
$ErrorActionPreference = 'Stop'
$base65 = 'F:\Smarty_Chumkov_work'
$session65 = Join-Path $base65 'work\w64\review\Session64.ps1'
if ((Get-FileHash -LiteralPath $session65).Hash -ne 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca') { throw 'Session SHA' }
. $session65
$env:WORK65 = Join-Path $base65 'work\w65'
$env:OUT65 = Join-Path $base65 'outputs\wave65'
Set-Location -LiteralPath (Join-Path $env:WORK65 'evidence')
if ((Get-FileHash -LiteralPath $py).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') { throw 'Runtime SHA' }
function Invoke-SpanEvidence65 {
    $program65 = 'import sys,runpy,os;sys.path.insert(0,os.getcwd());sys.argv=sys.argv[1:];runpy.run_path(os.path.abspath(sys.argv[0]),run_name="__main__")'
    & $py -I -B -S -X utf8 -u -c $program65 @args
    if ($LASTEXITCODE -ne 0) { throw "Evidence $LASTEXITCODE" }
}
Invoke-SpanEvidence65 ledger65.py
Invoke-SpanEvidence65 quality65.py history
Invoke-SpanEvidence65 quality65.py core
Invoke-SpanEvidence65 quality65.py training bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc
Invoke-SpanEvidence65 authorcounts65.py
Invoke-SpanEvidence65 scorecard65.py training
~~~

Проверенный вариант с дополнительным контролем SHA программ находится в VERIFY_TRAIN.ps1 (локальный архив), SHA-256 55cd8b912a3af4d280867884d782a77d0debd7ecd322ba2dc17a6c2d30ec7a91. Передавать весь набор команд, включая инициализацию переменных выше, в одном окне. При запуске готового файла достаточно команды `pwsh -NoProfile -NonInteractive -File F:\Smarty_Chumkov_work\outputs\wave65\VERIFY_TRAIN.ps1`. Программы независимо проверяют контрольные суммы входов, признают только побайтовое совпадение существующих итогов, не перезаписывают их. Файлы расчётов — обучение (локальный архив), история (локальный архив) и ядро до разбора смысла (локальный архив). В отдельных столбцах находятся показатели, сырые числители и знаменатели, точные дроби и запас с учётом направления неравенства.

## Что фактически запускалось для разработки

Далее журнал воспроизведения в рабочем окружении. После установки переменных перейти в $env:WORK65. Полученные каталоги регистрации, исходников и доказательств нужны для проверки соответствия. Инициализация этапов и измерения используют однократные имена и отметки времени. Повтор с занятым именем намеренно завершится отказом. Не удалять их и не править квитанции. На новой машине нужны те же данные открытого train, распакованная цепочка источников 61–65 и те же версии ПО. Текущая сборка не включает корпус. Нужны текущие открытые исходники и доверенные локальные артефакты предыдущих этапов. Произвольный клон GitHub не воспроизводит это окружение.

- Основа — [план](../../work/w65/plan.md), контролируемая копия (локальный архив), контроль происхождения (локальный архив). Документный состав, источники обучающих дополнений и 77 хешей по частям проверялись при каждом fit. Подготовка первоначального архива завершена ранее и не повторяется. Для обучения используется только заранее проверенный baseline85.zip.
- Эталонная среда Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, joblib 1.6.0, threadpoolctl 3.8.0. Ограничение численных библиотек до одного потока. Для сопоставления реальных выходов независимые процессы Python 3.10.11 и 3.12.14. Остальные интерпретаторы используются исключительно для дополнительных испытаний.
- После регистрации refit/start.json вызовы train65 и replay65 ниже сгруппированы по содержанию. Можно разделять списки фолдов между процессами с разными получателями. Порядок не меняет состав обучающих множеств или часть для контроля. Сохранены все веса (локальный архив), [объёмы](training/datasets.csv) и [подписи запусков](training/receipts.csv). Прежние номиналы из исторической поставки по этим материалам не восстанавливаются.

~~~powershell
Set-Location -LiteralPath $env:WORK65
$folds65 = @('v70','v71','v72','v73','v74','gkf0','gkf1','gkf2','gkf3','gkf4')
$keyFit65 = '16a69e0b97bd27a41aa9b4c9229fe68430f7c18d2b5161368c60d41cf9524aa6'
$keyReplay65 = 'e485732bd1be8190361c183917e3cfd73ede43442b75647338633f86d2569dfe'
& $py -B -u train65.py fit first $keyFit65 @folds65 full
& $py -B -u replay65.py replay $keyReplay65 @folds65
& $py -B -u replay65.py finish $keyReplay65
~~~

Сопоставление методов велось по независимым регистрациям каждого направления. 123 114 позиций включают контрольные сравнения и повторяющиеся параметры. Все пороги и варианты в plan.md каждого каталога относятся к своей серии. Точные имена программ и результаты попыток можно сверить по start.json. Отсутствующие или прерванные прогоны не заменяются успешными повторами без описания причины. Данные в разделах C и T не объединяются, один и тот же документ учитывается один раз в каждой оценке. Обе схемы используют один и тот же набор.

| Каталог опыта | Программа | Аргументы |
|---|---|---|
| fix, support | series65.py | fix a1, support a1 |
| bridge | more65b.py | bridge a2 |
| duo, width | head65.py | duo a1, width a1 |
| cue | scale65.py | cue a1 |
| style | stylish65.py | style a1 |
| focus | length65.py | focus a1 |
| pair, balance | joint65.py | pair a1, balance a1 |
| review, anchor | opinion65.py | review a1, anchor a1 |
| shift, shield | limits65.py | shift a1, shield a1 |
| accord | stance65.py | accord a1 |
| extend | segments65.py | extend a1 |
| vessel, назначено заранее | schedule65.py | vessel a1 |

Каждую пару аргументов в таблице передают отдельному вызову соответствующей программы через `& $py -B -u`. Промежуточные этапы подготовки весов — learn65.py fit a1, afit65.py a1, context65.py a1, fitcredit65.py a1, fitridge65.py a1. Для проверки уже зарегистрированного выбора можно воспроизвести только ранжирование ранее записанных таблиц при новом имени каталога, без доступа к исходным парам. Повторная проверка ранжирования не даёт права изменить уже зафиксированный выбор.

~~~powershell
& $py -B -u rollup65.py checkpoint06 fix/a1 support/a1 bridge/a2 duo/a1 width/a1 cue/a1 style/a1 focus/a1 pair/a1 balance/a1 review/a1 anchor/a1 shift/a1 shield/a1 accord/a1 extend/a1
& $py -B -u schedule65.py vessel a1
& $py -B -u update65.py vessel i9
& $py -B -u release65.py vessel i9a
~~~


## История интеграции, переноса, функциональных дополнений и независимой проверки

В следующем блоке указаны реальные идентификаторы и входные подписи. Проверяются уже созданные квитанции. Для совершенно нового запуска в новой чистой рабочей области потребуются подписи соответствующих регистраций и текущих входов. Скрипты запрещают перезапись готовой области и повтор испытания под тем же именем. Существующие квитанции сохранять.

~~~powershell
Set-Location -LiteralPath $env:WORK65
$box3 = 'ff6ae9a6b00831c62baa765a4be5f0dd8ae7482227323707080c5f75bfdee9ba'
$box4 = '0169fcfd9f52317ce76386af6e049a4008e69e3a68c5bde8c1105de743bb3f01'
$case65 = 'bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc'
$lock65 = 'ce773253981c87d69ac5f80f3ca856e79ec5413d4d6ba7652003398f9e4978ce'
Set-Location -LiteralPath .\deliveryaudit
& $py -B -I -S -X utf8 -u .\verify65.py --complete $case65 --lock $lock65
Set-Location -LiteralPath (Join-Path $env:WORK65 'tables')
& $py -B -I -S -X utf8 -u .\report65.py --series vessel/a1 --tag vessel --method rule53-vessel-2 --out vessel.html
Set-Location -LiteralPath $env:WORK65
& $py -B -u verifyupdate65.py demo i9 $box3 i9
& $py -B -u verifyrelease65b.py demo i9a $box4 i9a
& $py -B -u authorproof65b.py a1 i9 $box3 i9a $box4
& $py -B -u verifyrelease65b.py start vessel vsl1
$transfer65 = '190671432cc5990bd91c66087b55e609531ad887ae1b655aa31d082ebb326956'
& $py -B -u verifyrelease65b.py run vsl1 $transfer65 v70
& $py -B -u verifyrelease65b.py run vsl1 $transfer65 v71 v72 v73
& $py -B -u verifyrelease65b.py run vsl1 $transfer65 v74 gkf0 gkf1
& $py -B -u verifyrelease65b.py run vsl1 $transfer65 gkf2 gkf3 gkf4
& $py -B -u verifyrelease65b.py finish vsl1 $transfer65
~~~

Использованы [базовый план](../../work/w65/plan.md), [порядок окончания подбора](../../work/w65/corelock/plan.md), [правило применения](../../work/w65/vessel/plan.md), [авторская проверка](../../work/w65/authored/plan.md) с [уточнением пустых входов](../../work/w65/authored/empty/plan.md), [интеграция](../../work/w65/package/integrated/plan.md) и [исправление технического контроля](../../work/w65/signstage/plan.md). Встроенная обработка предварительно выбрана на обучающих фолдах. Независимая численная сверка формул использует те же агрегаты, без статуса независимого испытания на новом корпусе.

## Сборка Windows и контроль существующих EXE

Первая строка с inspect проверяет входы. Команда build дана для воспроизведения только в новой области. Проверку существующего комплекта выполняет команда check после инициализации среды и определения $native65. Термин «независимая сборка» означает два отдельных процесса с разными каталогами на одной машине.

~~~powershell
Set-Location -LiteralPath $env:WORK65
$w65 = $env:WORK65
. (Join-Path $w65 'native/SessionNative65.ps1')
$native65 = Join-Path $n65 'double65b.py'
$params65 = @('--expanded',(Join-Path $w65 'package/integrated/i9a/copy-1/expanded'),
    '--zip-sha','335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024',
    '--receipt-sha','87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11')
& $py10 -I -B -S -X utf8 -u $native65 inspect @params65
& $py10 -I -B -S -X utf8 -u $native65 build @params65 --tag vessel9 --admission d6c41fcc62a72d757577b11335653b7824cec0c8e7c63b72b1fbdd11d53ff31e
& $py10 -I -B -S -X utf8 -u $native65 check --tag vessel9 --complete-sha fd6b46105fdeef5650d2e025e61100702f21fea40a2d2627b14e8012f0c6bdaa
~~~

Исходные описания — [план Windows](../../work/w65/native/plan.md), квитанция (локальный архив), квитанция ZIP (локальный архив). Термин «подпись» в технических материалах относится к хешам и квитанциям. Они не являются квалифицированной электронной подписью или Authenticode.

## Ограничение повторов

Доступ к 351 отложенной паре запрещён. Подтверждение на открытых 150 парах после обучения, исходный M7 и контроль M8 выполняются только по отдельно зарегистрированному разрешению в [оговорённом порядке](../../work/w65/qualification/plan.md). Сторонний запуск без этого разрешения или повтор уже открытой фазы недопустим. Повтор расчётных таблиц по сохранённым агрегатам не требует доступа к входам. План испытаний проверяет технические показатели. Все действия по сдаче, подписанию, согласованию, публикации и CI остаются вне него.
