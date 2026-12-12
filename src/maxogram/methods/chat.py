"""Методы Chat API — /chats."""

from __future__ import annotations

import warnings
from typing import ClassVar, Self

from pydantic import Field, model_validator

from maxogram.enums import SenderAction
from maxogram.methods.base import MaxMethod
from maxogram.types.chat import Chat, ChatList
from maxogram.types.misc import PhotoAttachmentRequestPayload, SimpleQueryResult


class GetChats(MaxMethod["ChatList"]):
    """GET /chats — Список чатов бота.

    Устарело: GET /chats не поддерживается API с июня 2026 (changelog Max Bot API).
    Список чатов бота собирается из событий (``bot_added`` и т. п.). Создание метода
    вызывает ``DeprecationWarning``; запрос остаётся прежним.
    """

    __api_path__: ClassVar[str] = "/chats"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = ChatList
    __query_params__: ClassVar[frozenset[str]] = frozenset({"count", "marker"})

    count: int | None = None
    marker: int | None = None

    @model_validator(mode="after")
    def _warn_deprecated(self) -> Self:
        """Предупредить, что метод не поддерживается API."""
        # stacklevel=3: валидатор -> BaseModel.__init__ -> код пользователя
        warnings.warn(
            "GetChats устарел: GET /chats не поддерживается Max Bot API с июня 2026; "
            "список чатов собирайте из событий (bot_added и т. п.)",
            DeprecationWarning,
            stacklevel=3,
        )
        return self


class GetChat(MaxMethod["Chat"]):
    """GET /chats/{chatId} — Информация о чате."""

    __api_path__: ClassVar[str] = "/chats/{chatId}"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = Chat
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int


class GetChatByLink(MaxMethod["Chat"]):
    """GET /chats/{chatLink} — Чат по публичной ссылке.

    Устарело: метода нет в Max Bot API v0.0.34. Создание вызывает
    ``DeprecationWarning``; запрос остаётся прежним.
    """

    __api_path__: ClassVar[str] = "/chats/{chatLink}"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = Chat
    __path_params__: ClassVar[dict[str, str]] = {"chat_link": "chatLink"}

    chat_link: str

    @model_validator(mode="after")
    def _warn_deprecated(self) -> Self:
        """Предупредить, что метода нет в API."""
        # stacklevel=3: валидатор -> BaseModel.__init__ -> код пользователя
        warnings.warn(
            "GetChatByLink устарел: метода нет в Max Bot API v0.0.34",
            DeprecationWarning,
            stacklevel=3,
        )
        return self


class EditChat(MaxMethod["Chat"]):
    """PATCH /chats/{chatId} — Редактирование чата.

    ``description`` — описание чата, до 16000 символов (с августа 2026); пустая строка
    удаляет описание, ``None`` — поле не отправляется.
    """

    __api_path__: ClassVar[str] = "/chats/{chatId}"
    __http_method__: ClassVar[str] = "PATCH"
    __returning__: ClassVar[type] = Chat
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int
    icon: PhotoAttachmentRequestPayload | None = None
    title: str | None = None
    description: str | None = Field(default=None, max_length=16000)
    pin: str | None = None
    notify: bool | None = None


class DeleteChat(MaxMethod["SimpleQueryResult"]):
    """DELETE /chats/{chatId} — Удаление чата.

    Устарело: метода нет в Max Bot API v0.0.34 (удалён и в официальных SDK). Создание
    вызывает ``DeprecationWarning``; запрос остаётся прежним.
    """

    __api_path__: ClassVar[str] = "/chats/{chatId}"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int

    @model_validator(mode="after")
    def _warn_deprecated(self) -> Self:
        """Предупредить, что метода нет в API."""
        # stacklevel=3: валидатор -> BaseModel.__init__ -> код пользователя
        warnings.warn(
            "DeleteChat устарел: метода нет в Max Bot API v0.0.34",
            DeprecationWarning,
            stacklevel=3,
        )
        return self


class SendAction(MaxMethod["SimpleQueryResult"]):
    """POST /chats/{chatId}/actions — Отправка действия в чат."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/actions"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int
    action: SenderAction


class LeaveChat(MaxMethod["SimpleQueryResult"]):
    """DELETE /chats/{chatId}/members/me — Выход бота из чата."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members/me"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int
