# Проверка rule53-ordered-452

Дополнение к [журналу основного опыта](COMMANDS.md). Действуют те же ограничения на пути, неизменность данных, новые папки, отдельный сеанс и запрет повторов для выбора результата. Нужны подтверждённая основа, регистрация решений C, те же две схемы, а для сборки на полном ядре уже зафиксированное полное обучение и архив p1.



```powershell
. 'F:\Smarty_Chumkov_work\work\w66\Session66.ps1'
Set-Location -LiteralPath $w66
```

## Сборка из двух решений по C

Команды ниже дают дополнительную сборку только по решению ordered/decision.json. Связь решений фиксируется до проверки T. Не смешивать блоки v7 и gkf и не менять способ выбора по результатам T.

```powershell
& $py -B -u "$w66/makeorder66.py" register
& $py -B -u "$w66/makeorder66.py" folds ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 o1
& $py -B -u "$w66/verifyorder66.py" run a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc C ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d o1 3.10.11 r1
& $py -B -u "$w66/verifyorder66.py" run a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc C ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d o1 3.12.14 r1
& $py -B -u "$w66/verifyorder66.py" compare a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc C ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d o1 r1 ec9599a45c58c4dad90943e4451ec1829b46959634b4341281fb11ab17fc5b0c 24e04d5f215c4c6800ba5709b8dfdb8338edb9f39b9e15980b3b4a7bd375caf6
```

После этапа orderT основного журнала. Программа на полном ядре идёт отдельно от фолдов. Подтверждение на искусственных смесях основано только на открытом обучении.

```powershell
& $py -B -u "$w66/orderstudy66.py" full ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3
& $py -B -u "$w66/makeorder66.py" full ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 78fec99d4a298f10b52eac314510bd87b6585d2f4afe9d652318921e141693db d3d0071df5d0b8fd4229c25bcc6e5950f604614ad2ff133d8ae1556580359377 p2
& $py -B -u "$w66/verifyorder66.py" run a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc T d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 o1 3.10.11 r1
& $py -B -u "$w66/verifyorder66.py" run a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc T d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 o1 3.12.14 r1
& $py -B -u "$w66/verifyorder66.py" compare a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc T d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 o1 r1 6ed136481eecd125cc58275c6abc97961c9166fb192bf8e9c6e21c9ba9cc0443 0fa2628d4554def48aecef6e285360c302f8523321c2ee058e180989b1b05dc9
& $py -B -u "$w66/mix452.py" 0777b17318083b1532f8e4dc8c72da331577df2a0a8735d8ca302703cc2371cc d781819deba98bd71828d1b2b740fb326e5f0557cab6fd4bcb5fb053352321f3 b2
```

## Проверки сборки

Статические проверки источников и привязка среды перед запуском тестов. В каждом новом сеансе выполнить Session66.ps1, как показано выше.

```powershell
Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\regression\r452.py" static 50ae98968658462f977a62759ba3c6e5afd7654307f8338d404245f82ac6def9
if ($LASTEXITCODE){throw "Error r452 $LASTEXITCODE"};

if((Get-FileHash -LiteralPath "$w66\clients\order\SessionClients452.ps1").Hash -ne "9d12cd7f786fd3bfe70abd21a8bd37d770ff5132df141c7497a8a32e69bcf8f6"){throw "clients"}
. "$w66\clients\order\SessionClients452.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/order\run66.py" static
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py10 -I -B -S -X utf8 -u "$w66\qa\features452.py" static static
if ($LASTEXITCODE){throw "feature reference"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py -I -B -S -X utf8 -u "$w66\qa\features452.py" static static
if ($LASTEXITCODE){throw "feature reference"};

if((Get-FileHash -LiteralPath "$w66\broad\SessionBroad452.ps1").Hash -ne "8150ac95edea55f14f9d28f0e673d876feb204122e4095a4458e44acccc7c73e"){throw "ABI"}
. "$w66\broad\SessionBroad452.ps1"
& $py -I -S -B -X utf8 -u (Join-Path $broadTools66 "run.py") --approval static --tag static
if ($LASTEXITCODE){throw "ABI checks failed"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\carry\carry452.py" 87ce15d2d2d643af3240b0dbd8c7ac2bb89c965e87b7eeec76feaae94aef4c6c static static
if ($LASTEXITCODE){throw "Error carry452 $LASTEXITCODE"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\qa\time452.py" static
if ($LASTEXITCODE){throw "Error time452 $LASTEXITCODE"};
```

