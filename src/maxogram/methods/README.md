# methods

Декларативные объекты API-методов Max Bot API (v0.0.34). Каждый метод — Pydantic-модель с метаданными для HTTP-запроса.

## Основные классы

| Класс | API endpoint | HTTP | Примечание |
|-------|-------------|------|------------|
| `MaxMethod[T]` | — | — | Базовый класс всех методов |
| `GetMyInfo` | `/me` | GET | Информация о боте |
| `EditMyCommands` | `/me/commands` | PATCH | Команды бота → `BotCommandsInfo` |
| `SendMessage` | `/messages` | POST | Отправка сообщения |
| `EditMessage` | `/messages` | PUT | Редактирование сообщения |
| `DeleteMessage` | `/messages` | DELETE | Удаление сообщения |
| `GetMessages` | `/messages` | GET | Список сообщений; `before`/`after` |
| `GetMessageById` | `/messages/{messageId}` | GET | Одно сообщение |
| `GetChat` | `/chats/{chatId}` | GET | Информация о чате |
| `EditChat` | `/chats/{chatId}` | PATCH | Правка чата, в т. ч. `description` |
| `SendAction` | `/chats/{chatId}/actions` | POST | Действие бота (typing и др.) |
| `LeaveChat` | `/chats/{chatId}/members/me` | DELETE | Выход бота из чата |
| `GetPinnedMessage`, `PinMessage`, `UnpinMessage` | `/chats/{chatId}/pin` | GET, PUT, DELETE | Закреплённое сообщение |
| `GetMembers` | `/chats/{chatId}/members` | GET | Участники чата |
| `AddMembers` | `/chats/{chatId}/members` | POST | Добавление участников → `ModifyMembersResult` (с 09.09.2026 возможности ограничены) |
| `RemoveMember` | `/chats/{chatId}/members` | DELETE | Удаление участника |
| `GetMembership` | `/chats/{chatId}/members/me` | GET | Членство бота |
| `GetAdmins` | `/chats/{chatId}/members/admins` | GET | Администраторы |
| `AddAdmins` | `/chats/{chatId}/members/admins` | POST | Назначение: `admins=[ChatAdmin(...)]` |
| `RemoveAdmin` | `/chats/{chatId}/members/admins/{userId}` | DELETE | Снятие прав администратора |
| `GetComments` | `/messages/{messageId}/comments` | GET | Комментарии к посту (`comment_ids`, `before`, `after`, `count`) |
| `SendComment` | `/messages/{messageId}/comments` | POST | Отправка комментария |
| `EditComment` | `/messages/{messageId}/comments` | PUT | Правка комментария (`comment_id` в query) |
| `DeleteComment` | `/messages/{messageId}/comments` | DELETE | Удаление комментария (`comment_id` в query) |
| `GetComment` | `/messages/{messageId}/comments/{commentId}` | GET | Один комментарий |
| `GetVideoAttachmentDetails` | `/videos/{videoToken}` | GET | Ссылки на воспроизведение, превью, размеры видео |
| `AnswerOnCallback` | `/answers` | POST | Ответ на callback; `disable_link_preview` |
| `GetUpdates` | `/updates` | GET | Long polling |
| `GetSubscriptions`, `Subscribe`, `Unsubscribe` | `/subscriptions` | GET, POST, DELETE | Webhook; `Subscribe(url, update_types=None, secret=None)` |
| `GetUploadUrl` | `/uploads` | POST | URL загрузки (+ `token` для video/audio) |

### Устаревшие методы

Остаются рабочими, но при создании выдают `DeprecationWarning` (удаление в 2.0). Запрос остаётся прежним.

| Класс | Endpoint | Причина |
|-------|----------|---------|
| `GetChats` | `GET /chats` | Не поддерживается с июня 2026 |
| `GetChatByLink` | `GET /chats/{chatLink}` | Нет в документации API |
| `DeleteChat` | `DELETE /chats/{chatId}` | Нет в документации API |
| `EditMyInfo` | `PATCH /me` | Заменён `EditMyCommands` (`/me/commands`) |
| `Construct` | `POST /answers/constructor` | Нет в схеме API и SDK |
| `GetMessages(from_=..., to=...)` | `GET /messages` | Параметры устарели; используйте `before`/`after` |
| `Subscribe(version=...)` | `POST /subscriptions` | Поля `version` нет в схеме |

`AddAdmins(user_ids=...)` — `ValueError`: API принимает только `admins` (список `ChatAdmin` с правами).

## Использование

```python
from maxogram.methods import SendMessage, GetChat

# Методы — чистые data-объекты. Выполняются через Bot:
method = SendMessage(chat_id=123, text="Привет!")
result = await bot(method)

# Или через shortcut:
result = await bot.send_message(chat_id=123, text="Привет!")
```

```python
from maxogram.methods import GetComments

# Комментарии к посту канала:
comments = await bot(GetComments(message_id="mid.abc", count=20))
```

```python
from maxogram.methods.base import MaxMethod

# Каждый метод определяет:
# __api_path__    — URL path ("/messages", "/chats/{chatId}")
# __http_method__ — GET, POST, PUT, PATCH, DELETE
# __returning__   — тип результата (Pydantic-модель)
# __query_params__ — поля для URL query string
# __path_params__  — поля для подстановки в URL path
```

## Архитектура

`MaxMethod[T]` наследует `MaxObject` и `Generic[T]`. Это чистый data-объект без логики выполнения HTTP-запроса. Вся логика разбора параметров (path, query, body) и выполнения запроса — в `BaseSession`.

Методы разделены по файлам: `bot.py`, `chat.py`, `message.py`, `member.py`, `pin.py`, `callback.py`, `comment.py`, `video.py`, `subscription.py`, `update.py`, `upload.py`.

## Ссылки

- [Max Bot API — методы](https://dev.max.ru/docs-api)
- Связанные модули: `types/` (возвращаемые типы), `client/session/` (выполнение запросов), `client/bot.py` (shortcut-методы)
