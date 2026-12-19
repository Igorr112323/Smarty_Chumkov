# #25 · Windows EXE: подготовка публикации

**Статус: ждёт permissions.** Исторический403 не повторяется. Этот документ —
пакет готовности/черновик, не команда публикации и не подтверждение полной
приёмки. Release, tags, published assets и protected release state не менялись.

## Что уже есть, а что не следует из этого

- Исторический Windows lexical-preview build/smoke и SHA зафиксированы в
  [принятом scoped статусе #25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25#issuecomment-7399939196)
  и [GATE31.01 evidence](../reports/gate-31-01-status.md). Это существующая
  lexical-preview поставка, не V6 stack и не современный encoder.
- Исторические Python ZIP/model head/network-denied CLI доказательства:
  [frozen control CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47491083237),
  [aggregate](../reports/model-session-v5-control-ci.json). Они имеют собственные
  source/bundle identities; их нельзя перемешать с EXE другого commit.
- Permission hold не снят проверкой исходников, чтением issue или подготовкой
  notes. В этой фазе нет повторного API-запроса создания/изменения Release,
  публикации/загрузки файлов, сборки нового EXE или release workflow dispatch.
- Совокупные product quality/speed/browser/provenance gates остаются отдельными
  блокерами. Даже получив permissions, нельзя объявить полный договорной Release
  на основании одного работающего lexical preview.

## Подготовленные release notes (НЕ опубликованы)

**Назначение:** локальная проверка согласованности ответа с предъявленным
документом; CLI/HTTP/локальный веб-интерфейс. Интервалы задаются inclusive
Unicode code points. Risk/confidence — оценочные сигналы, не гарантия истинности;
source-mixture calibration — не детектор авторства.

**Исследовательский результат:** V6 завершён отрицательно, joint quality target
не достигнут. Новая OOF-кривая — аналитика замороженных scores, не изменение
поставленного operating point. Held закрыт. Полный технический отчёт содержит
первичные counts/CIs и положительные/отрицательные результаты.

**Ограничения:** модельные speed gates и browser harness defect не объявлены
исправленными. Новые research models не продвинуты. Старый scoped semantic PASS
не доказывает независимое corpus quality. Lexical preview не должен называться
полной модельной поставкой. Разрешения на публикацию ожидаются.

## Чек-лист после будущего отдельного разрешения

Это список будущих проверок, **не исполняемая процедура текущей фазы**.

| Пункт | Текущий статус |
|---|---|
| Отдельная явная команда пользователя на release/проверку permissions | Не получена; сейчас подготовка только |
| Permissions/connection восстановлены | Не подтверждено;403 не ретраился |
| Один согласованный source/head/config/runtime SHA для всех активов | Не подтверждено для полного нового Release |
| Неизменные quality/speed/browser/offline/safety gates | Полная совокупность не PASS |
| EXE, source ZIP, head, отдельные weights, manifests и лицензии | Имеется исторический scoped preview; полная новая поставка не собрана |
| SHA256SUMS из тех же CI artifacts, сверка всех bytes | Будущая same-source проверка; не подставлять архивные SHA от разных сборок |
| Clean Windows smoke, offline extraction/CLI и reproducibility | Нужны соответствующие same-release receipts |
| Современные веса: actual byte budget/rights/offline compatibility | Только evidence своего ограниченного трека, не автоматическое release clearance |
| Version/tag/release notes утверждены пользователем | Черновик notes подготовлен; tag не создавался |
| Published URL и контроль полного набора активов | Отсутствуют; публикация не выполнена |

Связанные задачи: [#25](https://github.com/Igorr112323/Smarty_Chumkov/issues/25),
[#46](https://github.com/Igorr112323/Smarty_Chumkov/issues/46),
[#49](https://github.com/Igorr112323/Smarty_Chumkov/issues/49).
Ни эта таблица, ни новый отчётный CI не закрывают их автоматически.
