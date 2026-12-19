# V6 QC · storage-only этап разрешён, backend пока не подключён

## Решение куратора записано

В ответ на **новый** вопрос `qc_transport_storage_after_feasibility` выбран
**`approve_storage_only_protocol`**. Это отдельное разрешение §3
[storage-first протокола](../protocol/v6-qc-transport-recovery-proposal.md),
а не повтор вопроса о завершённом аудите.
[Точная граница разрешения и текущего состояния](../../data/v6_qc_transport_storage_authorization.json).

Разрешено выбрать/подключить реальное защищённое хранилище и, **только после
подтверждения защищённого доступа**, подготовить provisioning и authored-canary
проверку восстановления в независимых новых CI-контекстах — отдельно из
основного escrow и recovery-copy. Код и положительные/отказные authored tests
должны быть зарегистрированы до live key operations.

**Не разрешены:** source TRAIN read, восстановление/дешифрование пакетов,
QCprepare, preflight, модели, annotation/admission, VAL/held, замена старого
публичного PEM/frozen helpers или input/output transport overlay. Маршрут
извлечения точной исходной резервной копии ключа не выбран. Новые canary-ключи
не создаются до прохождения resource/access gate.

## Фактический блокер: не выбран доступный защищённый backend

- Внешнее защищённое хранилище/его nonsecret resource identity не указаны.
- CLI `git`/`gh` для репозитория и CI работают. Однако session-запрос публичного
  ключа **Secrets API** возвращает403 `Resource not accessible by integration`;
  admin flag репозитория не даёт этой интеграции Secrets scope.
- Отдельный поиск GitHub connector через доступный механизм приложений вернул
  **`unsupported`**. Это состояние именно connector, не утверждение, что GitHub,
  `git`/`gh` или Actions недоступны. Подключить/использовать такой connector здесь
  не удалось; повторять этот lookup не требуется.
- Защищённый environment, доступный writer/reader и независимый backup route не
  установлены/не проверены. Хранилище нельзя подменить ignored workspace-файлом,
  публичным artifact, issue, чатом или непроверенным repository secret.

**`provisioning_ready=false`**. Ни ключи, ни canary, ни secret/config writes,
ни restore attempt не выполнялись. Нет cold-restart/backup PASS. Разрешение
получено, но отсутствие backend/полномочий не исчезает от разрешения.

Предыдущий [read-only аудит](v6-qc-transport-feasibility.md) CI47631491433
SUCCESS62zero-skip tests остаётся ровно metadata/source audit, **не доказательством
storage security/persistence**. Новых численных или storage-test результатов нет.
Исходный private key/backup по-прежнему не восстановлен, backup existence
неизвестно. QC1300fix ΔF1/CI не измерены; silver/stacking/final остаются на паузе.

## Как снять resource gate без передачи секретов

Нужен **реальный выбор backend и его защищённый доступ**, не ещё одно разрешение
на ту же storage-only задачу:

1. **Actions protected-environment route**, если администратор подключения может
   дать нужные environment/secrets metadata+management полномочия и обеспечить
   принятую границу trusted workflow/branch/head; также нужен независимый
   защищённый recovery-copy backend. Текущий403 этого не позволяет. Не обещается,
   что простое переподключение автоматически добавит необходимые права.
2. **Внешний версионируемый secret manager/escrow** с аудируемыми writer/reader
   ролями, независимой recovery-copy и безопасным доступом из свежего CI. Нужно
   назвать provider/resource и предоставить доступ штатным защищённым механизмом.
   Наличие подходящего connector/API/OIDC не предполагается заранее.

Сообщать можно **только название backend/несекретный идентификатор ресурса**.
Ключи, токены, пароли и значения secrets не присылать. До доступного backend и
проверенной политики не запускать генерацию «на всякий случай», не создавать
получателя QC и не пытаться обойти403.
