"""Типы комментариев к постам Max API (схема v0.0.34).

В отличие от обычных сообщений, у комментариев нет публичного url,
а тело содержит только текст и разметку (вложений нет).
"""

from __future__ import annotations

from maxogram.enums import MessageLinkType, TextFormat
from maxogram.types.base import MaxObject
from maxogram.types.markup import MarkupElement
from maxogram.types.message import MessageStat, NewMessageLink, Recipient
from maxogram.types.user import User


class CommentMessageBody(MaxObject):
    """Тело комментария: только текст и разметка, без вложений."""

    mid: str
    seq: int
    text: str | None = None
    markup: list[MarkupElement] | None = None


class CommentLinkedMessage(MaxObject):
    """Связанный комментарий (forward/reply); `message` — без вложений."""

    type: MessageLinkType
    sender: User | None = None
    chat_id: int | None = None
    message: CommentMessageBody


class CommentMessage(MaxObject):
    """Комментарий к посту в канале."""

    sender: User | None = None
    recipient: Recipient
    timestamp: int
    link: CommentLinkedMessage | None = None
    body: CommentMessageBody
    stat: MessageStat | None = None


class CommentMessageList(MaxObject):
    """Список комментариев."""

    messages: list[CommentMessage]


class NewCommentBody(MaxObject):
    """Тело нового комментария (для отправки); вложения не допускаются.

    По схеме длина текста — до 4000 символов.
    """

    text: str | None = None
    link: NewMessageLink | None = None
    format: TextFormat | None = None


class SendCommentResult(MaxObject):
    """Результат отправки комментария."""

    message: CommentMessage
