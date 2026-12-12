# maxogram

**[English](README.md)** · 🇷🇺 Русская версия

[![Python](https://img.shields.io/pypi/pyversions/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![PyPI](https://img.shields.io/pypi/v/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![Downloads](https://img.shields.io/pypi/dm/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![CI](https://github.com/mccalpink/maxogram/actions/workflows/ci.yml/badge.svg)](https://github.com/mccalpink/maxogram/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![mypy](https://img.shields.io/badge/mypy-strict-blue)](https://mypy-lang.org/)

Асинхронный Python-фреймворк для [Max Bot API](https://dev.max.ru/), вдохновленный [aiogram](https://github.com/aiogram/aiogram).
Предоставляет типизированный, расширяемый интерфейс для создания ботов в мессенджере [Max](https://max.ru).

**Совместимость:** Max Bot API v0.0.34 (dev.max.ru, ноябрь 2026). Что изменилось по сравнению с 1.1.0 — в [CHANGELOG](CHANGELOG.md).

## Возможности

### Ядро фреймворка

- **Покрытие Max Bot API v0.0.34** — методы, типы и все 19 типов событий схемы (включая комментарии к постам каналов); устаревшее оставлено с `DeprecationWarning`
- **Router + Dispatcher** — дерево роутеров с propagation событий, вложенность, lifecycle hooks
- **Фильтры** — Command, ChatType, ContentType, CallbackData, MagicFilter (DSL), ExceptionType
- **Middleware** — onion pattern, inner/outer и request-level middleware (RetryMiddleware, LoggingMiddleware)
- **FSM** — конечные автоматы с MemoryStorage, RedisStorage и MongoStorage
- **Scene** — высокоуровневый FSM для сложных диалогов (Scene, WizardScene, SceneRegistry)
- **Multi-bot** — несколько ботов в одном Dispatcher
- **Webhook** — aiohttp handler, WebhookManager с auto-resubscribe, проверка `secret`, IP whitelist security
- **Polling** — long polling с exponential backoff и graceful shutdown (для разработки; в production — webhook)
- **Keyboard builder** — InlineKeyboardBuilder с `adjust()` для раскладки кнопок
- **Class-based handlers** — BaseHandler, MessageHandler, CallbackHandler
- **Flags** — декораторы метаданных на хендлерах для use-case-specific middleware
- **Dependency Injection** — автоматическое внедрение `bot`, `state`, `event` в хендлеры
- **Типизация** — `py.typed`, mypy strict, Pydantic v2 модели

### Уникальные фичи Max

- **Message Constructor** — устарел: в API v0.0.34 его нет, методы оставлены с `DeprecationWarning` до 2.0
- **Resumable Upload** — загрузка файлов до 4 GB чанками с возобновлением после сбоя

### Утилиты

- **I18n** — интернационализация через gettext (I18nMiddleware, LazyProxy)
- **Text Formatting** — Bold, Italic, Underline, Highlight, Code, Quote, Link, UserMention builders
- **ChatActionSender** — автоматическая отправка typing/recording actions
- **MediaGroupBuilder** — групповая отправка медиа
- **Deep Linking** — create_start_link, encode_payload, decode_payload
- **WebApp Validation** — HMAC-SHA256 валидация initData
- **CallbackAnswerMiddleware** — автоответ на callback если хендлер не ответил

## Установка

```bash
pip install maxogram
```

Дополнительные зависимости:

```bash
pip install maxogram[redis]   # RedisStorage для FSM
pip install maxogram[mongodb]  # MongoStorage для FSM
pip install maxogram[fast]    # uvloop + aiodns
pip install maxogram[proxy]   # SOCKS-прокси
pip install maxogram[i18n]    # интернационализация (gettext)
```

## Быстрый старт

```python
import os

from maxogram.client.bot import Bot
from maxogram.dispatcher.dispatcher import Dispatcher
from maxogram.dispatcher.router import Router
from maxogram.types.message import Message

router = Router()


@router.message_created()
async def echo(
    event: Message,
    bot: Bot,
    **kwargs: object,
) -> None:
    """Повторяет любое текстовое сообщение."""
    text = event.body.text
    chat_id = event.recipient.chat_id
    if text and chat_id:
        await bot.send_message(chat_id=chat_id, text=text)


bot = Bot(token=os.environ["MAX_BOT_TOKEN"])
dp = Dispatcher()
dp.include_router(router)
dp.run_polling(bot)
```

Больше примеров: [`examples/`](examples/)

## Основные концепции

### Router

Маршрутизатор событий. Содержит observer для каждого типа событий Max API (19 по схеме v0.0.34).
Роутеры вкладываются друг в друга, образуя дерево — событие проходит по дереву до первого обработчика.

```python
main_router = Router(name="main")
admin_router = Router(name="admin")
main_router.include_router(admin_router)
```

### Filters

Фильтры определяют, какой хендлер обработает событие. Встроенные фильтры:
`Command`, `ChatTypeFilter`, `ContentTypeFilter`, `CallbackData`, `MagicData`, `ExceptionTypeFilter`.

```python
from maxogram.filters import Command

@router.message_created(Command("start"))
async def cmd_start(event, bot, command, **kwargs):
    ...
```

### Middleware

Onion-pattern middleware для pre/post обработки. Два уровня: `outer_middleware` (до фильтров) и `inner_middleware` (после фильтров, перед хендлером).

```python
from maxogram.dispatcher.middlewares.base import BaseMiddleware

class LogMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        print(f"Event: {event}")
        return await handler(event, data)

router.message_created.outer_middleware.register(LogMiddleware())
```

### FSM

Конечные автоматы для диалоговых сценариев. `State` + `StatesGroup` описывают состояния, `FSMContext` управляет переходами и данными.

```python
from maxogram.fsm.state import State, StatesGroup
from maxogram.fsm.context import FSMContext

class Form(StatesGroup):
    name = State()
    age = State()

@router.message_created()
async def ask_name(event, bot, state: FSMContext, **kwargs):
    await state.set_state(Form.name)
    ...
```

### Webhook

Webhook-сервер на aiohttp. WebhookManager управляет lifecycle, auto-resubscribe и graceful shutdown.
IPWhitelistMiddleware защищает endpoint от поддельных запросов.

Max принимает webhook только по `https://` на порту 443 (иначе `ValueError`). Параметр `secret`
(5–256 символов, `A-Z a-z 0-9 _ -`) Max присылает в заголовке `X-Max-Bot-Api-Secret`;
при несовпадении handler отвечает 401:

```python
from maxogram.webhook import WebhookManager

manager = WebhookManager(dp, bot, secret=os.environ["MAX_WEBHOOK_SECRET"])
manager.run("https://example.com/webhook")
```

Long polling подходит для разработки: по документации Max он не предназначен для production,
а событие `bot_admin_permissions_changed` приходит только через webhook.

### Домен API и сертификат Минцифры

С 19.07.2026 Max Bot API работает на `https://platform-api2.max.ru` — это адрес по умолчанию
(`MaxAPIServer.base_url`). Домен использует сертификат, выпущенный УЦ Минцифры
(«Russian Trusted Root CA»), которого нет в хранилище многих ОС, например Ubuntu и Debian.

- **По умолчанию** `AiohttpSession` доверяет системному хранилищу, `certifi` и вшитому в библиотеку
  корню Минцифры. Доверие действует только внутри сессии maxogram, глобальные настройки `ssl` не меняются. Но внутри сессии корень Минцифры доверен для **всех** HTTPS-запросов
  maxogram (API, загрузка файлов, скачивание по URL, в том числе `URLInputFile`), а не только для Max;
  кто хочет строже — передаёт свой `ssl_context` (см. ниже и `src/maxogram/client/README.md`).
- **Свой контекст** заменяет доверие целиком (корень Минцифры в него придётся добавить самому):

```python
import ssl

from maxogram.client.bot import Bot
from maxogram.client.session.aiohttp import AiohttpSession

context = ssl.create_default_context(cafile="/path/to/ca-bundle.pem")
bot = Bot(token=os.environ["MAX_BOT_TOKEN"], session=AiohttpSession(ssl_context=context))
```

Другой хост — `AiohttpSession(api=MaxAPIServer(base_url=...))`.

### Комментарии и команды бота

Методы вызываются через `bot(...)`:

```python
from maxogram.methods.bot import EditMyCommands
from maxogram.methods.comment import GetComments
from maxogram.types.user import BotCommand

await bot(EditMyCommands(commands=[BotCommand(name="start", description="Начать")]))
comments = await bot(GetComments(message_id="mid.123", count=20))
```

Новые комментарии приходят событием `comment_created` (`@router.comment_created()`).

## Инструменты разработчика

### Schema Diff Tool

CLI-инструмент для сравнения OpenAPI-схемы Max Bot API с кодом библиотеки. Помогает отслеживать расхождения при обновлении API.

```bash
poetry run schema-diff                        # сравнить с актуальной схемой
poetry run schema-diff --schema path/to/openapi.json  # указать путь к схеме
```

Выводит: новые методы в API, удалённые методы, изменённые параметры.

## Документация

- [Быстрый старт](docs/quickstart.md)
- [Архитектура](docs/architecture.md)
- [Примеры](examples/)
- [Max Bot API](https://dev.max.ru/)

## Требования

- Python 3.11+
- aiohttp >= 3.9
- pydantic >= 2.4
- magic-filter >= 1.0.12
- aiofiles >= 23.2
- certifi >= 2023.7

## Лицензия

[MIT](LICENSE)
