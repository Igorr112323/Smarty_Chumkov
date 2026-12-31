# D65. Независимая синтетическая проверка rule53

Генератор `generate65.pairs()` возвращает новые словари без чтения и записи пар. Восемь групп содержат по восемь вымышленных документов. У каждого документа есть корректный и ошибочный ответ. Итого 128 предъявлений, 64 положительных ответа и 72 эталонных интервала. Синтетическая батарея не заменяет договорную проверку. Обе строки одного контраста зависимы.

Разработчику продукта до заморозки вариантов доступны только сведения о формате, количестве и хешах. Модуль должен получить только значения document_text и model_output. Метаданные group, case и spans предназначены для последующей независимой сверки. Идентификатор контраста получается выражением `row['case'].rsplit('-', 1)[0]`. Исходную строку ответа не нормализовать. Начало и конец каждого интервала включены в подстроку `text[start:end+1]`. Все индексы считаются в кодовых точках Python. Для смыслового пропуска размечено уцелевшее утверждение. При удалении ограничения явного всеобщего утверждения тип scope, при утрате условия применимости omission.

До написания генератора зафиксированы plan.md и schema-notice.md. Поправка уточняет семь разрешённых типов по опубликованной координатором схеме продукта. До первой проверки записаны registration.json и start.json. Исполнялся только автономный тест генератора. Весь вывод двух запусков приведён в test310.json, test312.json и complete.json. Не использовать результат для выбора решения или настройки порогов.

## Повтор проверки в PowerShell

```powershell
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
$diag65=Join-Path $fbase 'work\w65\diagnostics'
Set-Location -LiteralPath $diag65
foreach($name in 'TMP','TEMP','TMPDIR','PYTHONPYCACHEPREFIX','XDG_CACHE_HOME'){
  [Environment]::SetEnvironmentVariable($name,$diag65,'Process')
}
foreach($name in 'OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'){
  [Environment]::SetEnvironmentVariable($name,'1','Process')
}
$env:PYTHONPATH=''
$env:PYTHONDONTWRITEBYTECODE='1'
$expected=(Get-Content -LiteralPath 'complete.json' -Raw -Encoding UTF8 | ConvertFrom-Json).rows_sha256
foreach($cp in @($env:PY10,$py)){
  $result=(& $cp -B -I -S -X utf8 -u 'test_generate65.py') | ConvertFrom-Json
  if($LASTEXITCODE -ne 0 -or $result.result -ne 'pass' -or $result.stream_sha256 -ne $expected){
    throw 'D65 verification failed'
  }
  $result
}
```

Тест проверяет контрольные суммы зафиксированных исходников. SHA-256 потока вычислен в порядке выдачи генератором. Каждая строка сериализована как `json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'))`, затем добавлен LF и выполнена кодировка UTF-8. Проверенный дайджест 7fc91cf120da190fc2e900733e2a0aba66070a906b5b17c626cbce9baa59e286 в обеих средах.
