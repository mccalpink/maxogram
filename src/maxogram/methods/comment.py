"""Методы комментариев к постам каналов — /messages/{messageId}/comments."""

from __future__ import annotations

from typing import ClassVar

from maxogram.enums import TextFormat
from maxogram.methods.base import MaxMethod
from maxogram.types.comment import CommentMessage, CommentMessageList, SendCommentResult
from maxogram.types.message import NewMessageLink
from maxogram.types.misc import SimpleQueryResult


class GetComments(MaxMethod["CommentMessageList"]):
    """GET /messages/{messageId}/comments — Получение комментариев к посту.

    Комментарии идут в обратном порядке: самый свежий — первым.
    """

    __api_path__: ClassVar[str] = "/messages/{messageId}/comments"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = CommentMessageList
    __query_params__: ClassVar[frozenset[str]] = frozenset(
        {"comment_ids", "before", "after", "count"},
    )
    __path_params__: ClassVar[dict[str, str]] = {"message_id": "messageId"}

    message_id: str
    comment_ids: list[str] | None = None
    before: int | None = None
    after: int | None = None
    count: int | None = None


class SendComment(MaxMethod["SendCommentResult"]):
    """POST /messages/{messageId}/comments — Отправка комментария к посту.

    Вложения в комментариях не допускаются (тело — `NewCommentBody`).
    """

    __api_path__: ClassVar[str] = "/messages/{messageId}/comments"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SendCommentResult
    __query_params__: ClassVar[frozenset[str]] = frozenset({"disable_link_preview"})
    __path_params__: ClassVar[dict[str, str]] = {"message_id": "messageId"}

    message_id: str
    disable_link_preview: bool | None = None
    text: str | None = None
    link: NewMessageLink | None = None
    format: TextFormat | None = None


class EditComment(MaxMethod["SimpleQueryResult"]):
    """PUT /messages/{messageId}/comments — Редактирование комментария."""

    __api_path__: ClassVar[str] = "/messages/{messageId}/comments"
    __http_method__: ClassVar[str] = "PUT"
    __returning__: ClassVar[type] = SimpleQueryResult
    __query_params__: ClassVar[frozenset[str]] = frozenset({"comment_id"})
    __path_params__: ClassVar[dict[str, str]] = {"message_id": "messageId"}

    message_id: str
    comment_id: str
    text: str | None = None
    link: NewMessageLink | None = None
    format: TextFormat | None = None


class DeleteComment(MaxMethod["SimpleQueryResult"]):
    """DELETE /messages/{messageId}/comments — Удаление комментария."""

    __api_path__: ClassVar[str] = "/messages/{messageId}/comments"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __query_params__: ClassVar[frozenset[str]] = frozenset({"comment_id"})
    __path_params__: ClassVar[dict[str, str]] = {"message_id": "messageId"}

    message_id: str
    comment_id: str


class GetComment(MaxMethod["CommentMessage"]):
    """GET /messages/{messageId}/comments/{commentId} — Комментарий по ID."""

    __api_path__: ClassVar[str] = "/messages/{messageId}/comments/{commentId}"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = CommentMessage
    __path_params__: ClassVar[dict[str, str]] = {
        "message_id": "messageId",
        "comment_id": "commentId",
    }

    message_id: str
    comment_id: str
