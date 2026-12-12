# client

HTTP-клиент для Max Bot API. Содержит `Bot` (фасад) и систему сессий (transport layer).

## Основные классы

| Класс | Описание |
|-------|----------|
| `Bot` | Главный фасад: хранит token, shortcut-методы для всех API endpoints (30 прежних + 8 новых: комментарии, команды, видео, снятие админа) |
| `BaseSession` | ABC для HTTP-сессий. Определяет контракт `make_request`, `check_response`, `stream_content` |
| `AiohttpSession` | Реализация сессии на aiohttp. Используется по умолчанию |
| `MaxAPIServer` | Конфигурация API-сервера (base URL: `https://platform-api2.max.ru`) |

## Использование

```python
from maxogram.client import Bot

bot = Bot(token="your_token")

# Shortcut-методы:
info = await bot.get_my_info()
await bot.send_message(chat_id=123, text="Привет!")
chat = await bot.get_chat(chat_id=456)

# Или через MaxMethod напрямую:
from maxogram.methods import SendMessage
result = await bot(SendMessage(chat_id=123, text="Привет!"))

# Async context manager:
async with Bot(token="your_token") as bot:
    await bot.send_message(chat_id=123, text="Привет!")
```

### Новые shortcut'ы

| Shortcut | Метод API |
|----------|-----------|
| `edit_my_commands(commands)` | `PATCH /me/commands` |
| `remove_admin(chat_id, user_id)` | `DELETE /chats/{chatId}/members/admins/{userId}` |
| `get_comments(message_id, *, comment_ids, before, after, count)` | `GET /messages/{messageId}/comments` |
| `send_comment(message_id, text, *, ...)` | `POST /messages/{messageId}/comments` |
| `edit_comment(message_id, comment_id, ...)` | `PUT /messages/{messageId}/comments` |
| `delete_comment(message_id, comment_id)` | `DELETE /messages/{messageId}/comments` |
| `get_comment(message_id, comment_id)` | `GET /messages/{messageId}/comments/{commentId}` |
| `get_video_attachment_details(video_token)` | `GET /videos/{videoToken}` |

Новые параметры существующих shortcut'ов: `add_admins(chat_id, admins)`, `edit_chat(..., description)`, `get_messages(..., before, after)`, `answer_on_callback(..., disable_link_preview)`, `subscribe(url, update_types=None, secret=None)`. Shortcut'ы устаревших методов (`get_chats`, `get_chat_by_link`, `delete_chat`, `edit_my_info`, `construct`) выдают `DeprecationWarning`.

### Домен и TLS (сертификат Минцифры)

С 19.07.2026 Max Bot API работает на `https://platform-api2.max.ru`; его сертификат выпущен УЦ Минцифры («Russian Trusted Root CA»), которого нет в системных хранилищах многих окружений (например, Ubuntu/Debian по умолчанию).

`AiohttpSession` по умолчанию доверяет **системному хранилищу + certifi + вшитому корню Минцифры** (`client/_certs.py`, SHA-256 `D2:6D:2D:02:…:CA:8E:CF:31`, действует до 2032). Контекст создаётся лениво один раз на сессию и применяется ко всем запросам этой сессии (API, загрузки, скачивания, в т. ч. через proxy); глобальный `ssl` процесса не затрагивается.

```python
import ssl
from maxogram.client import Bot
from maxogram.client.session.aiohttp import AiohttpSession

# Полная замена доверия (по умолчанию корень Минцифры НЕ добавляется):
ctx = ssl.create_default_context(cafile="/etc/ssl/my-ca-bundle.pem")
bot = Bot(token="your_token", session=AiohttpSession(ssl_context=ctx))
```

```python
# Кастомная сессия и сервер:
from maxogram.client.session.aiohttp import AiohttpSession
from maxogram.client.server import MaxAPIServer

bot = Bot(
    token="your_token",
    session=AiohttpSession(
        api=MaxAPIServer(base_url="https://custom-api.example.com"),
        timeout=30.0,
        proxy="http://proxy:3128",
        max_retries=3,
    ),
)
```

## Ошибки

- Решение принимается **по HTTP-статусу до разбора JSON**: 400/401/403/404/429 и ≥ 500 → `MaxBadRequestError`, `MaxUnauthorizedError`, `MaxForbiddenError`, `MaxNotFoundError`, `MaxTooManyRequestsError`, `MaxServerError` (все — подклассы `MaxAPIError`).
- Тело ошибки не JSON (HTML от прокси, 502, пустое) → всё равно исключение по статусу; `message` — начало текста тела, `code=None`.
- У исключений есть `.code` (может быть `None`) и `.message` (синоним `error_message`).
- HTTP 200 + `{"success": false, ...}` — **результат, не исключение**: проверяйте `result.success` / `result.code` (`SimpleQueryResult`).
- На 429 сессия повторяет запрос (`max_retries`, пауза по `retry_after`).

## Архитектура

```
Bot
 ├── token
 ├── session: BaseSession (default: AiohttpSession)
 │    ├── api: MaxAPIServer (base URL)
 │    ├── ssl_context (AiohttpSession): система + certifi + корень Минцифры
 │    ├── make_request() — выполнение HTTP-запроса
 │    ├── check_response() — статус → исключение; иначе парсинг JSON в __returning__
 │    └── stream_content() — потоковое скачивание файлов
 └── __call__(method) — Bot(method) → session(bot, method) → result.set_bot(bot)
```

- **Bot** — фасад. Создаёт `MaxMethod`, передаёт в `Session`, ставит `set_bot()` на результат для shortcuts
- **BaseSession** — абстракция transport layer. Позволяет заменить aiohttp на httpx, curl и т.д.
- **AiohttpSession** — реализация с lazy-init `ClientSession`, Authorization header, JSON body, SSL-контекст сессии
- **check_response** — маппинг HTTP-ошибок в типизированные исключения (`MaxAPIError` и подклассы)

## Ссылки

- [Max Bot API — авторизация](https://dev.max.ru/docs-api)
- Связанные модули: `methods/` (API-методы), `types/` (результаты), `exceptions.py` (ошибки)
