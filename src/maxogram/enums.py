"""Перечисления Max Bot API."""

from enum import StrEnum

__all__ = [
    "AttachmentType",
    "ChatAdminPermission",
    "ChatStatus",
    "ChatType",
    "Intent",
    "MessageLinkType",
    "SenderAction",
    "TextFormat",
    "UpdateType",
    "UploadType",
]


class ChatType(StrEnum):
    """Тип чата в Max."""

    DIALOG = "dialog"
    """Личная переписка (1-на-1)."""
    CHAT = "chat"
    """Групповой чат."""
    CHANNEL = "channel"
    """Канал."""


class ChatStatus(StrEnum):
    """Статус чата."""

    ACTIVE = "active"
    """Активный."""
    REMOVED = "removed"
    """Удалён."""
    LEFT = "left"
    """Бот покинул чат."""
    CLOSED = "closed"
    """Закрыт."""
    SUSPENDED = "suspended"
    """Заблокирован."""


class SenderAction(StrEnum):
    """Действие бота (typing indicator и т.п.)."""

    TYPING_ON = "typing_on"
    """Бот печатает."""
    SENDING_PHOTO = "sending_photo"
    """Бот отправляет фото."""
    SENDING_VIDEO = "sending_video"
    """Бот отправляет видео."""
    SENDING_AUDIO = "sending_audio"
    """Бот отправляет аудио."""
    SENDING_FILE = "sending_file"
    """Бот отправляет файл."""
    MARK_SEEN = "mark_seen"
    """Бот прочитал сообщение."""


class Intent(StrEnum):
    """Визуальный стиль кнопки."""

    POSITIVE = "positive"
    """Позитивный (зелёный)."""
    NEGATIVE = "negative"
    """Негативный (красный)."""
    DEFAULT = "default"
    """Обычный."""


class AttachmentType(StrEnum):
    """Тип вложения."""

    IMAGE = "image"
    """Изображение (значение в API — ``image``)."""
    PHOTO = "image"
    """Устарело: алиас ``IMAGE`` (то же значение ``image``)."""
    VIDEO = "video"
    AUDIO = "audio"
    FILE = "file"
    STICKER = "sticker"
    CONTACT = "contact"
    SHARE = "share"
    LOCATION = "location"
    INLINE_KEYBOARD = "inline_keyboard"


class UpdateType(StrEnum):
    """Тип обновления (события): 19 типов схемы Max Bot API v0.0.34 + 3 устаревших."""

    MESSAGE_CREATED = "message_created"
    """Новое сообщение."""
    MESSAGE_CALLBACK = "message_callback"
    """Нажатие inline-кнопки."""
    MESSAGE_EDITED = "message_edited"
    """Сообщение отредактировано."""
    MESSAGE_REMOVED = "message_removed"
    """Сообщение удалено."""
    MESSAGE_CHAT_CREATED = "message_chat_created"
    """Создан чат через ChatButton. Устарело: нет в API v0.0.34."""
    MESSAGE_CONSTRUCTION_REQUEST = "message_construction_request"
    """Запрос конструктора сообщений. Устарело: нет в API v0.0.34."""
    MESSAGE_CONSTRUCTED = "message_constructed"
    """Конструктор завершил работу. Устарело: нет в API v0.0.34."""
    BOT_STARTED = "bot_started"
    """Пользователь начал диалог с ботом."""
    BOT_ADDED = "bot_added"
    """Бот добавлен в чат."""
    BOT_REMOVED = "bot_removed"
    """Бот удалён из чата."""
    USER_ADDED = "user_added"
    """Пользователь добавлен в чат."""
    USER_REMOVED = "user_removed"
    """Пользователь удалён из чата."""
    CHAT_TITLE_CHANGED = "chat_title_changed"
    """Изменено название чата."""
    COMMENT_CREATED = "comment_created"
    """Создан комментарий к посту канала."""
    COMMENT_EDITED = "comment_edited"
    """Комментарий отредактирован."""
    COMMENT_REMOVED = "comment_removed"
    """Комментарий удалён."""
    BOT_STOPPED = "bot_stopped"
    """Пользователь остановил бота."""
    DIALOG_CLEARED = "dialog_cleared"
    """Пользователь очистил историю диалога."""
    DIALOG_REMOVED = "dialog_removed"
    """Пользователь удалил диалог."""
    DIALOG_MUTED = "dialog_muted"
    """Пользователь отключил уведомления диалога."""
    DIALOG_UNMUTED = "dialog_unmuted"
    """Пользователь включил уведомления диалога."""
    BOT_ADMIN_PERMISSIONS_CHANGED = "bot_admin_permissions_changed"
    """Изменились права администратора бота."""


class MessageLinkType(StrEnum):
    """Тип связи между сообщениями."""

    FORWARD = "forward"
    """Пересланное сообщение."""
    REPLY = "reply"
    """Ответ на сообщение."""


class TextFormat(StrEnum):
    """Формат текста сообщения."""

    MARKDOWN = "markdown"
    HTML = "html"


class UploadType(StrEnum):
    """Тип загружаемого файла."""

    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    FILE = "file"


class ChatAdminPermission(StrEnum):
    """Права администратора чата."""

    READ_ALL_MESSAGES = "read_all_messages"
    """Чтение всех сообщений."""
    ADD_REMOVE_MEMBERS = "add_remove_members"
    """Добавление/удаление участников."""
    ADD_ADMINS = "add_admins"
    """Назначение администраторов."""
    CHANGE_CHAT_INFO = "change_chat_info"
    """Изменение информации о чате."""
    PIN_MESSAGE = "pin_message"
    """Закрепление сообщений."""
    EDIT_LINK = "edit_link"
    """Изменение ссылки на чат."""
    WRITE = "write"
    """Написание сообщений."""
    EDIT = "edit"
    """Редактирование сообщений."""
    DELETE = "delete"
    """Удаление сообщений."""
    CAN_CALL = "can_call"
    """Возможность звонить."""
    VIEW_STATS = "view_stats"
    """Просмотр статистики."""
