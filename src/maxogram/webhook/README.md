# webhook

Приём обновлений от Max через HTTP webhook. Включает handler для обработки запросов, менеджер lifecycle и IP-фильтрацию.

## Требования Max к webhook

| Требование | Что делает maxogram |
|------------|--------------------|
| Только HTTPS, порт 443, сертификат доверенного УЦ (самоподписанные нельзя, с 25.05.2026) | `WebhookManager` проверяет URL: не `https://` или порт ≠ 443 — `ValueError` |
| Ответ `200` в течение 30 с | Handler всегда отвечает 200 на известные и неизвестные события, кроме 400/401 |
| До 10 ретраев при неуспехе; **8 часов без 200 — Max отписывает бота** | Битое известное событие — 200 + лог (чтобы не копить ретраи); периодическая переподписка |
| `secret` (5–256 символов, `^[\w-]+$`) приходит в заголовке `X-Max-Bot-Api-Secret` каждого запроса | `WebhookManager(secret=...)` передаёт его в подписку, `WebhookHandler` сверяет заголовок через `hmac.compare_digest`; несовпадение или отсутствие — `401` |
| `update_types` — необязательный список подписок | По умолчанию — типы, на которые есть хендлеры (`dispatcher.resolve_used_update_types`), либо `allowed_updates` |

`bot_admin_permissions_changed` приходит только через webhook (long polling его не получает).

## Основные классы

| Класс | Описание |
|-------|----------|
| `WebhookHandler` | Aiohttp web handler: проверяет секрет, парсит JSON payload в `Update`, передаёт в `Dispatcher` |
| `WebhookManager` | Lifecycle менеджер: запуск сервера, подписка/отписка, auto-reconnect, graceful shutdown |
| `IPWhitelistMiddleware` | Aiohttp middleware для проверки IP-адреса запроса по whitelist |

## Использование

```python
from maxogram.client import Bot
from maxogram.dispatcher import Dispatcher
from maxogram.webhook import WebhookManager

dp = Dispatcher()
bot = Bot(token="your_token")

# Простой запуск (внешний URL — HTTPS:443, например reverse proxy перед портом 8080):
manager = WebhookManager(dp, bot, host="0.0.0.0", port=8080, secret="my_secret_123")
manager.run("https://example.com/webhook")
```

```python
# С IP-фильтрацией:
from maxogram.webhook.security import IPWhitelistMiddleware

ip_mw = IPWhitelistMiddleware.for_max()  # Известные IP Max
# или кастомный whitelist:
ip_mw = IPWhitelistMiddleware(trusted_ips=["10.0.0.0/8"])
```

```python
# Async запуск с настройками:
manager = WebhookManager(
    dp, bot,
    host="0.0.0.0",
    port=8080,
    path="/webhook",
    allowed_updates=["message_created", "message_callback"],
    secret="my_secret_123",
    resubscribe_interval=7.5 * 3600,  # Max отписывает через 8ч
    close_bot_session=True,
)
await manager.start("https://example.com/webhook")
```

## Архитектура

- **`WebhookHandler`** — принимает POST; если задан `secret`, сверяет `X-Max-Bot-Api-Secret` (401 при несовпадении); парсит JSON в discriminated union `Update` через Pydantic `TypeAdapter`, передаёт в `dispatcher.feed_update()`. Допустимые `update_type` берутся из `UpdateType` (19 типов схемы + 3 устаревших), поэтому список не нужно поддерживать вручную. Неизвестные `update_type` пропускаются с 200 OK, известное, но невалидное событие — 200 + ошибка в логе (чтобы Max не ретраил и не отписал webhook). 400 — только невалидный JSON или нет `update_type`
- **`WebhookManager`** — orchestration: проверяет URL, создаёт aiohttp app, запускает `AppRunner`, подписывается через `Subscribe(url, update_types, secret)`, запускает periodic resubscribe, graceful shutdown с отпиской. Неуспешная подписка при старте (`success: false`) — `MaxAPIError` (с `code`/`message`); в цикле переподписки ошибка только логируется, цикл продолжается
- **`IPWhitelistMiddleware`** — проверка IP по CIDR whitelist. Factory `for_max()` содержит известные IP Max. Поддержка `X-Forwarded-For` для reverse proxy

## Ссылки

- [Max Bot API — webhook (POST /subscriptions)](https://dev.max.ru/docs-api/methods/POST/subscriptions/)
- Связанные модули: `dispatcher/` (feed_update), `client/` (subscribe/unsubscribe), `polling/` (альтернативный transport)
