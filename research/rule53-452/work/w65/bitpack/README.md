# Переносимые веса rule53-focus-3351

31 декабря 2026. Выбран первый допустимый вариант C по порядку A → B → C → D из variants.md. В полном наборе A дал 178 220 Б, B — 178 364 Б, C — 169 796 Б. Проверка D не потребовалась. Бюджет пары 178 000 Б соблюдён у всех 11 наборов, минимальный запас 8 204 Б. Код decoder.py занимает 3 054 Б исходного текста, 1 153 Б после DEFLATE 9 или 1 159 Б с оболочкой zlib. Запас под код после DEFLATE — 1 147 Б.

| Набор | style65.zlib, Б | answer65.zlib, Б | Вместе, Б | Запас, Б |
|---|---:|---:|---:|---:|
| full | 14948 | 154848 | 169796 | 8204 |
| gkf0 | 10888 | 95492 | 106380 | 71620 |
| gkf1 | 10448 | 98232 | 108680 | 69320 |
| gkf2 | 10224 | 100924 | 111148 | 66852 |
| gkf3 | 10628 | 103184 | 113812 | 64188 |
| gkf4 | 10900 | 94856 | 105756 | 72244 |
| v70 | 10924 | 105716 | 116640 | 61360 |
| v71 | 10308 | 95184 | 105492 | 72508 |
| v72 | 10300 | 95860 | 106160 | 71840 |
| v73 | 10772 | 99736 | 110508 | 67492 |
| v74 | 10960 | 101244 | 112204 | 65796 |

Обе версии CPython 3.10.11 и 3.12.14 подтвердили по 11 точных восстановлений обеих частей и 11 совпадений сжатых байтов при повторном кодировании. На каждой версии отклонено 88 повреждённых, усечённых, дополненных или перепутанных потоков. На полной модели совпали все 2 755 значений binary64 и 65 931 байт канонического jbytes(style). Восстановлены все 267 502 байта R65A. Контроль каждого дерева перед упаковкой подтверждает, что индекс правого сына равен концу левого поддерева. Декодер восстанавливает эти индексы в обратном порядке, не меняя пороги, порядок узлов и их типы.

## Встраивание

Сборочный помощник assets.py проверяет привязки к зафиксированной квитанции и возвращает ровно три файла относительно spanver. Включать в поставку только результат material(label). Для каждого фолда передавать его собственную метку. Полный набор получает метку full.

~~~python
from bitpack.assets import material
files.update({'spanver/' + k: v for k, v in material(label).items()})
~~~

Сырьё нужно проверять по SHA из signatures.csv до распаковки в соответствии со штатными правилами приложения. При фактической загрузке в исходной точке измерения подключить

~~~python
from . import decoder
style_object = decoder.style(style_file_bytes)
answer_raw = decoder.answer(answer_file_bytes)
~~~

Значения style_file_bytes и answer_file_bytes содержат соответствующие файлы без изменений. Внутренний формат обоих — XZ с CRC64. Имена .zlib оставлены для совместимости с адресацией. Не применять zlib.decompress поверх этих файлов. style_object — исходный словарь. answer_raw — исходное тело R65A для штатного разбора после прежней распаковки. Для упаковки Windows нужна доступность стандартных lzma и _lzma. В поставку не включать ни исторический codec65, ни сборочный encoder.

Это проверка численного переноса. Продукт, ZIP, EXE, оценивание и таймер не запускались. Итоговый размер поставки, наличие _lzma в EXE и фактическая задержка первого запроса требуют самостоятельного подтверждения.

## Подписи и повторение

* registration.json — eb16351b86546cba59c22c762f1cf1f49722d5297251d7cac9e4ec402045b57e
* a1/pack.json — a816e168e5c844d0328e55a904177ae3819d8d57cd57e20ec7c2d1b858041700
* a1/complete.json — 3d1ccd2eac5264558aeb2b24c6692800a1044926fa289db4644e347ab39d0857
* decoder.py — 18df6dded32bc2146d234b4f6599063aed6207c4b28ff77ba67fe5fe12f39012
* assets.py — 665ce2227c44ccb0978ba6bc362ee8b9fb2b2c8656dddb70e80afa99dc8a5601
* signatures.csv — b00962bc5069fa0c1315103df4a6712b7607197effc76a4817124c5c0cd0860f

Все подписи исходных весов закреплены в registration.json. Подписи файлов по каждой паре и восстановленных буферов находятся в signatures.csv. Проверка ранее созданных файлов без повторной упаковки доступна через assets.py. Полная воспроизводимая процедура с новым тегом a2 сохраняет прежние материалы.

~~~powershell
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1'
Set-Location -LiteralPath 'F:\Smarty_Chumkov_work\work\w65\bitpack'
[System.Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity = [IntPtr]128
$env:TEMP = Join-Path (Get-Location).Path 'scratch'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$py10 = 'F:\Smarty_Chumkov_work\resources\build310\tools\python.exe'
$py12 = 'C:/UsersLocal/LOCAL_PROFILE/.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $py12 -I -B -S -X utf8 .\transport.py build a2
if ($LASTEXITCODE) { throw 'build' }
& $py10 -I -B -S -X utf8 .\transport.py verify a2
if ($LASTEXITCODE) { throw 'verify Python 3.10' }
& $py12 -I -B -S -X utf8 .\transport.py verify a2
if ($LASTEXITCODE) { throw 'verify Python 3.12' }
& $py12 -I -B -S -X utf8 .\transport.py combine a2
if ($LASTEXITCODE) { throw 'combine' }
(Get-FileHash -LiteralPath '.\a2\complete.json').Hash
~~~
