# maxogram

🇷🇺 [Русская версия](README.ru.md) · **English**

[![Python](https://img.shields.io/pypi/pyversions/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![PyPI](https://img.shields.io/pypi/v/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![Downloads](https://img.shields.io/pypi/dm/maxogram?v=1)](https://pypi.org/project/maxogram/)
[![CI](https://github.com/mccalpink/maxogram/actions/workflows/ci.yml/badge.svg)](https://github.com/mccalpink/maxogram/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![mypy](https://img.shields.io/badge/mypy-strict-blue)](https://mypy-lang.org/)

An asyncio Python framework for the [Max Bot API](https://dev.max.ru/), inspired by [aiogram](https://github.com/aiogram/aiogram).
It gives you a typed, extensible interface for building bots for the [Max](https://max.ru) messenger.

## Installation

```bash
pip install maxogram
```

Optional extras:

```bash
pip install maxogram[redis]    # RedisStorage for FSM
pip install maxogram[mongodb]  # MongoStorage for FSM
pip install maxogram[fast]     # uvloop + aiodns
pip install maxogram[proxy]    # SOCKS proxy support
pip install maxogram[i18n]     # internationalization (gettext)
```

Requires Python 3.11+.

## Quickstart

A minimal echo bot:

```python
import os

from maxogram.client.bot import Bot
from maxogram.dispatcher.dispatcher import Dispatcher
from maxogram.dispatcher.router import Router
from maxogram.types.message import Message

router = Router()


@router.message_created()
async def echo(event: Message, bot: Bot, **kwargs: object) -> None:
    """Reply with the text of the incoming message."""
    text = event.body.text
    chat_id = event.recipient.chat_id
    if text and chat_id:
        await bot.send_message(chat_id=chat_id, text=text)


bot = Bot(token=os.environ["MAX_BOT_TOKEN"])
dp = Dispatcher()
dp.include_router(router)
dp.run_polling(bot)
```

More examples are in [`examples/`](examples/).

## Features

- **Max Bot API v0.0.34 coverage**: methods, types and all 19 event types from the schema, including comments on channel posts. Deprecated parts (such as the Message Constructor) are kept with a `DeprecationWarning` until 2.0.
- **Router and Dispatcher**: a tree of routers with event propagation, nesting and lifecycle hooks.
- **Filters**: `Command`, `ChatTypeFilter`, `ContentTypeFilter`, `CallbackData`, `MagicData`, `ExceptionTypeFilter` and a `MagicFilter` DSL.
- **Middleware**: onion-style inner/outer middleware and request-level middleware (`RetryMiddleware`, `LoggingMiddleware`).
- **FSM and Scenes**: finite state machines with `MemoryStorage`, `RedisStorage` and `MongoStorage`; `Scene` and `WizardScene` for multi-step dialogs.
- **Webhook and polling**: aiohttp webhook handler with `secret` check and IP whitelist, `WebhookManager` with auto-resubscribe; long polling with exponential backoff and graceful shutdown.
- **Multi-bot**: several bots in a single `Dispatcher`.
- **Resumable upload**: files up to 4 GB are uploaded in chunks and can resume after a failure.
- **Handlers and DI**: class-based handlers, handler flags, and dependency injection of `bot`, `state` and `event`.
- **Utilities**: keyboard builder, text formatting builders (bold, italic, code, quote, links, mentions), i18n via gettext, `ChatActionSender`, `MediaGroupBuilder`, deep links, WebApp `initData` validation, `CallbackAnswerMiddleware`.
- **Typing**: `py.typed`, mypy strict, Pydantic v2 models.

### Routers and filters

```python
from maxogram.dispatcher.router import Router
from maxogram.filters import Command

main_router = Router(name="main")
admin_router = Router(name="admin")
main_router.include_router(admin_router)


@main_router.message_created(Command("start"))
async def cmd_start(event, bot, command, **kwargs):
    ...
```

### Middleware

```python
from maxogram.dispatcher.middlewares.base import BaseMiddleware


class LogMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        print(f"Event: {event}")
        return await handler(event, data)


router.message_created.outer_middleware.register(LogMiddleware())
```

`outer_middleware` runs before filters, `inner_middleware` runs after filters and right before the handler.

### FSM

```python
from maxogram.fsm.context import FSMContext
from maxogram.fsm.state import State, StatesGroup


class Form(StatesGroup):
    name = State()
    age = State()


@router.message_created()
async def ask_name(event, bot, state: FSMContext, **kwargs):
    await state.set_state(Form.name)
    ...
```

### Webhook

Max accepts webhooks only over `https://` on port 443 (otherwise `ValueError` is raised). Max sends the `secret`
(5-256 characters, `A-Z a-z 0-9 _ -`) in the `X-Max-Bot-Api-Secret` header; on a mismatch the handler responds with 401.

```python
import os

from maxogram.webhook import WebhookManager

manager = WebhookManager(dp, bot, secret=os.environ["MAX_WEBHOOK_SECRET"])
manager.run("https://example.com/webhook")
```

Long polling is meant for development: per the Max documentation it is not intended for production use,
and the `bot_admin_permissions_changed` event is delivered through webhook only.

### Comments and bot commands

API methods are called via `bot(...)`:

```python
from maxogram.methods.bot import EditMyCommands
from maxogram.methods.comment import GetComments
from maxogram.types.user import BotCommand

await bot(EditMyCommands(commands=[BotCommand(name="start", description="Start")]))
comments = await bot(GetComments(message_id="mid.123", count=20))
```

New comments arrive as the `comment_created` event (`@router.comment_created()`).

## Compatibility

- **Max Bot API v0.0.34** ([dev.max.ru](https://dev.max.ru/), November 2026). See the [CHANGELOG](CHANGELOG.md) for what changed since 1.1.0.
- Python 3.11, 3.12, 3.13 (tested in CI).
- Since 19 July 2026 the default API host is `https://platform-api2.max.ru` (`MaxAPIServer.base_url`).

### Russian Trusted Root CA

The API host uses a certificate issued by the Russian Ministry of Digital Development ("Russian Trusted Root CA"),
which is missing from the trust store of many systems (for example Ubuntu and Debian). By default `AiohttpSession`
trusts the system store, `certifi` and the root certificate bundled with the library. The trust applies only inside
maxogram's session and does not change global `ssl` settings. Note that within the session this root is trusted for
**all** HTTPS requests maxogram makes (API calls, file uploads, downloads by URL such as `URLInputFile`), not only for Max.

To be stricter, pass your own `ssl_context`. It replaces the default trust entirely, so add the Russian root to it yourself:

```python
import os
import ssl

from maxogram.client.bot import Bot
from maxogram.client.session.aiohttp import AiohttpSession

context = ssl.create_default_context(cafile="/path/to/ca-bundle.pem")
bot = Bot(token=os.environ["MAX_BOT_TOKEN"], session=AiohttpSession(ssl_context=context))
```

To use another host: `AiohttpSession(api=MaxAPIServer(base_url=...))`. Details are in `src/maxogram/client/README.md`.

## Development

`schema-diff` compares the Max Bot API OpenAPI schema with the library code and reports new, removed and changed methods:

```bash
poetry run schema-diff                                  # compare with the current schema
poetry run schema-diff --schema path/to/openapi.json    # use a local schema file
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow.

## Documentation

- [Quickstart guide](docs/quickstart.md) (in Russian)
- [Architecture](docs/architecture.md) (in Russian)
- [Examples](examples/)
- [Max Bot API](https://dev.max.ru/)
- [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
