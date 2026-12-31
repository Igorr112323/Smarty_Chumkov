# Воспроизведение и контрольные суммы

Проект 117812, этап 66. Набор для локальной технической проверки на диске F. Для сборки 452 необходим также [второй журнал](ORDERED.md).

## Сверить записанное без обращения к данным

В каталоге отчёта можно проверить отдельно переносимые материалы и дополнительно рабочие подтверждения на F. Сценарий сверяет файлы с описью и заново считает показатели. Ничего не обучает, не отправляет и не запускает тестовую выборку.

```powershell
Set-Location -LiteralPath 'F:\Smarty_Chumkov_work\outputs\wave66'
.\VERIFY.ps1
.\VERIFY.ps1 -Local
```

Если отчёт перенесён без рабочего каталога, параметр -Local не применяется. Можно задать -Python с полным путём к Python 3.10 или новее. В команде проверки не запускаются код проекта, архивы или EXE.

## Условия воспроизведения эксперимента

Далее записаны команды конкретного опыта. Существующие папки подтверждений защищены от перезаписи. Выполнять повторное исследование следует только на изолированной подготовленной копии с разрешённым учебным реестром, тем же расположением, проверенными средами и чистыми каталогами новых результатов. Для промежуточных квитанций с датой брать SHA текущего воспроизведения. Изменение даты меняет хеши связанных записей. Команды с проверяемыми входами не предназначены для подмены ранее завершённой серии или повторного измерения ради выбора лучшего времени.

Рабочее пространство F:/Smarty_Chumkov_work. Расчёты выполняются без внешних служб и CI. Разрешение на прежнее подтверждение 150 пар и M7/M8 уже использовано. Их запуск и доступ к защищённой роли отсутствуют в командах. Перед каждым отдельным блоком исходный рабочий сеанс такой.

```powershell
. 'F:\Smarty_Chumkov_work\work\w66\Session66.ps1'
Set-Location -LiteralPath $w66
```

SHA-256 Session66.ps1 равен 0d0f0ed6f8201e1d2f296ed007a610b34c7aab475e05203ba5a8cd7a6129ddb5. Основная среда Python 3.12.14, вспомогательная сборочная 3.10.11. Сеанс связывает предшествующую основу, реестр, каталог весов, временные папки и ограничения потоков. В первой части контролируется соответствие ранее сохранённым техническим квитанциям. Журнал подготовки (локальный архив) и [происхождение исходного метода](../wave65/METHOD.md).

## Открытые признаки и фиксация выбора

Основные входы моделей извлечения признаков заморожены в judgment/plan.md. Локальные предварительные кэши, записи технической квалификации, origin, relation/registered.json, ordered/before.json и shipment/check1.json уже должны соответствовать своим SHA. Для повторной подготовки из более раннего состояния порядок извлечения и пересборки контрольного C следующий.

```powershell
& $py -B -u features66.py mini r01
& $py -B -u features66.py mnli r01
& $py -B -u rebase66.py C
```

После получения двух проверенных квитанций с признаками в каталоге outputs/wave66 зафиксированы обе серии C. Блок packO из второго журнала начинается после этапа orderstudy66 train.

```powershell
& $py -B -u "$w66/search66.py" register c0d9102d0a6a5b1e732a475f37a76b69f6ece4d8f3f55c8c9b0f4f4d23dd09cb c7fa506d96ae94824f837ff671ad8e0c443eb3a67e2d5b0a18ddc9b5b5a8b268 f98a8e96e90da2dd6d87f37b70b45af05315767f26b44dcff55d7e5ac5146433
& $py -B -u "$w66/search66.py" train 940924a4d66fca1a044b0bae189b25e0556e760ba328d936ecd5f92faf643f20
& $py -B -u "$w66/make66.py" folds 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 w1
& $py -B -u "$w66/relationaudit66.py" freeze bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 w1 9698f07f6192e78bedb423db216017537e9901d5d2030813a8afb5bbdfad4b40
& $py -B -u "$w66/relationaudit66.py" score a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d C f98a8e96e90da2dd6d87f37b70b45af05315767f26b44dcff55d7e5ac5146433 C
& $py -B -u "$w66/orderstudy66.py" train 520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559
```

