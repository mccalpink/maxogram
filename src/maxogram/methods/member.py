"""Методы участников чата — /chats/{chatId}/members."""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic import model_validator

from maxogram.methods.base import MaxMethod
from maxogram.types.chat import (
    ChatAdmin,
    ChatMember,
    ChatMembersList,
    ModifyMembersResult,
)
from maxogram.types.misc import SimpleQueryResult


class GetMembers(MaxMethod["ChatMembersList"]):
    """GET /chats/{chatId}/members — Список участников."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = ChatMembersList
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}
    __query_params__: ClassVar[frozenset[str]] = frozenset({"user_ids", "marker", "count"})

    chat_id: int
    user_ids: list[int] | None = None
    marker: int | None = None
    count: int | None = None


class AddMembers(MaxMethod["ModifyMembersResult"]):
    """POST /chats/{chatId}/members — Добавить участников.

    С 09.09.2026 работа метода ограничена платформой: добавить удаётся
    не всех пользователей. Ответ — ``ModifyMembersResult``: список
    ``failed_user_ids`` и причины в ``failed_user_details``.
    """

    __api_path__: ClassVar[str] = "/chats/{chatId}/members"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = ModifyMembersResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int
    user_ids: list[int]


class RemoveMember(MaxMethod["SimpleQueryResult"]):
    """DELETE /chats/{chatId}/members — Удалить участника."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}
    __query_params__: ClassVar[frozenset[str]] = frozenset({"user_id", "block"})

    chat_id: int
    user_id: int
    block: bool | None = None


class GetMembership(MaxMethod["ChatMember"]):
    """GET /chats/{chatId}/members/me — Членство бота."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members/me"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = ChatMember
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int


class GetAdmins(MaxMethod["ChatMembersList"]):
    """GET /chats/{chatId}/members/admins — Администраторы."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members/admins"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = ChatMembersList
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int


class AddAdmins(MaxMethod["SimpleQueryResult"]):
    """POST /chats/{chatId}/members/admins — Назначить администраторов.

    Тело запроса — ``{"admins": [ChatAdmin, ...]}``, у каждого администратора
    обязательны права (``permissions``). Прежнее поле ``user_ids`` API
    никогда не принимало, поэтому его передача — ``ValueError``.
    """

    __api_path__: ClassVar[str] = "/chats/{chatId}/members/admins"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId"}

    chat_id: int
    admins: list[ChatAdmin]

    @model_validator(mode="before")
    @classmethod
    def _reject_user_ids(cls, data: Any) -> Any:
        """Не даёт молча отправить в тело устаревшее поле ``user_ids``."""
        if isinstance(data, dict) and "user_ids" in data:
            raise ValueError(
                "API принимает admins: list[ChatAdmin] с правами; "
                "user_ids Max API никогда не поддерживал"
            )
        return data


class RemoveAdmin(MaxMethod["SimpleQueryResult"]):
    """DELETE /chats/{chatId}/members/admins/{userId} — Отозвать права администратора."""

    __api_path__: ClassVar[str] = "/chats/{chatId}/members/admins/{userId}"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __path_params__: ClassVar[dict[str, str]] = {"chat_id": "chatId", "user_id": "userId"}

    chat_id: int
    user_id: int
