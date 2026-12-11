# V6 QC · аудит восстановления транспорта

## Итог: аудит завершён, восстановление не разрешено и не доказано

Куратор разрешил **`authorize_transport_recovery_feasibility_plan`** — только
read-only аудит и проект безопасного восстановления/хранения. Этот этап выполнен.
**Это не закрытие QC-ablation или V6 и не разрешение создавать ключи,
восстанавливать пакеты либо запускать модели.**

**Последующее решение:** куратор выбрал `approve_storage_only_protocol`.
[Storage-only этап](v6-qc-transport-storage.md) теперь разрешён, но реальный
защищённый backend/доступ не предоставлен; ключевые операции и cold-restore
proof не выполнялись. Это не разрешение TRAIN recovery или моделей.

CI **[47631491433](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47631491433)**,
job146024836781, attempt1@`0d6c585716c3e7ed0c3a2fde0118e7b52bdd0014`:
**SUCCESS,62tests/0failures/0errors/0skips**. Изолированный job выполнял только
authored fixtures, чтение публичного кода/контрактов и API-метаданных. Никаких
новых QC/model fits, inference, bootstrap, annotation/admission или VAL/held.

- [Машиночитаемая квитанция](../../data/v6_qc_transport_feasibility_receipt.json).
- [Исходный CI aggregate](v6-qc-evidence/transport-feasibility-audit.json).
- [План аудита](../../data/v6_qc_transport_feasibility_plan.json), SHA256
  `4dd5d8288bc21ef6d503607de11e1a08d8e0f879f6e94aaf4b0ea3c80310fc98`.
- **[Предложенный storage-first протокол](../protocol/v6-qc-transport-recovery-proposal.md)**
  — проект, исполнение отдельно НЕ утверждено.

Во всех результатах **`execution_ready=false`**. PASS аудита не означает PASS
интеграции, сохранности ключа или численного эффекта1300исправлений.

## Что установлено и что остаётся неизвестным

| Вопрос | Проверенный результат / граница доказательства |
|---|---|
| Исходный приватный ключ | В текущем workspace отсутствует вместе с private campaign directory; это ранее зафиксированный resource incident. Наличие внешней защищённой копии **неизвестно**, безвозвратная потеря не заявлена |
| Публичный ключ | Исходный PEM/SHA `0835120127eea502dcb2da8c76d27e693075c04a85e940273f1dc8e2fdf3ba72` сохранён; замены не было |
| Session-доступ к хранилищу | Repository metadata200/public/admin flagtrue; Secrets public-key **metadata403** `Resource not accessible by integration`; environments200/count0. Значения secrets не запрашивались; admin flag ≠ Secrets API scope |
| CI-token-доступ | Отдельно проверен, не приравнен к session token: repository200/public, Secrets metadata403, environments200/count0. Возможность provisioning/readback не доказана |
| Защищённое длительное хранение | Реальный backend/версия, независимая recovery-copy и cold-restart restore proof **не установлены**. Настроек/секретов не создавали |
| Идентичность источников | Четыре указанных ниже artifact metadata сверены по run/head/event/attempt/name/digest/expiry. Это не скачивание/разбор пакетов и не proof реконструкции |
| TRAIN-only воспроизводимость | Есть статические reader/provenance building blocks, но точное восстановление всей четвёрки payload SHA **не доказано**. Реконструкция не выполнялась |
| Новые QC dispatches | Target-aware preflight0; numerical select0 во всех трёх QC workflow. Два прежних no-fit FAIL сохранены, не повторялись |

[Session API probe](../../data/v6_qc_transport_session_access_probe.json) привязан
к плану; отдельные CI-token ответы находятся в исходном CI aggregate. Отсутствие
зарегистрированного backend не доказывает отсутствия какой-либо внешней копии.
Никакие ключи/токены не следует присылать в чат или класть в Git/issue.

## Свежая проверка retention/identity — metadata only

| Назначение | Run /artifact | API expiry UTC | Статус |
|---|---|---|---|
| Исходные QC ciphertexts | 47551713243 /15945932359 | 2027-03-05T18:06:29Z | exact registered digest/head, not expired; payload не скачан |
| Front TRAIN + authored6000 source | 47511311367 /15928673606 | 2027-03-05T10:49:19Z | exact registered digest/head, not expired; payload не скачан |
| Prepared gold-only + frozen800 source | 47520037661 /15932751322 | 2027-03-05T12:30:44Z | exact registered digest/head, not expired; payload не скачан |
| Успешные target-aware authored fixtures | 47625684995 /15977820883 | 2027-03-06T08:01:06Z | exact registered digest/head, not expired;235PASS остаются инженерной, не corpus-квитанцией |