Независимая проверка целочисленных матриц и собранных программ на C выполнялась отдельно.

```powershell
& $py -B -u "$w66/verifyfolds66.py" run a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d C 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559 3.10.11 r1
& $py -B -u "$w66/verifyfolds66.py" run a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d C 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559 3.12.14 r1
& $py -B -u "$w66/verifyfolds66.py" compare a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d C 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559 r1 569324af86e4e77e155a1b48f45f8d8878872dd717e4244bc66e8b562973e963 08c2aa22b0d33b78870a4a6051fe609778970ac083aa9fdd78224b968c170f44
& $py -I -S -B -X utf8 -u "$w66/report/grid66.py" c1 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d
```

## Внешние учебные фолды и полное обучение

Здесь T — часть открытого train. После фиксации решений допустимы проверка T, оценка калибровки внутри открытого train и формирование весов на полном ядре. Хеши учётных записей ниже.

```powershell
& $py -B -u "$w66/rebase66.py" T 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689
& $py -B -u "$w66/search66.py" frozen 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 8f8e43ae6699a8323f3ebf48b16503dfb40091dff723d90eb46b35903f20577b
& $py -B -u "$w66/relationaudit66.py" score a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d T 8f8e43ae6699a8323f3ebf48b16503dfb40091dff723d90eb46b35903f20577b b62811ada8645752f9725436f19e6c30fab1d31bda0351a65daefe2d4c26710c
& $py -B -u "$w66/orderstudy66.py" frozen ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978
& $py -I -S -B -X utf8 -u "$w66/report/ordered66.py" e1 ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3
& $py -B -u "$w66/verifyfolds66.py" run a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d T 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 3.10.11 r1
& $py -B -u "$w66/verifyfolds66.py" run a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d T 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 3.12.14 r1
& $py -B -u "$w66/verifyfolds66.py" compare a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d T 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 r1 e1c6b97e9710f09410b6a3ae50f0361bdbc6c51234101dd40c8ef3673ae49b6f b91ec88ae9416e9851dd7219ce500c0357e4c78745ee57838f628b02111e8c68
& $py -B -u "$w66/mix66.py" a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 b1
& $py -B -u "$w66/search66.py" full 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 b62811ada8645752f9725436f19e6c30fab1d31bda0351a65daefe2d4c26710c
& $py -B -u "$w66/make66.py" full 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 35d6d69ada74e05e493df66b640bdc6bdc490ac7f57899879dd889cf47c0e47c p1
```

## Подготовка EXE и проверка пакета

В отдельном процессе PowerShell после Session66.ps1. Хеш допуска инспектора для сборки ниже должен соответствовать действительному входу.

```powershell
$ns66=Join-Path $w66 'native/SessionNative66.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '098c480367c274e0de0aa98bdfef9dbcf6286a6397bf5c9cadd3f81a4dce326a'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 inspect --expanded (Join-Path $w66 "shipment/full/p1/1/expanded") --zip-sha c3da27ac227487d1dffd6bf1dcea37679cd813a120e816af48f949bb1a703059 --receipt-sha 57f4d3b9dd897c9b86c0b0f533f0f301d0880057b494ad86c7f372220cda8ff1
if ($LASTEXITCODE){throw "native inspect"};

$ns66=Join-Path $w66 'native/SessionNative66.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '098c480367c274e0de0aa98bdfef9dbcf6286a6397bf5c9cadd3f81a4dce326a'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 build --expanded (Join-Path $w66 "shipment/full/p1/1/expanded") --zip-sha c3da27ac227487d1dffd6bf1dcea37679cd813a120e816af48f949bb1a703059 --receipt-sha 57f4d3b9dd897c9b86c0b0f533f0f301d0880057b494ad86c7f372220cda8ff1 --tag main1 --admission a2ba12cfd57c98e1aeeadf87fe1707e07a55d6911e7bc178458d463507bb53a6
if ($LASTEXITCODE){throw "native build"};

$ns66=Join-Path $w66 'native/SessionNative66.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '098c480367c274e0de0aa98bdfef9dbcf6286a6397bf5c9cadd3f81a4dce326a'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 check --tag main1 --complete-sha aeb86b81874da4eb7c9a82e6f044de50df2ff09965b77e16bad2e1ede7032799
if ($LASTEXITCODE){throw "native check"};
```

