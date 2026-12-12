"""Методы callback — /answers."""

from __future__ import annotations

import warnings
from typing import ClassVar, Self

from pydantic import model_validator

from maxogram.methods.base import MaxMethod
from maxogram.types.constructor import ConstructedMessageBody
from maxogram.types.keyboard import Keyboard
from maxogram.types.message import NewMessageBody
from maxogram.types.misc import SimpleQueryResult


class AnswerOnCallback(MaxMethod["SimpleQueryResult"]):
    """POST /answers — Ответ на callback.

    ``disable_link_preview`` (query, добавлен в API в августе 2026) — если ``True``,
    сервер не генерирует превью ссылок в тексте.
    """

    __api_path__: ClassVar[str] = "/answers"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SimpleQueryResult
    __query_params__: ClassVar[frozenset[str]] = frozenset(
        {"callback_id", "disable_link_preview"},
    )

    callback_id: str
    message: NewMessageBody | None = None
    notification: str | None = None
    disable_link_preview: bool | None = None


class Construct(MaxMethod["SimpleQueryResult"]):
    """POST /answers/constructor — Ответ конструктора.

    Устарело: метода нет в Max Bot API v0.0.34 (ни в документации, ни в схеме,
    ни в официальных SDK). При создании выдаётся ``DeprecationWarning``.
    """

    __api_path__: ClassVar[str] = "/answers/constructor"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SimpleQueryResult
    __query_params__: ClassVar[frozenset[str]] = frozenset({"session_id"})

    session_id: str
    messages: list[ConstructedMessageBody] | None = None
    allow_user_input: bool = False
    hint: str | None = None
    data: str | None = None
    keyboard: Keyboard | None = None
    placeholder: str | None = None

    @model_validator(mode="after")
    def _warn_deprecated(self) -> Self:
        """Предупредить, что метода нет в API v0.0.34."""
        # stacklevel=3: валидатор -> BaseModel.__init__ -> код пользователя
        warnings.warn(
            "Construct (POST /answers/constructor) отсутствует в Max Bot API v0.0.34 "
            "и будет удалён.",
            DeprecationWarning,
            stacklevel=3,
        )
        return self