Изготовление EXE. Ключ, поданный при сборке, должен совпадать с тем, который вернул инспектор фактического входа.

```powershell
$ns66=Join-Path $w66 'native/SessionNative452.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '1602dfd093d21e0257a75ca8e94e95570c467c850400cc2d925ec5a3cc22c667'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 inspect --expanded (Join-Path $w66 "shipment/full/p2/1/expanded") --zip-sha 7eca7a3be4c90d4029e9cd92a5ba42f7b376730da7da44bd1ff97627bd985d21 --receipt-sha 60decc38ba04c4620b4a8d22f78fd718aafccb2d225385ce636bc49948badf75
if ($LASTEXITCODE){throw "native inspect"};

$ns66=Join-Path $w66 'native/SessionNative452.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '1602dfd093d21e0257a75ca8e94e95570c467c850400cc2d925ec5a3cc22c667'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 build --expanded (Join-Path $w66 "shipment/full/p2/1/expanded") --zip-sha 7eca7a3be4c90d4029e9cd92a5ba42f7b376730da7da44bd1ff97627bd985d21 --receipt-sha 60decc38ba04c4620b4a8d22f78fd718aafccb2d225385ce636bc49948badf75 --tag ord1 --admission 5f5b9c1e7cfe8d5ebb3de5a45256c14f04efca3ab74a9acdd1188b114126b603
if ($LASTEXITCODE){throw "native build"};

$ns66=Join-Path $w66 'native/SessionNative452.ps1';if((Get-FileHash -LiteralPath $ns66).Hash -ne '1602dfd093d21e0257a75ca8e94e95570c467c850400cc2d925ec5a3cc22c667'){throw 'N'}
. $ns66
& $bin66 -I -S -B -X utf8 -u $d66 check --tag ord1 --complete-sha fba27977756316000176b214f02c5019b987ec060de6146b6d5ad9e9475a6aa2
if ($LASTEXITCODE){throw "native check"};
```

Привязка к тестам и проверка на авторских наборах.

```powershell
& $py -I -S -B -X utf8 -u "$w66/qa/approval452.py" a2 p2 cde5949236a323146f44c840248a821a59142996ebead1e4d04d54d6f20bc7fe ord1 fba27977756316000176b214f02c5019b987ec060de6146b6d5ad9e9475a6aa2
& $py -B -u "$w66/author452.py" a2 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 t2
```

Оболочки, признаки, Python, перенос и откат. Сохранить коды ошибки Windows и квитанции. В отдельных процессах с Session66.ps1.

```powershell
Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\regression\r452.py" windows frozen 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 50ae98968658462f977a62759ba3c6e5afd7654307f8338d404245f82ac6def9 release02
if ($LASTEXITCODE){throw "Error r452 $LASTEXITCODE"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\regression\r452.py" cli frozen 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 50ae98968658462f977a62759ba3c6e5afd7654307f8338d404245f82ac6def9 release02
if ($LASTEXITCODE){throw "Error r452 $LASTEXITCODE"};

Set-Location -LiteralPath $w66
& $env:PY14 -I -S -B -X utf8 -u "$w66\regression\r452.py" posix frozen 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 50ae98968658462f977a62759ba3c6e5afd7654307f8338d404245f82ac6def9 release02
if ($LASTEXITCODE){throw "Error r452 $LASTEXITCODE"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py10 -I -B -S -X utf8 -u "$w66\qa\features452.py" 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 f2
if ($LASTEXITCODE){throw "feature reference"};

Set-Location -LiteralPath "$w66\qa";foreach($n in ("TEMP","TMP","TMPDIR")){[Environment]::SetEnvironmentVariable($n,(Join-Path $w66 "qa"),"Process")}
& $py -I -B -S -X utf8 -u "$w66\qa\features452.py" 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 f2
if ($LASTEXITCODE){throw "feature reference"};

if((Get-FileHash -LiteralPath "$w66\broad\SessionBroad452.ps1").Hash -ne "8150ac95edea55f14f9d28f0e673d876feb204122e4095a4458e44acccc7c73e"){throw "ABI"}
. "$w66\broad\SessionBroad452.ps1"
& $py -I -S -B -X utf8 -u (Join-Path $broadTools66 "run.py") --approval 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 --tag abi2
if ($LASTEXITCODE){throw "ABI checks failed"};

Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\carry\carry452.py" 87ce15d2d2d643af3240b0dbd8c7ac2bb89c965e87b7eeec76feaae94aef4c6c 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 x2
if ($LASTEXITCODE){throw "Error carry452 $LASTEXITCODE"};
```