В новом сеансе с Session66.ps1 для проверки происхождения и авторского теста применяются следующие команды.

```powershell
& $py -I -S -B -X utf8 -u "$w66/qa/approval66.py" a1 p1 d3d0071df5d0b8fd4229c25bcc6e5950f604614ad2ff133d8ae1556580359377 main1 aeb86b81874da4eb7c9a82e6f044de50df2ff09965b77e16bad2e1ede7032799
& $py -B -u "$w66/authorcheck66.py" a1 bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 t1
```

## Проверки компонентов

Каждая команда в этом разделе выполняется отдельным процессом PowerShell с Session66.ps1. Код отказа сохраняется. В частности, не отключать механизм изоляции тестов Windows. Исходные проверки оболочки и дополнительные испытания CLI учитываются раздельно.

```powershell
Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\regression\r66.py" windows frozen bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 37307801fe8067ab2d4fac9ab8805d3d1fd626cf1e988346e56861f4dabddec4 release01
if ($LASTEXITCODE){throw "Error r66 $LASTEXITCODE"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\regression\r66.py" cli frozen bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 37307801fe8067ab2d4fac9ab8805d3d1fd626cf1e988346e56861f4dabddec4 release01
if ($LASTEXITCODE){throw "Error r66 $LASTEXITCODE"};

Set-Location -LiteralPath $w66
& $env:PY14 -I -S -B -X utf8 -u "$w66\regression\r66.py" posix frozen bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 37307801fe8067ab2d4fac9ab8805d3d1fd626cf1e988346e56861f4dabddec4 release01
if ($LASTEXITCODE){throw "Error r66 $LASTEXITCODE"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py10 -I -B -S -X utf8 -u "$w66\qa\features66.py" bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 f1
if ($LASTEXITCODE){throw "feature reference"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py -I -B -S -X utf8 -u "$w66\qa\features66.py" bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 f1
if ($LASTEXITCODE){throw "feature reference"};

if((Get-FileHash -LiteralPath "$w66\broad\SessionBroad66.ps1").Hash -ne "650772661d9d593211f21418c55cd1082478af1c79e116f539d56f1c869b9841"){throw "ABI"}
. "$w66\broad\SessionBroad66.ps1"
& $py -I -S -B -X utf8 -u (Join-Path $broadTools66 "run.py") --approval bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 --tag abi1
if ($LASTEXITCODE){throw "ABI checks failed"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\carry\carry66.py" cf62078c946ddf57d097fcebe67881e7cf2b5b5752d62c4a34a8be0926c477c9 bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 x1
if ($LASTEXITCODE){throw "Error carry66 $LASTEXITCODE"};
```

Строго локальные клиенты на 127.0.0.1:8765 при свободном порте. Для каждой команды используется отдельный процесс с Session66.ps1.

```powershell
if((Get-FileHash -LiteralPath "$w66\clients\c662\SessionClients662.ps1").Hash -ne "66798681441cc3409cff3494cdeb9050e117ca5129818ac687e8567373738db0"){throw "clients"}
. "$w66\clients\c662\SessionClients662.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/c662\run66.py" inspect --approval a1 --approval-sha bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};

if((Get-FileHash -LiteralPath "$w66\clients\c662\SessionClients662.ps1").Hash -ne "66798681441cc3409cff3494cdeb9050e117ca5129818ac687e8567373738db0"){throw "clients"}
. "$w66\clients\c662\SessionClients662.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/c662\run66.py" run --approval a1 --approval-sha bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 --tag cl1
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};

if((Get-FileHash -LiteralPath "$w66\clients\c662\SessionClients662.ps1").Hash -ne "66798681441cc3409cff3494cdeb9050e117ca5129818ac687e8567373738db0"){throw "clients"}
. "$w66\clients\c662\SessionClients662.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/c662\run66.py" check --tag cl1 --receipt-sha 0e781540927202e21398d21e7e62214bb78e74e6c6c4ccbacd15ae90f22d9ae1
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};
```

