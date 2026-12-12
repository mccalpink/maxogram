"""Типы обновлений (updates) Max API — 22 типа (19 по схеме v0.0.34 + 3 устаревших)."""

from __future__ import annotations

import logging
from typing import Annotated, Any, Literal, Union

from pydantic import (
    Field,
    TypeAdapter,
    ValidationError,
    ValidatorFunctionWrapHandler,
    field_validator,
)
from pydantic.functional_validators import WrapValidator

from maxogram.enums import ChatAdminPermission
from maxogram.types._tolerant import update_type_scope
from maxogram.types.base import MaxObject
from maxogram.types.callback import Callback
from maxogram.types.message import Message
from maxogram.types.user import User

logger = logging.getLogger(__name__)


def describe_validation_error(exc: ValidationError) -> str:
    """Кратко описать первую ошибку валидации как ``loc: msg`` — без входных значений."""
    first = exc.errors()[0]
    loc = ".".join(str(part) for part in first["loc"])
    return f"{loc}: {first['msg']}"


class MessageCreatedUpdate(MaxObject):
    """Update: новое сообщение."""

    update_type: Literal["message_created"] = "message_created"
    timestamp: int
    message: Message
    user_locale: str | None = None


class MessageCallbackUpdate(MaxObject):
    """Update: нажатие inline-кнопки."""

    update_type: Literal["message_callback"] = "message_callback"
    timestamp: int
    callback: Callback
    message: Message | None = None
    user_locale: str | None = None


class MessageEditedUpdate(MaxObject):
    """Update: сообщение отредактировано."""

    update_type: Literal["message_edited"] = "message_edited"
    timestamp: int
    message: Message
    user_locale: str | None = None


class MessageRemovedUpdate(MaxObject):
    """Update: сообщение удалено."""

    update_type: Literal["message_removed"] = "message_removed"
    timestamp: int
    message_id: str
    chat_id: int | None = None
    user_id: int | None = None
    user_locale: str | None = None


class MessageChatCreatedUpdate(MaxObject):
    """Update: создан чат через ChatButton.

    Устарело: нет в API v0.0.34 (удалён из схемы), разбор оставлен для совместимости.
    """

    update_type: Literal["message_chat_created"] = "message_chat_created"
    timestamp: int
    chat: dict[str, object]
    message_id: str | None = None
    start_payload: str | None = None
    user_locale: str | None = None


class MessageConstructionRequestUpdate(MaxObject):
    """Update: запрос конструктора сообщений.

    Устарело: нет в API v0.0.34 (удалён из схемы), разбор оставлен для совместимости.
    """

    update_type: Literal["message_construction_request"] = "message_construction_request"
    timestamp: int
    user: User
    session_id: str
    data: str | None = None
    input: str | None = None
    user_locale: str | None = None


class MessageConstructedUpdate(MaxObject):
    """Update: конструктор завершил работу.

    Устарело: нет в API v0.0.34 (удалён из схемы), разбор оставлен для совместимости.
    """

    update_type: Literal["message_constructed"] = "message_constructed"
    timestamp: int
    session_id: str
    message: Message | None = None
    user_locale: str | None = None


class BotStartedUpdate(MaxObject):
    """Update: пользователь начал диалог с ботом."""

    update_type: Literal["bot_started"] = "bot_started"
    timestamp: int
    chat_id: int
    user: User
    payload: str | None = None
    user_locale: str | None = None


class BotAddedUpdate(MaxObject):
    """Update: бот добавлен в чат.

    С ноября 2026 API не присылает `user` — поле может быть `None`.
    """

    update_type: Literal["bot_added"] = "bot_added"
    timestamp: int
    chat_id: int
    user: User | None = None
    is_channel: bool = False
    user_locale: str | None = None


class BotRemovedUpdate(MaxObject):
    """Update: бот удалён из чата.

    В схеме v0.0.34 `user` обязателен, но, как и у `bot_added`, API может его не прислать —
    поле может быть `None`.
    """

    update_type: Literal["bot_removed"] = "bot_removed"
    timestamp: int
    chat_id: int
    user: User | None = None
    is_channel: bool = False
    user_locale: str | None = None


class UserAddedUpdate(MaxObject):
    """Update: пользователь добавлен в чат."""

    update_type: Literal["user_added"] = "user_added"
    timestamp: int
    chat_id: int
    user: User
    is_channel: bool = False
    inviter_id: int | None = None
    user_locale: str | None = None


class UserRemovedUpdate(MaxObject):
    """Update: пользователь удалён из чата."""

    update_type: Literal["user_removed"] = "user_removed"
    timestamp: int
    chat_id: int
    user: User
    is_channel: bool = False
    admin_id: int | None = None
    user_locale: str | None = None


class ChatTitleChangedUpdate(MaxObject):
    """Update: изменено название чата."""

    update_type: Literal["chat_title_changed"] = "chat_title_changed"
    timestamp: int
    chat_id: int
    user: User
    title: str
    user_locale: str | None = None


class CommentCreatedUpdate(MaxObject):
    """Update: создан комментарий к посту канала."""

    update_type: Literal["comment_created"] = "comment_created"
    timestamp: int
    message: Message


