"""Типы разметки текста Max API."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field, TypeAdapter

from maxogram.types._tolerant import tolerant_union
from maxogram.types.base import MaxObject


class StrongMarkup(MaxObject):
    """Жирный текст."""

    type: Literal["strong"] = "strong"
    from_: int = Field(alias="from")
    length: int


class EmphasizedMarkup(MaxObject):
    """Курсив."""

    type: Literal["emphasized"] = "emphasized"
    from_: int = Field(alias="from")
    length: int


class MonospacedMarkup(MaxObject):
    """Моноширинный текст."""

    type: Literal["monospaced"] = "monospaced"
    from_: int = Field(alias="from")
    length: int


class LinkMarkup(MaxObject):
    """Ссылка в тексте."""

    type: Literal["link"] = "link"
    from_: int = Field(alias="from")
    length: int
    url: str


class StrikethroughMarkup(MaxObject):
    """Зачёркнутый текст."""

    type: Literal["strikethrough"] = "strikethrough"
    from_: int = Field(alias="from")
    length: int


class UnderlineMarkup(MaxObject):
    """Подчёркнутый текст."""

    type: Literal["underline"] = "underline"
    from_: int = Field(alias="from")
    length: int


class UserMentionMarkup(MaxObject):
    """Упоминание пользователя."""

    type: Literal["user_mention"] = "user_mention"
    from_: int = Field(alias="from")
    length: int
    user_link: str | None = None
    user_id: int | None = None


class HeadingMarkup(MaxObject):
    """Заголовок."""

    type: Literal["heading"] = "heading"
    from_: int = Field(alias="from")
    length: int


class HighlightedMarkup(MaxObject):
    """Выделенный текст."""

    type: Literal["highlighted"] = "highlighted"
    from_: int = Field(alias="from")
    length: int


class QuoteMarkup(MaxObject):
    """Цитата (блок цитирования)."""

    type: Literal["quote"] = "quote"
    from_: int = Field(alias="from")
    length: int


class UnknownMarkup(MaxObject):
    """Элемент разметки неизвестного библиотеке типа.

    Сохраняет ``type`` и сырые поля (доступны через ``model_extra``): новый тип разметки
    от Max не роняет сообщение целиком.
    """

    type: str
    from_: int | None = Field(default=None, alias="from")
    length: int | None = None


_KnownMarkupElement = Annotated[
    Union[
        StrongMarkup,
        EmphasizedMarkup,
        MonospacedMarkup,
        LinkMarkup,
        StrikethroughMarkup,
        UnderlineMarkup,
        UserMentionMarkup,
        HeadingMarkup,
        HighlightedMarkup,
        QuoteMarkup,
    ],
    Field(discriminator="type"),
]

MarkupElement = Annotated[
    Union[
        StrongMarkup,
        EmphasizedMarkup,
        MonospacedMarkup,
        LinkMarkup,
        StrikethroughMarkup,
        UnderlineMarkup,
        UserMentionMarkup,
        HeadingMarkup,
        HighlightedMarkup,
        QuoteMarkup,
        UnknownMarkup,
    ],
    tolerant_union(TypeAdapter(_KnownMarkupElement), UnknownMarkup, "markup"),
]
"""Разметка: известные типы — discriminated union по ``type``, прочие — ``UnknownMarkup``."""