Время измеряется один раз отдельно от остальных вычислительных процессов проекта. Замеры из других исследований не переносятся.

```powershell
& $py -I -S -B -X utf8 -u "$w66/qa/time66.py" a1 bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 speed1
```

## Таблицы и независимая арифметика

Ниже только этапы восстановления сводных результатов из собственных квитанций, в чистой папке вывода соответствующего опыта.

```powershell
& $py -I -S -B -X utf8 -u "$w66/report/ledger66.py" y1 a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d b62811ada8645752f9725436f19e6c30fab1d31bda0351a65daefe2d4c26710c 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 9329feb63c6be33ba6284baf67c43c9c98dc37c29969e667233558d95c6e3fc0 026de01238d5309cf56577975fe6d08445fe4443346f205b39969706493bd1a9 r1
& $py -I -S -B -X utf8 -u "$w66/report/browse66.py" y1 5e4aed329d3846ad8883d824e5d28d52297ac7636f8b7e1ffed631894bed9404
& $py -I -S -B -X utf8 -u "$w66/report/viewordered66.py" e1 78195c549e86af31984f306cb1683d9ec4fdce3ebb18b95560c1e5b2ea377c70
& $py -I -S -B -X utf8 -u "$w66/report/engineering66.py" h1 bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 ok 49421c21e7eddcf69d8eff280b0574fc58a725639a3dbbe4d717fc6a6c892d6b e39381393537918f727069d1fcf7419f7f8ca565381aa49ec36bcd4a5698130a 9e9867a40d9a7de2e23cb9e46b0ef42595bbf47368f9e855120128215f924ed6 5f536f87a6d2bcf4898ee045d1cdccd53a37d62364296e4faace1181d72fbae2 1eccac14c739fd250f4263153d76d46afc4c0239f8ade3825414d05198d69826 120d0cdc71fdc813f11aa72d21d6b2f211c533ec8e1fb723e94988911b9f5b79 7e23af0f3b7ee1d2397b4bfbd9475fe18863696821f8a0dd1ea235d757c3b464 0e781540927202e21398d21e7e62214bb78e74e6c6c4ccbacd15ae90f22d9ae1 d63dfcee4993b106a66e3bb1dc1e955a49852ba89e1a66737a060e1dd0a89671 248dbd52b3d6a7ae6098ec0aca1c4e29862cdbbb3fa605ed70d5ee7b593c8e9d cc2ba73f85c3b27ca0f79e588adbad67f608da5c30099e10bb13f68cbe047faa
```



```powershell
& $env:NODE63 "$w66/report/viewtest66.cjs" y1 0d6761f4648444d2fff5bb5da679bbb561e2561a4ddfcde2d34b0e14bfa08c56
& $env:NODE63 "$w66/report/orderedtest66.cjs" e1 4ce36dd5d53eb0f27b8a4614cf6807b946105db456417856216ad4d0c8d03180
& $py -I -S -B -X utf8 "$o66/verify.py" numbers
```

Эти два шага выполняются по готовым численным материалам обоих направлений. Второй шаг используется только для анализа коллизий сигнала на обучающей части. Подсчёт не входит в M8.

```powershell
& $py -I -S -B -X utf8 -u "$w66/report/overview66.py" write
& $py -B -u "$w66/bounds66.py" record
```

## Указатель материалов

Имена относительны к F:/Smarty_Chumkov_work. Время создания указывается в записях UTC.

