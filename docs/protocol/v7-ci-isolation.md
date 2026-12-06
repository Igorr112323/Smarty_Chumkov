# V7 · изоляция manual CI от незапрошенных legacy PR workflows

Не меняет frozen legacy science/loader/evaluator, scientific recipe или ongoing
stage1 OOF. Это operational barrier для следующих service pushes этой ветки;
явная pre-execution controller amendment описана ниже.
Никакой merge/runtime promotion/release не разрешается.

## Наблюдение, не сертификат отсутствия доступа

Служебные pushes продолжают инициировать legacy `pull_request` workflows.
Scope guards отменяют только exact-head PR runs в узком created window; ни один
workflow_dispatch, включая старый47671179178, ими не отменяется.
Cancellation не мгновенна и не является no-exposure proof.

Аудиты сохранены:
- [ce69315 engineering registration](../../data/v7_engineering_registration_PR_scope_audit.json):
  legacy semantic-dev успел выполнить28authored cases/public counts.
- [cd6f65f и1459bfa diagnostic registrations](../../data/v7_diagnostic_registration_PR_scope_audit.json):
  у cd6f65f metrics/data-quality47681196485 успешно прошли checkout/setup,
  **Rebuild approved train/val twice without opening protected data** и public
  structural evidence. Название step не доказывает отсутствие открытия VAL:
  source workflow вызывает `freeze_data.py` и сравнивает train/val outputs.
  Следующий development/inference/threshold job этим не считается выполненным.
  У1459bfa видны checkout/setup одного legacy full-unit job.

Содержимое regenerated datasets, scores, legacy public annotations и артефактов
**не загружалось в V7 и не использовано** для design/selection/calibration.
Это раскрытая side effect, не дополнительная final VAL и не основание заявить
all-history cleanliness или повторить V6 evaluation. Raw task text/labels этих
jobs в рабочее окружение не импортируются.

## Следующие pushes

1. Service commits получают стандартный GitHub marker **`[skip ci]`**, чтобы
   подавить автоматические `push`/`pull_request` jobs, а не гоняться с их data IO.
2. Нужный source SHA публикуется только в текущую ветку. Затем **явный manual
   dispatch** ограниченного V7 workflow: authored fixtures или отдельно
   зарегистрированный sole engineering pilot. Manual events не отменяются
   marker. Marker не означает «тесты прошли» и не скрывает negative receipts.
3. Прямой bootstrap новых workflow filenames на skipped push de05869 вернул404:
   run не был создан. Поэтому существующий registered filename
   `v7-pilot-log-diagnostic.yml` становится **manual-only controller**: stage
   `windows` включает только authored-windows, `fixtures` — инженерные unit tests,
   `pilot` — отдельный зарегистрированный sole small/base pilot после fixtures.
   Старые log-only source runs остаются историей; logs повторно не запрашиваются.
   [Pre-execution amendment](../../data/v7_manual_dispatch_bootstrap_amendment.json)
   сохраняет initial plans и меняет только disclosed source inventory/entry.
   Reference `v7-window-mechanics.yml`/`v7-engineering-pilot-002.yml` сохранены,
   но не выдаются за исполненные workflows. Exact-source, attempt1, source
   hashes, no corpus scopes, JUnit, negatives и authenticated receipts обязательны.
4. Перед manual numerical pilot проверяется единственность dispatch для его
   registration. Authored CI не выдаётся за numerical/task/скоростную приёмку.
5. Guard остаётся дополнительной защитой с audit metadata, а не единственной
   мерой. Если marker не подавил auto run — остановить его, сохранить scope и
   не использовать outputs; не выдавать cancellation за atomic prevention.

Общие исторические workflows не редактируются, чтобы не ломать pinned source
старого stage1 и не подменять прежнюю авторизацию новой. Пока source-bound
manual CI receipts не получены, изменения остаются **написанным кодом**, не
результатом выполненных тестов или закрытием контрактных метрик.