class CommentEditedUpdate(MaxObject):
    """Update: комментарий к посту канала отредактирован."""

    update_type: Literal["comment_edited"] = "comment_edited"
    timestamp: int
    message: Message


class CommentRemovedUpdate(MaxObject):
    """Update: комментарий к посту канала удалён."""

    update_type: Literal["comment_removed"] = "comment_removed"
    timestamp: int
    message_id: str
    chat_id: int
    post_id: str
    user_id: int


class BotStoppedUpdate(MaxObject):
    """Update: пользователь остановил бота."""

    update_type: Literal["bot_stopped"] = "bot_stopped"
    timestamp: int
    chat_id: int
    user: User
    user_locale: str | None = None


class DialogClearedUpdate(MaxObject):
    """Update: пользователь очистил историю диалога."""

    update_type: Literal["dialog_cleared"] = "dialog_cleared"
    timestamp: int
    chat_id: int
    user: User
    user_locale: str | None = None


class DialogRemovedUpdate(MaxObject):
    """Update: пользователь удалил диалог."""

    update_type: Literal["dialog_removed"] = "dialog_removed"
    timestamp: int
    chat_id: int
    user: User
    user_locale: str | None = None


class DialogMutedUpdate(MaxObject):
    """Update: пользователь отключил уведомления диалога."""

    update_type: Literal["dialog_muted"] = "dialog_muted"
    timestamp: int
    chat_id: int
    user: User
    muted_until: int
    user_locale: str | None = None


class DialogUnmutedUpdate(MaxObject):
    """Update: пользователь включил уведомления диалога."""

    update_type: Literal["dialog_unmuted"] = "dialog_unmuted"
    timestamp: int
    chat_id: int
    user: User
    user_locale: str | None = None


class BotAdminPermissionsChangedUpdate(MaxObject):
    """Update: изменились права администратора бота."""

    update_type: Literal["bot_admin_permissions_changed"] = "bot_admin_permissions_changed"
    timestamp: int
    chat_id: int
    user_id: int
    bot_id: int
    is_channel: bool
    is_admin: bool
    permissions: list[ChatAdminPermission | str] | None = None


def _scope_update_type(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
    """Запомнить ``update_type`` на время разбора: он попадает в логи неизвестных вложений."""
    update_type = value.get("update_type") if isinstance(value, dict) else None
    with update_type_scope(update_type if isinstance(update_type, str) else None):
        return handler(value)


Update = Annotated[
    Union[
        MessageCreatedUpdate,
        MessageCallbackUpdate,
        MessageEditedUpdate,
        MessageRemovedUpdate,
        MessageChatCreatedUpdate,
        MessageConstructionRequestUpdate,
        MessageConstructedUpdate,
        BotStartedUpdate,
        BotAddedUpdate,
        BotRemovedUpdate,
        UserAddedUpdate,
        UserRemovedUpdate,
        ChatTitleChangedUpdate,
        CommentCreatedUpdate,
        CommentEditedUpdate,
        CommentRemovedUpdate,
        BotStoppedUpdate,
        DialogClearedUpdate,
        DialogRemovedUpdate,
        DialogMutedUpdate,
        DialogUnmutedUpdate,
        BotAdminPermissionsChangedUpdate,
    ],
    Field(discriminator="update_type"),
    WrapValidator(_scope_update_type),
]


_update_adapter: TypeAdapter[Any] = TypeAdapter(Update)


class GetUpdatesResult(MaxObject):
    """Результат long polling (GET /updates).

    Каждый элемент `updates` разбирается отдельно: неизвестный `update_type`
    (WARNING) и невалидный апдейт (ERROR) пропускаются, остальные не страдают.
    Пропуск происходит при любом исключении разбора, а не только ``ValidationError``.
    В лог не попадают входные данные (тексты, имена) — только тип, место и причина.
    `marker` сохраняется всегда.
    """

    updates: list[Update]
    marker: int | None = None

    @field_validator("updates", mode="before")
    @classmethod
    def _parse_updates_tolerantly(cls, value: Any) -> Any:
        """Разобрать апдейты по одному, пропуская неизвестные и битые."""
        if not isinstance(value, list):
            return value
        parsed: list[Any] = []
        for item in value:
            if isinstance(item, MaxObject):
                parsed.append(item)  # уже готовый объект (например, собран вручную)
                continue
            if not isinstance(item, dict):
                logger.error("Update пропущен: ожидался объект, получен %s", type(item).__name__)
                continue
            update_type = item.get("update_type")
            try:
                parsed.append(_update_adapter.validate_python(item))
            except ValidationError as exc:
                first = exc.errors()[0]
                if first["type"] == "union_tag_invalid":
                    logger.warning("Неизвестный update_type %r — update пропущен", update_type)
                else:
                    logger.error(
                        "Update %r пропущен: невалиден (%s)",
                        update_type,
                        describe_validation_error(exc),
                    )
            except Exception as exc:  # одно событие не должно валить всю пачку
                logger.error(
                    # Только тип исключения: текст может содержать данные пользователя.
                    "Update %r пропущен: ошибка разбора (%s)",
                    update_type,
                    type(exc).__name__,
                )
        return parsed
