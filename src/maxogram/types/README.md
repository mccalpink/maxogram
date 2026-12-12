# types

Pydantic v2 модели данных Max Bot API (схема v0.0.34). Полное покрытие типов, которые API возвращает и принимает.

## Основные классы

| Класс | Описание |
|-------|----------|
| `MaxObject` | Базовый класс всех типов. Хранит ссылку на `Bot` для shortcuts |
| `Message`, `MessageBody`, `Recipient` | Сообщение, его тело (текст, вложения, разметка) и получатель (`Recipient.post_id` — пост канала) |
| `Chat`, `ChatMember`, `ChatAdmin`, `ChatAdminsList` | Чат, участник и администраторы с правами (11 значений `ChatAdminPermission`) |
| `ModifyMembersResult`, `FailedUserDetails` | Ответ добавления участников: `failed_user_ids`, `failed_user_details` |
| `User`, `UserWithPhoto`, `BotInfo` | Пользователь и бот (`first_name` обязателен, `last_name` необязателен) |
| `BotCommandsInfo`, `BotCommandsPatch` | Команды бота (`PATCH /me/commands`, не более 32) |
| `Callback`, `CallbackAnswer` | Callback-запрос и ответ на него |
| `Update` (discriminated union) | Входящее обновление: 22 подтипа по `update_type` (19 по схеме + 3 устаревших) |
| `Attachment` (union) | Вложение: `image`, видео, аудио, файл, стикер, контакт, геолокация, клавиатура, share |
| `VideoThumbnail`, `VideoUrls`, `VideoAttachmentDetails` | Превью видео (`{url}`), ссылки `mp4_1080`…`mp4_144`/`hls`, ответ `GET /videos/{videoToken}` |
| `Button` (union) | Кнопки: `callback`, `link`, `request_contact`, `request_geo_location`, `message`, `open_app`, `clipboard`, устаревшая `chat` |
| `Keyboard` | Inline-клавиатура (ряды кнопок) |
| `MarkupElement` (union) | Разметка: strong, emphasized, monospaced, strikethrough, underline, heading, highlighted, ссылка, упоминание, `QuoteMarkup` (цитата) |
| `CommentMessage`, `CommentMessageBody`, `CommentMessageList`, `CommentLinkedMessage`, `NewCommentBody`, `SendCommentResult` | Комментарии к постам каналов (`comment.py`) |
| `Subscription`, `SubscriptionRequestBody` | Webhook-подписка (`secret`; `update_types` необязателен; `version` устарел) |
| `SimpleQueryResult` | Результат простых операций; `code` — код ошибки при `success: false` (HTTP 200) |
| `UploadEndpoint`, `UploadedInfo` | URL загрузки (`token` для video/audio приходит сразу) и ответ сервера загрузки; `UploadedFileInfo` — прежнее имя (алиас) |

## События (`Update`)

19 типов по схеме:

| Группа | `update_type` |
|--------|---------------|
| Сообщения | `message_created`, `message_callback`, `message_edited`, `message_removed` |
| Бот и чат | `bot_started`, `bot_added`, `bot_removed`, `user_added`, `user_removed`, `chat_title_changed` |
| Комментарии | `comment_created`, `comment_edited`, `comment_removed` |
| Диалоги и права | `bot_stopped`, `dialog_cleared`, `dialog_removed`, `dialog_muted`, `dialog_unmuted`, `bot_admin_permissions_changed` |

Устаревшие (нет в схеме v0.0.34, разбор сохранён): `message_chat_created`, `message_construction_request`, `message_constructed`.

Имена классов — `<Тип>Update` (`BotAddedUpdate`, `CommentCreatedUpdate`, `DialogMutedUpdate` и т. д.); прежние имена не переименовывались. `bot_added.user` больше не приходит (`User | None`); у `user_added`/`user_removed` есть `is_channel`. `bot_admin_permissions_changed` доставляется только через webhook, не через long polling.

## Использование

```python
from maxogram.types import Message, CallbackButton, Keyboard

# Типы создаются автоматически при получении update от API.
# Ручное создание — для отправки:

button = CallbackButton(text="Нажми", payload="action:1")
keyboard = Keyboard(buttons=[[button]])
```

```python
from maxogram.types import Update, MessageCreatedUpdate

# Discriminated union — Pydantic автоматически выбирает подтип:
data = {"update_type": "message_created", "timestamp": 123, "message": {...}}
update = Update.model_validate(data)  # -> MessageCreatedUpdate
```

## Совместимость и устойчивость разбора

- **`User.name` (D5).** В схеме v0.0.34 поля `name` нет, есть `first_name` (обязательно) и `last_name`. `name` остаётся `str` для совместимости: если API его не прислал, он собирается из `first_name` + `last_name`; если пришёл старый формат только с `name`, то `first_name = name`. `last_activity_time` может быть `None`.
- **Пачка long polling (D4).** `GetUpdatesResult` разбирает `updates` по одному: неизвестный `update_type` пропускается с `WARNING`, невалидный апдейт — с `ERROR` (тип и поле), остальные события пачки не страдают; `marker` сохраняется всегда. Одно новое или битое событие больше не валит весь `GET /updates`.
- **Неизвестные вложения, кнопки и разметка (R2).** Неизвестный `type` внутри сообщения разбирается в `UnknownAttachment` / `UnknownButton` / `UnknownMarkup` (сохраняют `type` и сырые поля в `model_extra`), остальное сообщение цело; в лог — один `WARNING` на тип («unknown attachment type 'x' in message_created»). Ошибка внутри известного типа по-прежнему `ValidationError`. Неизвестное право администратора остаётся строкой в `permissions`; `BotRemovedUpdate.user` необязателен.
- **`CallbackButton.intent`** устарел: по умолчанию `None` и в запрос не попадает; явная передача — `DeprecationWarning`. `ChatButton` и `UpdateType.MESSAGE_CHAT_CREATED`/`MESSAGE_CONSTRUCTION_REQUEST`/`MESSAGE_CONSTRUCTED` — устаревшие (удаление в 2.0), `BotPatch` — заменён `BotCommandsPatch`.
- **Вложение-картинка** имеет `type: "image"` (в API нет `photo`).

## Архитектура

- **`MaxObject`** — базовый класс с `extra="allow"` (forward-compatibility с новыми полями API) и рекурсивным `set_bot()` для shortcuts (`message.answer()`)
- **Discriminated unions** — `Update`, `Attachment`, `Button` используют Pydantic discriminator для автоматического выбора подтипа
- **Alias-маппинг** — Python snake_case поля маппятся на camelCase API через `alias`
- Модели разделены по файлам: `message.py`, `chat.py`, `user.py`, `update.py`, `attachment.py`, `button.py`, `keyboard.py`, `markup.py`, `callback.py`, `comment.py`, `upload.py`, `subscription.py`, `misc.py`

## Ссылки

- [Max Bot API — типы данных](https://dev.max.ru/docs-api)
- Связанные модули: `methods/` (используют типы как `__returning__`), `client/` (Bot propagates `set_bot`)