Клиентские тесты только на 127.0.0.1 при свободном порте 8765. Исключить другие клиентские сеансы и измерения.

```powershell
if((Get-FileHash -LiteralPath "$w66\clients\order\SessionClients452.ps1").Hash -ne "9d12cd7f786fd3bfe70abd21a8bd37d770ff5132df141c7497a8a32e69bcf8f6"){throw "clients"}
. "$w66\clients\order\SessionClients452.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/order\run66.py" inspect --approval a2 --approval-sha 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};

if((Get-FileHash -LiteralPath "$w66\clients\order\SessionClients452.ps1").Hash -ne "9d12cd7f786fd3bfe70abd21a8bd37d770ff5132df141c7497a8a32e69bcf8f6"){throw "clients"}
. "$w66\clients\order\SessionClients452.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/order\run66.py" run --approval a2 --approval-sha 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 --tag cl2
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};

if((Get-FileHash -LiteralPath "$w66\clients\order\SessionClients452.ps1").Hash -ne "9d12cd7f786fd3bfe70abd21a8bd37d770ff5132df141c7497a8a32e69bcf8f6"){throw "clients"}
. "$w66\clients\order\SessionClients452.ps1";Set-Location -LiteralPath $w66
& $py -I -S -B -X utf8 -u "$w66\clients/order\run66.py" check --tag cl2 --receipt-sha 720ca10b7943c8a136db58838709c20b165cf1cc5d8f559dd6ad0e47cbc9802c
if ($LASTEXITCODE){throw "Error run66 $LASTEXITCODE"};
```

Скорость отдельно от остальных заданий. Обработка всех результатов после окончания измерений. Контрольные суммы в [общей таблице](COMMANDS.md).

```powershell
& $py -I -S -B -X utf8 -u "$w66/qa/time452.py" a2 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 speed2
& $py -I -S -B -X utf8 -u "$w66/report/engineering452.py" h2 2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2 ok 17f443ff573c98376a0bbee45ab0ef4a4d2dea8504dea7e4f73928eb5696c6b9 e7a3c8c9ce4e95475395a4450e2da5651353352072d5b725f59f9f5797141d9f 569c2a6a64ffa7f34f5160fef0ec6d0bbbec70c88dadbbbcfd9d64e8d716c360 85af3ca638b8251493f25f1c3cb6d8e5a6d13c446c374a547d85fa7e4cca99f0 35bd28c82445bacfcc1c322b455cbb505a660e4968849a5d9cb8affe20326415 597ad207b3894e98cba7562b805c07178ec049e3f6c6f359c4db7c25a6032204 adb3432f2fd37bc5786ff765f5aa839cbadb00b9bf41d96973a4c7a93addb0dd 720ca10b7943c8a136db58838709c20b165cf1cc5d8f559dd6ad0e47cbc9802c 9c77b4524dec9fc2ec1cf58a19ad45d7481ca85fb4fa07318ae4d96b7726ef2b 2279a37b8ff655258ff4dbd11856f6ae40207d672cc5ccd8a0eec38642dfefd5 411195ab6a2f6ccd7d74637971b970980d4eba46dfe7cffdc66f8300a3f53878
```
