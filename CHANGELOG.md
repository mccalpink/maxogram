# Changelog

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/),
проект придерживается [Semantic Versioning](https://semver.org/lang/ru/).

## [Unreleased]

## [1.2.0] - 2026-12-12

Поддержка Max Bot API v0.0.34 (dev.max.ru, ноябрь 2026): [changelog API](https://dev.max.ru/docs-api/changelog-api/),
[OpenAPI-схема](https://github.com/max-messenger/api-schema). В 1.1.0 разбор реальных ответов
платформы мог падать, а один такой объект в пачке long polling зацикливал бота (marker не двигался) — это исправлено.

### Added

- Терпимый разбор неизвестного: новые типы `UnknownAttachment`, `UnknownButton`, `UnknownMarkup` — неизвестное вложение, кнопка или разметка больше не теряют всё сообщение.
- **Новый домен и сертификат Минцифры** — `MaxAPIServer.base_url` по умолчанию `https://platform-api2.max.ru` (с 19.07.2026 запросы идут туда). `AiohttpSession` по умолчанию доверяет системному хранилищу, `certifi` и вшитому корню «Russian Trusted Root CA» (Минцифры); доверие действует только внутри сессии maxogram, глобальный `ssl` не меняется, но корень Минцифры доверен для **всех** HTTPS-запросов этой сессии (API, загрузка файлов, скачивание по URL, в т. ч. `URLInputFile`), а не только для Max; кому нужно строже — свой `ssl_context`. Свой контекст: `AiohttpSession(ssl_context=...)` заменяет доверие целиком; другой хост — `AiohttpSession(api=MaxAPIServer(base_url=...))`
- **Комментарии к постам каналов** — методы `GetComments`, `SendComment`, `EditComment`, `DeleteComment`, `GetComment`; типы `CommentMessage`, `CommentMessageBody`, `CommentMessageList`, `CommentLinkedMessage`, `NewCommentBody`, `SendCommentResult`; `Recipient.post_id`
- **Команды бота** — метод `EditMyCommands` (`PATCH /me/commands`), типы `BotCommandsInfo`, `BotCommandsPatch`
- **Видео** — метод `GetVideoAttachmentDetails` (`GET /videos/{videoToken}`), типы `VideoThumbnail`, `VideoUrls`, `VideoAttachmentDetails`; `AudioAttachment.transcription`
- **Администраторы** — метод `RemoveAdmin`; типы `ChatAdmin`, `ChatAdminsList`, `ModifyMembersResult`, `FailedUserDetails`; `ChatMember.alias`; 5 новых прав `ChatAdminPermission`: `edit_link`, `edit`, `delete`, `can_call`, `view_stats` (всего 11)
- **9 новых событий** — `comment_created`, `comment_edited`, `comment_removed`, `bot_stopped`, `dialog_cleared`, `dialog_removed`, `dialog_muted`, `dialog_unmuted`, `bot_admin_permissions_changed` (последнее приходит только через webhook): классы `*Update`, значения `UpdateType`, observer'ы в `Router`, поддержка в `MaxContextMiddleware`; `is_channel` у `user_added`/`user_removed`
- **Webhook `secret`** — `Subscribe(secret=...)`, `WebhookManager(secret=...)`, `WebhookHandler(secret=...)`: Max присылает секрет в заголовке `X-Max-Bot-Api-Secret`, при несовпадении или отсутствии заголовка handler отвечает 401 (сравнение через `hmac.compare_digest`)
- **Ошибки** — у `MaxAPIError` и наследников поля `code` и `message`; `SimpleQueryResult.code` (HTTP 200 + `success: false` по-прежнему результат, а не исключение)
- **Кнопки** — `MessageButton`, `OpenAppButton`, `ClipboardButton`; в `InlineKeyboardBuilder` — `message_button()`, `open_app_button()`, `clipboard_button()`
- **Форматирование** — узел `Quote` (`QuoteMarkup`, в Markdown `> `, в HTML `<blockquote>`); `Heading` в HTML — `<h1>`; упоминание `max://user/<id>`
- **Shortcut'ы `Bot`** — `edit_my_commands`, `remove_admin`, `get_comments`, `send_comment`, `edit_comment`, `delete_comment`, `get_comment`, `get_video_attachment_details`; новые параметры `add_admins(admins)`, `edit_chat(description=...)`, `get_messages(before, after)`, `answer_on_callback(disable_link_preview=...)`, `subscribe(secret=...)`
- **Прочее в API** — `ChatPatch.description` (`EditChat`), `GetMessages.before`/`after`, `AnswerOnCallback.disable_link_preview`, `WebAppChat`, `WebAppInitData.ip`/`chat`, `WebAppUser.photo_url`, `StickerAttachmentPayload.url`, `ContactAttachmentPayload.max_info`, `UploadEndpoint.token`, `UploadedInfo` (`UploadedFileInfo` остаётся алиасом)

### Changed

- `permissions` в `ChatMember`, `ChatAdmin` и `BotAdminPermissionsChangedUpdate` — `list[ChatAdminPermission | str]`: новое право админа остаётся строкой и не роняет `get_members`/`get_admins`.
- `BotRemovedUpdate.user` необязателен, как у `bot_added`.
- Нижняя граница `pydantic` поднята до 2.6 (на 2.4–2.5 `SendMessage` не собирался).
- Исправлены пути, которые по документации Max уже не работали: `AddAdmins` / `Bot.add_admins` принимает `admins` (список `ChatAdmin` с правами) — API никогда не принимал `user_ids`, поэтому их передача теперь даёт `ValueError`; подписка на вебхук — только `https://` и порт 443 (иначе `ValueError`); типы файлов при загрузке: расширения `.webp`, `.svg`, `.avi`, `.flv`, `.wmv` загружаются как `file` (закрытый список форматов в доках Max), `.heic` — как `image`; `token` для video/audio берётся из ответа `POST /uploads`, а не сервера загрузки
- `User`: обязательны `first_name`, `is_bot`; `last_name` и `last_activity_time` необязательные. `User.name` сохранён для совместимости: если API его не прислал, собирается из `first_name`/`last_name`
- `Subscribe.update_types` необязателен; `AddMembers` возвращает `ModifyMembersResult` (с `failed_user_ids`, `failed_user_details`)
- `AttachmentType.IMAGE = "image"` (`PHOTO` — алиас того же значения); `VideoAttachment.thumbnail` — `VideoThumbnail`
- `CallbackButton.intent` по умолчанию не отправляется (в API v0.0.34 поля нет)
- `bot_added`: `user` теперь `User | None` (с ноября 2026 платформа его не присылает)
- Webhook: список принимаемых событий берётся из `UpdateType`; неуспешная подписка при старте — `MaxAPIError`
- Форматирование: `as_markdown` — подчёркнутый `++текст++`, выделенный `^^текст^^` (раньше `__` и `==`, а `__` в Max — жирный)

### Fixed

- Ошибка сервера загрузки (не 2xx) даёт `MaxAPIError`, а не «успех» с токеном из `POST /uploads`.
- Возобновляемая загрузка видео и аудио (`ResumableInputFile`): XML-ответ сервера не роняет загрузку, токен берётся из `UploadEndpoint.token`; без токена — ошибка, а не пустая строка.
- Разбор реальных ответов API: `User` без `name`, 11 прав администратора, видео с превью `{url}`, кнопки `message`/`open_app`/`clipboard`, разметка `quote`, 9 новых событий, `bot_added` без `user`
- Устойчивость long polling: неизвестный `update_type` пропускается (WARNING), битое событие — тоже (ERROR с типом), `marker` сохраняется и пачка не зацикливается
- Ответ с ошибкой не в JSON (HTML от прокси, 502/503) — исключение по HTTP-статусу, а не `ClientDecodeError`
- Webhook: битое событие известного типа — лог и ответ 200 (Max не ретраит и не отписывает бота)
- Загрузка видео и аудио: `KeyError` из-за отсутствия `token` в ответе сервера загрузки
- Загрузка картинок: токен берётся из `photos` ответа сервера загрузки (как в официальном Go SDK)
- Long polling: одно событие с любой ошибкой разбора (не только `ValidationError`) пропускается и не валит всю пачку
- Webhook: в логах нет данных пользователя (тела событий и их содержимого)
- Webhook: тело запроса, не являющееся JSON-объектом (массив, строка, число), — ответ 400, а не 500
- `Message.answer()` / `Message.reply()` для комментария к посту канала (`recipient.post_id`) отправляют комментарий через `send_comment`, а не новый пост в канал; вложения в таком ответе — `ValueError`
- Предупреждения об устаревших методах и параметрах указывают на код пользователя (`stacklevel`), а не на внутренности библиотеки
- initData мини-приложения с повторяющимися ключами считается невалидной (в доках каждый параметр ровно один раз)

### Deprecated

Всё ниже остаётся рабочим и будет удалено в 2.0. С `DeprecationWarning`:

- `GetChats` (с июня 2026 не поддерживается), `GetChatByLink`, `DeleteChat`, `EditMyInfo` (заменён `EditMyCommands`), `Construct` (`POST /answers/constructor`) и их shortcut'ы в `Bot`
- `GetMessages.from_` / `to` — используйте `before` / `after`
- кнопка `chat` в `InlineKeyboardBuilder` (в API её больше нет) и явная передача `intent` в билдере; `Subscribe.version`

Только пометка в docstring:

- `ChatButton` и `CallbackButton.intent` как модели (их разбирают из ответов API, поэтому сами модели не предупреждают; предупреждает билдер клавиатуры), `User.name`, `Message.constructor`, события `message_chat_created`, `message_construction_request`, `message_constructed` (нет в схеме с v0.0.33; разбор сохранён), `ContactAttachmentPayload.tam_info` (в схеме — `max_info`), `AttachmentType.PHOTO` (алиас `IMAGE`), `UploadedFileInfo` (алиас `UploadedInfo`), `Chat.chat_message_id`, `BotPatch`

Не реализовано: клиентский rate-limiter (30 rps), клиентская валидация границ полей (в т. ч. `limit` 1–1000 и `timeout` 0–90 в long polling).

## [1.1.0] - 2026-03-25

### Fixed

- **FilterObject awaitable для async callable-классов** — callable-экземпляры с `async def __call__` без наследования от `Filter` теперь корректно определяются как awaitable (#1)
- **outer_middleware на event observers** — `propagate_event()` теперь вызывает `wrap_outer_middleware`, outer middleware на `message_created`, `message_callback` и др. работают корректно (#3)
- **Типы event в документации** — исправлены все примеры: `MessageCreatedUpdate` → `Message`, `MessageCallbackUpdate` → `Callback` (#2)
- Отправка пустого `{}` тела для POST вместо `None` — исправлен 400 Empty request body при `answer_on_callback`
- Извлечение event-объектов из Update перед передачей в handlers
- 5 багов, найденных при тестировании MaxShop: утечка kwargs, парсинг ошибок API и др.
- 56 предупреждений ruff: неиспользуемые импорты, сортировка импортов, type-checking блоки

### Changed

- **BREAKING:** `Bot.send_message` и 12 других shortcut-методов — аргументы после первого позиционного стали keyword-only (`*`). Вызов `bot.send_message(chat_id, "текст")` теперь даёт `TypeError`, используйте `bot.send_message(chat_id, text="текст")` (#4)

### Added

- `drop_pending_updates` в polling, исправлен deep linking `startapp` → `start`

## [1.0.0] - 2026-03-22

### Added — Уникальные фичи Max

- **Message Constructor** — интерактивное конструирование сообщений (уникальная фича Max API)
- **Resumable Upload** — загрузка файлов до 4 GB чанками с возобновлением после сбоя

### Added — Расширения фреймворка

- **Scene** — высокоуровневый FSM для сложных диалогов (Scene, WizardScene, SceneRegistry)
- **I18n** — интернационализация через gettext (I18nMiddleware, LazyProxy)
- **Multi-bot** — поддержка нескольких ботов в одном Dispatcher
- **CallbackAnswerMiddleware** — автоответ на callback если хендлер не ответил
- **Request Middleware** — middleware на уровне HTTP-запросов (RetryMiddleware, LoggingMiddleware)

### Added — Утилиты

- **ChatActionSender** — автоматическая отправка typing/recording actions
- **MediaGroupBuilder** — групповая отправка медиа
- **Text Formatting** — Bold, Italic, Code, Link, Mention builders
- **Deep Linking** — create_start_link, encode_payload, decode_payload
- **WebApp Validation** — HMAC-SHA256 валидация initData

### Added — Storage

- **MongoStorage** — MongoDB-бэкенд для FSM (optional dependency: motor)

### Added — Инструменты

- **Schema Diff Tool** — CLI-инструмент сравнения OpenAPI schema с кодом (`poetry run schema-diff`)

## [0.1.0] - 2026-03-22

### Added

- **Webhook** — `WebhookHandler` (aiohttp), `WebhookManager` с auto-resubscribe (Max отписывает через 8ч)
- **Webhook Security** — `IPWhitelistMiddleware` с whitelist IP-подсетей Max
- **RedisStorage** — FSM storage на Redis для production-окружений
- **Расширенные фильтры** — `ChatTypeFilter`, `ContentTypeFilter`, `CallbackData`, `ExceptionTypeFilter`, `MagicData`
- **Class-based handlers** — `BaseHandler`, `MessageHandler`, `CallbackHandler`
- **Flags** — `FlagGenerator`, `get_flag`, `check_flag` для метаданных хендлеров
- **Media utils** — утилиты для работы с медиа-вложениями
- **Backoff** — `BackoffConfig` с exponential backoff для polling

### Fixed

- Исправлена утечка kwargs между хендлерами при `SkipHandler`
- Парсинг и хранение поля `code` в ошибках API
- Очистка мёртвого кода в session, исправлена сортировка импортов

## [0.0.1] - 2026-03-21

### Added

- **Types** — 96 Pydantic v2 моделей для всех сущностей Max Bot API (Message, Chat, User, Update, Attachment, Keyboard и др.)
- **Methods** — `MaxMethod[T]` и 30 типизированных методов API (messages, chats, members, callbacks, subscriptions, uploads, updates)
- **Client** — `Bot` с 30 shortcut-методами, `BaseSession` (ABC), `AiohttpSession`, `MaxAPIServer`
- **Exceptions** — иерархия исключений: `MaxError`, `MaxAPIError`, `NetworkError`, `TokenError`
- **Enums** — `ChatType`, `SenderAction`, `TextFormat`, `UploadType`, `AttachmentType` и др.
- **Dispatcher** — центральный координатор с feed_update, polling orchestration, workflow_data
- **Router** — дерево роутеров, 13 `MaxEventObserver` для всех типов событий Max API, propagation
- **Event system** — `EventObserver`, `MaxEventObserver` с фильтрами и middleware chain
- **Middleware** — `BaseMiddleware` (onion pattern), `MiddlewareManager`, `MaxContextMiddleware`, `ErrorsMiddleware`
- **Filters** — `Filter` (ABC), `Command` с `CommandObject`, `MagicFilter` (DSL)
- **FSM** — `State`, `StatesGroup`, `FSMContext`, `MemoryStorage`, `FSMContextMiddleware`
- **Polling** — long polling с exponential backoff, graceful shutdown, signal handling
- **DI** — `CallableObject`, `FilterObject`, `HandlerObject` для dependency injection
- **Keyboard** — `InlineKeyboardBuilder` с `button()`, `adjust()`, `as_attachment()`
- **Shortcuts** — `MessageCreatedUpdate.answer()`, `MessageCallbackUpdate.answer()`
- Интеграционные тесты, echo bot example
- Конфигурация: Poetry + PEP 621, ruff, mypy strict, pytest-asyncio, py.typed
