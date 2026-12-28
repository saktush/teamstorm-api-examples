# TeamStorm API на Python — клиент и примеры автоматизации

**Русский** | [English](README.en.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Python-клиент для **TeamStorm API** помогает автоматизировать работу с задачами, спринтами и документами в TeamStorm (Тимшторм). Клиент использует CWM Public API (`/cwm/public/api/v1`) и модели Pydantic. В 35 ресурсных интерфейсах доступны все 172 операции спецификации OpenAPI версии 4.37.0.

- [Получить рабочее пространство на Python](#быстрый-старт)
- [Посчитать задачи и вывести их типы](examples/README.md#quickstartpy)
- [Импортировать задачи и спринты из Excel или CSV](examples/README.md#import_agilepy)
- [Найти метод Python по пути REST API](docs/api-coverage.md)

Это **эталонная реализация и набор примеров**, а не отдельный официальный продукт. Приоритетный способ распространения — версионированный локальный архив, который можно передать без доступа к Git. Публикации в реестры пакетов и обещания поддержки нет.

## Возможности

- единый HTTP-клиент с тайм-аутами, повторами и безопасной авторизацией;
- типизированные модели запросов и ответов;
- рабочие пространства, папки, задачи, документы, спринты, портфели, пользователи, роли, атрибуты, вложения и другие ресурсы;
- полная [таблица соответствия API](docs/api-coverage.md);
- [технические заметки о совместимости поведения](docs/technical-behavior.md);
- импорт задач и спринтов из Excel/CSV;
- skill для AI-агентов в [`.agents/skills/teamstorm-api/`](.agents/skills/teamstorm-api/).

## Установка из локального архива — рекомендуемый способ

Требуется Python 3.11 или новее. Получите файл `teamstorm-api-examples-1.3.0.zip` у владельца репозитория или на странице [релиза 1.3.0](https://github.com/saktush/teamstorm-api-examples/releases/tag/v1.3.0), затем:

```bash
python3 -m zipfile -e teamstorm-api-examples-1.3.0.zip .
python3 -m venv .venv
.venv/bin/python -m pip install ./teamstorm-api-examples-1.3.0
```

Архив содержит исходный код и metadata проекта, но не сторонние зависимости. Если целевая машина полностью изолирована от сети, заранее передайте совместимые wheels для `requests`, `pydantic` и их зависимостей и установите их из локального каталога через `pip --no-index --find-links`.

После установки можно удалить распакованный каталог. Сам архив рекомендуется хранить вместе с опубликованным файлом `SHA256SUMS` и проверять командой:

```bash
sha256sum --check SHA256SUMS
```

## Установка из Git — дополнительный способ

Для установки из GitHub укажите хеш коммита:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install \
  "git+https://github.com/saktush/teamstorm-api-examples.git@<commit>"
```

Либо установить локальный checkout:

```bash
gh repo clone saktush/teamstorm-api-examples
cd teamstorm-api-examples
python3 -m venv .venv
.venv/bin/python -m pip install .
```

Имя импортируемого Python-пакета остаётся `teamstorm`.

## Быстрый старт

```python
import os

from teamstorm.client import TsClient
from teamstorm.api import TeamStormAPI

client = TsClient(
    base_url=os.environ["TEAMSTORM_BASE_URL"],
    token=os.environ["TEAMSTORM_API_TOKEN"],
)
api = TeamStormAPI(client)

workspace = api.workspaces.get("YOUR_WORKSPACE_KEY")
print(workspace.name)
```

Полный запускаемый вариант: [`examples/quickstart.py`](examples/quickstart.py). Он читает совместимые с [`.env.template`](.env.template) имена `BASE_URL`, `API_TOKEN` и `WORKSPACE_KEY`; имена `TEAMSTORM_*` выше используются только в автономном фрагменте.

## Аутентификация и безопасность

`TsClient` добавляет к запросам заголовок авторизации с префиксом `PrivateToken`. В переменной `TEAMSTORM_API_TOKEN` храните только значение токена без префикса. Не записывайте токены в код, логи, отчёты или историю Git.

По умолчанию клиент требует HTTPS. `allow_insecure=True` допустим только для локального имитационного сервера без настоящих учётных данных.

При работе через Hermes HTTP MCP действующий секрет может находиться в request-header конфигурации, а не в окружении процесса сервера. Для прямого Python-вызова используйте тот же источник, удалите ровно один префикс `PrivateToken ` и передайте оставшееся значение в `TsClient`.

## Модели и вызовы

Используйте точную модель тела запроса, а не произвольный `dict`:

```python
from uuid import UUID
from teamstorm.models.workitems import CreateWorkitemRequestBody

body = CreateWorkitemRequestBody(
    name="Проверить интеграцию",
    type="Задача",
    parent_id=UUID("00000000-0000-0000-0000-000000000001"),
)
item = api.workitems.create("SPACE", body)
```

Каждый workspace-метод принимает ключ пространства первым аргументом. Для сериализации пользовательских тел используйте `model_dump(mode="json", exclude_none=True)`. PATCH-методы различают отсутствующее поле и явно переданный `None`.

Большинство `list()`-методов собирает все страницы. Для больших наборов используйте `client.iter_all()` и валидируйте элементы соответствующей моделью.

## Метрики времени (SLA/OLA) и рабочие календари

С версии спецификации 4.24.0 доступны метрики времени задач. `enable` отвечает `409`, если метрика этого шаблона уже есть у задачи, даже отключённая; `start`, `stop` и `disable` отвечают `409`, если метрика уже в нужном состоянии; по исходникам сервера (спецификация перечисляет `409`) `pause` и `resume` повторно в том же состоянии возвращают `204`, но недопустимый переход даёт `409`. Не повторяйте `409` вслепую. По исходникам сервера (не по спецификации) `list`/`get` требуют `WorkspaceTimeMetrics` или право чтения задачи, все операции записи и список шаблонов — `WorkspaceTimeMetrics`; список рабочих календарей доступен только системному администратору. Подробности: [`docs/api-analysis/upstream-semantics.md`](docs/api-analysis/upstream-semantics.md).

```python
from uuid import UUID
from teamstorm.models.time_metrics import (
    EnableWorkitemTimeMetricRequestBody,
    UpdateWorkitemTimeMetricSettingsRequestBody,
)

# 1. Выбрать шаблон и подключить метрику к задаче (метрика создаётся в статусе NotStarted).
template = api.workitem_metric_templates.list("SPACE")[0]
created = api.workitem_time_metrics.enable(
    "SPACE",
    workitem_id="SPACE-1",
    body=EnableWorkitemTimeMetricRequestBody(template_id=template.id, limit_seconds=28800),
)
metric_id: UUID = created.id

# 2. Управление отсчётом: start -> pause -> resume -> stop.
metrics = api.workitem_time_metrics
metrics.start("SPACE", workitem_id="SPACE-1", metric_id=metric_id)
metrics.pause("SPACE", workitem_id="SPACE-1", metric_id=metric_id)
metrics.resume("SPACE", workitem_id="SPACE-1", metric_id=metric_id)
metrics.stop("SPACE", workitem_id="SPACE-1", metric_id=metric_id)

# 3. PATCH: меняются только заданные поля (не задано = без изменений, явный None = JSON null;
#    null запрещён для type/limit_seconds/approach_threshold_percent/work_calendar_id, сервер вернёт 400).
metrics.update(
    "SPACE",
    workitem_id="SPACE-1",
    metric_id=metric_id,
    body=UpdateWorkitemTimeMetricSettingsRequestBody(limit_seconds=14400, spent_seconds=3600),
)

# 4. Рабочие календари доступны только системному администратору (иначе HTTP 403).
calendars = api.work_calendars.list()
```

## Области API

`TeamStormAPI` предоставляет 35 ленивых свойств: `workspaces`, `folders`, `agile`, `sprints`, `workitems`, `users`, `types`, `workflows`, `statuses`, `attributes`, комментарии, документы, вложения, права доступа, связи, портфели, роли, группы, интеграции, запросы, учёт времени и метрики времени (SLA/OLA). Полная карта всех 172 операций находится в [`docs/api-coverage.md`](docs/api-coverage.md).

## Известные особенности живого API

- Явное присоединение атрибута к типу задачи на проверенном экземпляре возвращало HTTP 500. Сначала проверяйте чтением и не повторяйте изменение вслепую.
- Создание задачи с неприсоединённым пользовательским атрибутом может вернуть `AttributeNotFound`/404, даже если определение атрибута существует.
- Связь элемента портфеля с задачей сервер подтверждает внутренней сущностью `{"elements": [...]}` вместо `PortfolioElementModel`, поэтому `link_workitem` возвращает элемент, перечитанный через `get`. Не повторяйте связывание вслепую: сначала прочитайте состояние.
- Версии вложений сервер отдаёт в конвертах `{"items": [...]}` вопреки swagger; `list_versions`/`get_version` разбирают обе формы.

Подробные безопасные сценарии находятся в agent skill.

## Покрытие API

| Область | Операций | Свойства API |
|---|---|---|
| Рабочие пространства и папки | 10 | `workspaces`, `folders` |
| Agile и спринты | 9 | `agile`, `sprints` |
| Рабочие элементы | 10 | `workitems` |
| Комментарии | 9 | `workitem_comments`, `document_comments` |
| Связи | 8 | `links`, `document_workitem_links` |
| Общий доступ | 8 | `workitem_sharing`, `document_sharing` |
| Вложения | 18 | `workitem_attachments`, `document_attachments` |
| Настройки пространства | 24 | `attributes`, `types`, `workflows`, `statuses` |
| Роли | 5 | `roles` |
| Пользователи и группы | 20 | `users`, `groups`, `workspace_users`, `workspace_groups` |
| Документы | 12 | `documents`, `document_versions`, `document_statuses` |
| Портфели | 12 | `portfolios`, `portfolio_elements` |
| Учёт времени и запросы | 5 | `time_tracking`, `queries` |
| Метрики времени (SLA/OLA) и рабочие календари | 11 | `workitem_time_metrics`, `workitem_metric_templates`, `work_calendars` |
| Интеграции | 11 | `git_integration_tokens`, `open_id`, `providers` |
| **Итого** | **172** | 35 свойств |

## Примеры

- [`examples/quickstart.py`](examples/quickstart.py) — минимальное чтение API;
- [`examples/import_toolkit/`](examples/import_toolkit/) — импорт Excel/CSV и синхронизация параметров пространства;
- [`examples/README.md`](examples/README.md) — настройка и команды.

## Разработка и проверки

```bash
uv venv .venv
uv pip install --python .venv/bin/python ".[dev,examples]"
.venv/bin/python scripts/check_repository_positioning.py
.venv/bin/flake8 teamstorm/ examples/ tests/ scripts/
.venv/bin/black --check teamstorm/ examples/ tests/ scripts/
.venv/bin/mypy teamstorm/
.venv/bin/python -m pytest -q
```

### Сквозной прогон на живом стенде

`tests/e2e/` — opt-in сценарий, который последовательно вызывает все операции API, кроме 7 исключённых политикой безопасности (блокировка пользователей, OpenID, видимость чужого запроса). Он создаёт два временных пространства `E2E…A`/`E2E…B`, в конце удаляет их, убирает пространства, оставшиеся от прерванных прогонов, и пишет отчёт в `build/e2e/`. Существующие данные не меняются. Нужны `BASE_URL`, `API_TOKEN` в `.env` и пользователи `demo.user1`..`demo.user4` на стенде.

```bash
RUN_LIVE_E2E=1 .venv/bin/python -m pytest tests/e2e -s
```

CI запускает эти проверки для pull request, изменений в `main` и вручную. Инструкции для участников: [`CONTRIBUTING.md`](CONTRIBUTING.md). Правила для агентов: [`AGENTS.md`](AGENTS.md).

## Лицензия

[MIT](LICENSE).