| Ключ | Путь | SHA-256 |
|---|---|---|
| MINI | outputs/wave66/features-mini.json | c0d9102d0a6a5b1e732a475f37a76b69f6ece4d8f3f55c8c9b0f4f4d23dd09cb |
| Y | outputs/wave66/features-mnli.json | c7fa506d96ae94824f837ff671ad8e0c443eb3a67e2d5b0a18ddc9b5b5a8b268 |
| B0 | work/w66/relation/registered.json | bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c |
| ORD | work/w66/ordered/before.json | 520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d |
| REF | work/w66/reference/C/complete.json | f98a8e96e90da2dd6d87f37b70b45af05315767f26b44dcff55d7e5ac5146433 |
| BEGIN | work/w66/learn/begin.json | 940924a4d66fca1a044b0bae189b25e0556e760ba328d936ecd5f92faf643f20 |
| D | work/w66/learn/decision.json | 6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689 |
| W1 | work/w66/shipment/folds/w1/proof.json | 9698f07f6192e78bedb423db216017537e9901d5d2030813a8afb5bbdfad4b40 |
| R | work/w66/relation/freeze.json | a939cd7fec5c857b75480ded5f264d2a9e85c6c4477cbb7c70e5ea7e8b41341d |
| GC | work/w66/relation/counts/C/complete.json | 9bf35aeda9f3f115f30fcec885473ae9b4fdfbfa2235af242977e7bd55629559 |
| C10 | work/w66/execution/folds/C/r1/3.10.11/complete.json | 569324af86e4e77e155a1b48f45f8d8878872dd717e4244bc66e8b562973e963 |
| C12 | work/w66/execution/folds/C/r1/3.12.14/complete.json | 08c2aa22b0d33b78870a4a6051fe609778970ac083aa9fdd78224b968c170f44 |
| PC | work/w66/execution/folds/C/r1/proof.json | 9329feb63c6be33ba6284baf67c43c9c98dc37c29969e667233558d95c6e3fc0 |
| E | work/w66/ordered/decision.json | ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d |
| RT | work/w66/reference/T/complete.json | 8f8e43ae6699a8323f3ebf48b16503dfb40091dff723d90eb46b35903f20577b |
| L | work/w66/learn/complete.json | b62811ada8645752f9725436f19e6c30fab1d31bda0351a65daefe2d4c26710c |
| GT | work/w66/relation/counts/T/complete.json | 2cfb22aabdc0c12c40805ce4a1666fab8524807262d3fa1af29c00343da26978 |
| ET | work/w66/ordered/complete.json | d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 |
| F | work/w66/learn/full.json | 35d6d69ada74e05e493df66b640bdc6bdc490ac7f57899879dd889cf47c0e47c |
| PK | work/w66/shipment/full/p1/proof.json | d3d0071df5d0b8fd4229c25bcc6e5950f604614ad2ff133d8ae1556580359377 |
| ZIP | work/w66/shipment/full/p1/1/spanver-0.2.3+rule53.zip | c3da27ac227487d1dffd6bf1dcea37679cd813a120e816af48f949bb1a703059 |
| REC | work/w66/shipment/full/p1/1/receipt.json | 57f4d3b9dd897c9b86c0b0f533f0f301d0880057b494ad86c7f372220cda8ff1 |
| T10 | work/w66/execution/folds/T/r1/3.10.11/complete.json | e1c6b97e9710f09410b6a3ae50f0361bdbc6c51234101dd40c8ef3673ae49b6f |
| T12 | work/w66/execution/folds/T/r1/3.12.14/complete.json | b91ec88ae9416e9851dd7219ce500c0357e4c78745ee57838f628b02111e8c68 |
| PT | work/w66/execution/folds/T/r1/proof.json | 026de01238d5309cf56577975fe6d08445fe4443346f205b39969706493bd1a9 |
| N | work/w66/native/run-main1/complete.json | aeb86b81874da4eb7c9a82e6f044de50df2ff09965b77e16bad2e1ede7032799 |
| H | work/w66/qa/a1/input.json | bd9ca47deff52e05b8dd3ae830d40b511a9c99936e8181e51d36253f51936aa0 |
| AU | work/w66/execution/authorcheck/t1/complete.json | 49421c21e7eddcf69d8eff280b0574fc58a725639a3dbbe4d717fc6a6c892d6b |
| F10 | work/w66/qa/features/f1/3.10.11.json | e39381393537918f727069d1fcf7419f7f8ca565381aa49ec36bcd4a5698130a |
| F12 | work/w66/qa/features/f1/3.12.14.json | 9e9867a40d9a7de2e23cb9e46b0ef42595bbf47368f9e855120128215f924ed6 |
| ABI | work/w66/broad/run-abi1/complete.json | 5f536f87a6d2bcf4898ee045d1cdccd53a37d62364296e4faace1181d72fbae2 |
| WIN | work/w66/regression/windows-release01/complete.json | 1eccac14c739fd250f4263153d76d46afc4c0239f8ade3825414d05198d69826 |
| CLI | work/w66/regression/cli-release01/complete.json | 120d0cdc71fdc813f11aa72d21d6b2f211c533ec8e1fb723e94988911b9f5b79 |
| POS | work/w66/regression/posix-release01/complete.json | 7e23af0f3b7ee1d2397b4bfbd9475fe18863696821f8a0dd1ea235d757c3b464 |
| WEB | work/w66/clients/c662/run-cl1/complete.json | 0e781540927202e21398d21e7e62214bb78e74e6c6c4ccbacd15ae90f22d9ae1 |
| CARRY | work/w66/carry/x1/complete.json | d63dfcee4993b106a66e3bb1dc1e955a49852ba89e1a66737a060e1dd0a89671 |
| MIX | work/w66/mix/b1/complete.json | 248dbd52b3d6a7ae6098ec0aca1c4e29862cdbbb3fa605ed70d5ee7b593c8e9d |
| TIME | work/w66/qa/timing/speed1/complete.json | cc2ba73f85c3b27ca0f79e588adbad67f608da5c30099e10bb13f68cbe047faa |
| TAB | outputs/wave66/quality/y1/complete.json | 5e4aed329d3846ad8883d824e5d28d52297ac7636f8b7e1ffed631894bed9404 |
| ORDTAB | outputs/wave66/ordered/e1/complete.json | 78195c549e86af31984f306cb1683d9ec4fdce3ebb18b95560c1e5b2ea377c70 |
| GRID | outputs/wave66/selection/c1/complete.json | 5957ef6bfd875b0f60ea9f0ef56a8ee024383799df244dea72aa81800353a50b |
| VIEW | outputs/wave66/quality/y1/index.html | 0d6761f4648444d2fff5bb5da679bbb561e2561a4ddfcde2d34b0e14bfa08c56 |
| OVIEW | outputs/wave66/ordered/e1/index.html | 4ce36dd5d53eb0f27b8a4614cf6807b946105db456417856216ad4d0c8d03180 |
| ENG | outputs/wave66/engineering/h1/complete.json | 729aec5bc140ccd44ac32f6d40017875a2defc86a70821cc4bd5f5e80936da68 |
| OB | work/w66/ordered/shipping/before.json | a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 |
| OW | work/w66/shipment/folds/o1/proof.json | 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc |
| OC10 | work/w66/execution/ordered/C/r1/3.10.11/complete.json | ec9599a45c58c4dad90943e4451ec1829b46959634b4341281fb11ab17fc5b0c |
| OC12 | work/w66/execution/ordered/C/r1/3.12.14/complete.json | 24e04d5f215c4c6800ba5709b8dfdb8338edb9f39b9e15980b3b4a7bd375caf6 |
| OPC | work/w66/execution/ordered/C/r1/proof.json | 980c96ac0de4e7b1c4c543596ef1a386a31eacd804379b3c93840a6c54b943e5 |
| OT10 | work/w66/execution/ordered/T/r1/3.10.11/complete.json | 6ed136481eecd125cc58275c6abc97961c9166fb192bf8e9c6e21c9ba9cc0443 |
| OT12 | work/w66/execution/ordered/T/r1/3.12.14/complete.json | 0fa2628d4554def48aecef6e285360c302f8523321c2ee058e180989b1b05dc9 |
| OPT | work/w66/execution/ordered/T/r1/proof.json | 7ff9a59598bc69d477542f5e2ad5c61ee295fdf671e5aa8e8327f834a31c4e23 |
| OF | work/w66/ordered/full.json | 78fec99d4a298f10b52eac314510bd87b6585d2f4afe9d652318921e141693db |
| OPK | work/w66/shipment/full/p2/proof.json | cde5949236a323146f44c840248a821a59142996ebead1e4d04d54d6f20bc7fe |
| OZIP | work/w66/shipment/full/p2/1/spanver-0.2.3+rule53.zip | 7eca7a3be4c90d4029e9cd92a5ba42f7b376730da7da44bd1ff97627bd985d21 |
| OREC | work/w66/shipment/full/p2/1/receipt.json | 60decc38ba04c4620b4a8d22f78fd718aafccb2d225385ce636bc49948badf75 |
| ON | work/w66/native/run-ord1/complete.json | fba27977756316000176b214f02c5019b987ec060de6146b6d5ad9e9475a6aa2 |
| OH | work/w66/qa/a2/input.json | 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 |
| OAU | work/w66/execution/authorcheck/t2/complete.json | 17f443ff573c98376a0bbee45ab0ef4a4d2dea8504dea7e4f73928eb5696c6b9 |
| OWEB | work/w66/clients/order/run-cl2/complete.json | 720ca10b7943c8a136db58838709c20b165cf1cc5d8f559dd6ad0e47cbc9802c |
| OABI | work/w66/broad/run-abi2/complete.json | 85af3ca638b8251493f25f1c3cb6d8e5a6d13c446c374a547d85fa7e4cca99f0 |
| OF10 | work/w66/qa/features/f2/3.10.11.json | e7a3c8c9ce4e95475395a4450e2da5651353352072d5b725f59f9f5797141d9f |
| OF12 | work/w66/qa/features/f2/3.12.14.json | 569c2a6a64ffa7f34f5160fef0ec6d0bbbec70c88dadbbbcfd9d64e8d716c360 |
| OWIN | work/w66/regression/windows-release02/complete.json | 35bd28c82445bacfcc1c322b455cbb505a660e4968849a5d9cb8affe20326415 |
| OCLI | work/w66/regression/cli-release02/complete.json | 597ad207b3894e98cba7562b805c07178ec049e3f6c6f359c4db7c25a6032204 |
| OPOS | work/w66/regression/posix-release02/complete.json | adb3432f2fd37bc5786ff765f5aa839cbadb00b9bf41d96973a4c7a93addb0dd |
| OCARRY | work/w66/carry/x2/complete.json | 9c77b4524dec9fc2ec1cf58a19ad45d7481ca85fb4fa07318ae4d96b7726ef2b |
| OTIME | work/w66/qa/timing/speed2/complete.json | 411195ab6a2f6ccd7d74637971b970980d4eba46dfe7cffdc66f8300a3f53878 |
| OENG | outputs/wave66/engineering/h2/complete.json | d01a2108fa8e58969181af342442463285b9b88359b59582215e5dc749c5b670 |
| OMIX | work/w66/mix/b2/complete.json | 2279a37b8ff655258ff4dbd11856f6ae40207d672cc5ccd8a0eec38642dfefd5 |
| BLD | outputs/wave66/local/builds.csv | 4f9d608c2ada75dbb1a7590b32a135130e14df4a91f8769124c44c4b4b8637cd |
| MEM | outputs/wave66/local/members.csv | c84df14ed6c47724610fcf54f2ea10005a473a32e9169739d0bf95090169f5bd |
| MATRIX | outputs/wave66/METRICS.csv | 9121e92b8c5a309f86621ab5a132cbd16fdfe8a9b0b9bece6636cd110e6ecee0 |
| BOUND | outputs/wave66/mixtures/bounds1/complete.json | 0f4222bd004784ae1041e43d02a49c43552015d91e55a93023a4ec2fd83f21d5 |
| FREEZE | outputs/wave66/FREEZE.json | 2e74444c331ea211a5aaacaa285f70ce56847146a716385dd83da0b3890a10b4 |
| SUMMARY | outputs/wave66/FOLDS.md | 1f408f052b8473e3001c34222a08c387fc1598630f3842cf1646a7e99d0753ca |