Все точные digest в CI aggregate. Срок хранения artifact — дедлайн, а не резервная
копия приватного ключа и не гарантия будущей доступности. Аудит не продлевал
retention и не переносил данные в другое хранилище.

## Почему нельзя просто повторить prepare или заменить входные конверты

1. Старые `run_auto_label_qc_v6.prepare` и `freeze_data.prepare_development`
   потребляют VAL; первый также зависит от AI/lineage и выпускает `val-qc`.
   Отфильтровать результат после чтения — не TRAIN-only. QCprepare закрыт и
   повторно не запускался; разрешённого recovery runner сейчас нет.
2. C1U/P1 сохраняют `source_spans` / `original_observation_spans`, но кодовое
   наличие полей не доказывает полноту исходных TRAIN observations после union,
   pooling и dedup. Нельзя восстановить независимую аннотацию из нормализованного
   среза ответа или заменить полный canonical payload совпадением labels/counts.
   Любой будущий вариант обязан совпасть с **четырьмя исходными полными payload
   SHA256 и byte lengths** из протокола, включая metadata и порядок. Неполная
   provenance или один mismatch → STOP, не «почти эквивалентные данные».
3. Замороженный `seal_private` также шифрует **новые сырые доказательства QC на
   старый публичный ключ**. Новый ключ/новые входные конверты сами по себе этого
   не исправляют. Если точный исходный ключ не восстановится, потребуется отдельно
   разрешённый transport-only overlay для input admission **и output sealing/
   readback**, без изменения frozen helpers, публичного PEM и численных правил.
4. TRAIN-only recovery не восстановит старый ключ, private ledger, blind250 или
   прежние20unsealed-A drafts. Silver не получает ни новых данных, ни разрешения
   обойти незакрытый QC; полная достижимость всех следующих стадий не доказана.

Предпочтительна защищённая проверка **точной исходной копии ключа**, если она
существует. Отдельный новый ключ не дешифрует старые конверты.

## Инженерная история аудита сохранена

Первый authored-only CI **47631032568/job146023377910@7acdbf3 FAIL**:
59tests/1failure/0error/0skip. Негативная fixture выявила пропущенную проверку
`artifact.workflow_run.head_sha` в новом public-evidence fetch. Источники/
metadata audit тогда были skipped; источники не открывались. Исходный FAIL не
переименован и не перезапущен.

Read-only **47631239538/job146024028422@3743ce9 SUCCESS** извлёк только сохранённый
исходный authored JUnit, **без повторения тестов или source-пакетов**.
[Диагностика](v6-qc-evidence/transport-feasibility-authored-failure.json),
[initial audit plan](v6-qc-evidence/transport-feasibility-initial-plan.json),
[формальный before/after/reason ledger](../../data/v6_qc_transport_authored_incident.json).
Проверка source head усилена, добавлены digest/403-классификация и always-public
фиксация authored status; исходная отказная fixture сохранена. Отдельный новый
CI47631491433 прошёл62zero-skip теста и завершил metadata audit. Это не retry
модельной или corpus-процедуры. Все старые численные QC/target планы и их source
pins остались побайтово прежними.

## Безопасный следующий шаг — отдельное решение

Полный проект требований находится в протоколе. Рекомендуемая последовательность:

1. Выбрать реальный защищённый backend/owner/version и получить минимальные
   полномочия без передачи credentials через чат. Не обходить403 и не считать
   ignored workspace/private file долговременным escrow.
2. **Лишь после отдельного разрешения storage-only этапа** — безопасное
   provisioning/restore и authored canary, затем независимый свежий CI-контекст
   восстанавливает ключ из escrow и отдельно из recovery-copy, проверяет public
   fingerprint и AEAD/SHA. Никакого TRAIN/QC/VAL/held на этом этапе.
3. После proof хранения — отдельное source-bound решение о восстановлении
   исходного ключа либо допустимости точной TRAIN-only recovery/overlay. До
   соответствующего успешного нового no-fit receipt модели запрещены.

**Новых ключей, secret/config writes, реконструкций/подмены пакетов, QCprepare,
preflight, QC OOF и silver в этом аудите не было.** Stage2 остаётся открытой:
1300fix ΔF1/CI не измерены. SELECT закрыт ранее, speed-red/protocol§9.1,
42historical/18mapped/24unmeasured, final-retrain/freeze→единственная финальная
VAL→обязательный отчёт куратору и held только по поздней отдельной команде —
без изменений. Browser repair по-прежнему после freeze в отдельном PR.
