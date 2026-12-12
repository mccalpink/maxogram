# dispatcher

Маршрутизация событий, middleware pipeline и orchestration. Центральный модуль фреймворка.

## Основные классы

| Класс | Описание |
|-------|----------|
| `Dispatcher` | Корневой координатор: наследует `Router`, добавляет `feed_update()`, polling, startup/shutdown |
| `Router` | Маршрутизатор событий. Содержит observer для каждого из 19 типов событий Max API v0.0.34 (плюс 3 устаревших и `error`) |
| `MaxEventObserver` | Observer для одного типа события. Хранит хендлеры, фильтры, inner/outer middleware |
| `EventObserver` | Простой observer для lifecycle-событий (startup, shutdown) |
| `HandlerObject` | Обёртка хендлера с фильтрами, DI, флагами |
| `CallableObject` | DI-обёртка callable: интроспекция параметров, автоматическая фильтрация kwargs |
| `BaseMiddleware` | ABC для middleware (onion pattern) |

## Использование

```python
from maxogram.client import Bot
from maxogram.dispatcher import Dispatcher, Router

dp = Dispatcher()
router = Router()

@router.message_created(Command("start"))
async def on_start(message, bot):
    # для message_created хендлер получает Message, а не весь Update
    await bot.send_message(chat_id=message.recipient.chat_id, text="Привет!")

dp.include_router(router)
bot = Bot(token="your_token")
dp.run_polling(bot)
```

```python
# Middleware (onion pattern):
from maxogram.dispatcher.middlewares.base import BaseMiddleware

class LogMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        print(f"Event: {type(event).__name__}")
        return await handler(event, data)

router.message_created.middleware.register(LogMiddleware())  # inner; outer — .outer_middleware
```

```python
# Вложенные роутеры:
admin_router = Router(name="admin")
user_router = Router(name="user")
dp.include_routers(admin_router, user_router)
```

## Архитектура

```
Dispatcher (extends Router)
 ├── feed_update(bot, update) — точка входа для всех update
 ├── update observer → outer middleware → _listen_update → propagate_event
 ├── start_polling() / run_polling() — запуск long polling
 ├── workflow_data — глобальный контекст (dict-like доступ)
 └── Router tree
      ├── 22 MaxEventObserver (19 событий API v0.0.34 + 3 устаревших)
      ├── error observer — перехват ошибок из хендлеров
      ├── startup / shutdown EventObserver
      ├── sub_routers — дерево вложенных роутеров
      └── propagate_event() — рекурсивный обход дерева
```

- **Событие проходит:** `feed_update → outer middleware → _listen_update → propagate_event → observer.trigger → inner middleware → handler`
- **DI:** `CallableObject` анализирует сигнатуру callback и передаёт только объявленные параметры из `data`
- **Фильтры:** AND-логика. Фильтр может обогатить kwargs хендлера (вернув `dict`)
- **Встроенные outer middleware:** `ErrorsMiddleware` (перехват ошибок), `MaxContextMiddleware` (извлечение user/chat из update)

## События и observer'ы

Имя observer'а совпадает со значением `update_type`. Что получает хендлер, определяет `Dispatcher._EVENT_FIELD_MAP`; у остальных событий хендлер получает объект события целиком — соответствующий `*Update` (например, `BotStoppedUpdate`; оригинальный Update всегда доступен как `event_update`).

| Observer | Хендлер получает | Примечание |
|----------|------------------|------------|
| `message_created`, `message_edited` | `Message` | |
| `message_callback` | `Callback` | |
| `comment_created`, `comment_edited` | `Message` | новые: комментарий к посту канала (`update.message`) |
| `message_removed`, `bot_started`, `bot_added`, `bot_removed`, `user_added`, `user_removed`, `chat_title_changed` | `*Update` | |
| `comment_removed`, `bot_stopped`, `dialog_cleared`, `dialog_removed`, `dialog_muted`, `dialog_unmuted`, `bot_admin_permissions_changed` | `*Update` | новые в v0.0.34 (с `comment_created`/`comment_edited` — 9 новых observer'ов) |
| `message_constructed`, `message_construction_request`, `message_chat_created` | `*Update` | **устарели**: нет в API v0.0.34, оставлены для совместимости |
| `error` (`errors`) | `ErrorEvent` | перехват исключений из хендлеров |

Неизвестный `update_type` из ответа API пропускается с warning и не ломает пачку обновлений.

## Ссылки

- Связанные модули: `filters/` (фильтры), `handlers/` (class-based handlers), `fsm/` (FSM middleware), `polling/` (polling loop), `webhook/` (webhook handler)
