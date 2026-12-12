"""Типы кнопок Max API."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field, TypeAdapter

from maxogram.enums import Intent
from maxogram.types._tolerant import tolerant_union
from maxogram.types.base import MaxObject


class CallbackButton(MaxObject):
    """Кнопка с callback-данными.

    Поле ``intent`` устарело: в API v0.0.34 у кнопки нет визуального стиля.
    По умолчанию оно равно ``None`` и в запрос не попадает (тело собирается
    с ``exclude_none=True``); предупреждает об устаревании только билдер клавиатур
    (модель — ещё и тип ответа, поэтому при разборе она молчит).
    """

    type: Literal["callback"] = "callback"
    text: str
    payload: str
    intent: Intent | None = None
    """Устарело: в API v0.0.34 поля нет; по умолчанию не отправляется."""


class LinkButton(MaxObject):
    """Кнопка-ссылка."""

    type: Literal["link"] = "link"
    text: str
    url: str


class RequestContactButton(MaxObject):
    """Кнопка запроса контакта."""

    type: Literal["request_contact"] = "request_contact"
    text: str


class RequestGeoLocationButton(MaxObject):
    """Кнопка запроса геолокации."""

    type: Literal["request_geo_location"] = "request_geo_location"
    text: str
    quick: bool = False


class MessageButton(MaxObject):
    """Кнопка, по нажатию на которую от имени пользователя отправляется сообщение с её текстом."""

    type: Literal["message"] = "message"
    text: str


class OpenAppButton(MaxObject):
    """Кнопка, по нажатию на которую клиент открывает мини-приложение."""

    type: Literal["open_app"] = "open_app"
    text: str
    web_app: str
    payload: str | None = None
    contact_id: int | None = None


class ClipboardButton(MaxObject):
    """Кнопка, по нажатию на которую клиент копирует payload в буфер обмена."""

    type: Literal["clipboard"] = "clipboard"
    text: str
    payload: str


class ChatButton(MaxObject):
    """Кнопка создания чата.

    Устарело: кнопки ``chat`` нет в API v0.0.34. Модель не предупреждает
    (она же тип ответа); предупреждает билдер клавиатур.
    """

    type: Literal["chat"] = "chat"
    text: str
    chat_title: str | None = None
    chat_description: str | None = None
    start_payload: str | None = None
    uuid: int | None = None


class UnknownButton(MaxObject):
    """Кнопка неизвестного библиотеке типа.

    Сохраняет ``type`` и сырые поля (доступны через ``model_extra``): новый тип кнопки
    от Max не роняет сообщение целиком.
    """

    type: str


_KnownButton = Annotated[
    Union[
        CallbackButton,
        LinkButton,
        RequestContactButton,
        RequestGeoLocationButton,
        MessageButton,
        OpenAppButton,
        ClipboardButton,
        ChatButton,
    ],
    Field(discriminator="type"),
]

Button = Annotated[
    Union[
        CallbackButton,
        LinkButton,
        RequestContactButton,
        RequestGeoLocationButton,
        MessageButton,
        OpenAppButton,
        ClipboardButton,
        ChatButton,
        UnknownButton,
    ],
    tolerant_union(TypeAdapter(_KnownButton), UnknownButton, "button"),
]
"""Кнопка: известные типы — discriminated union по ``type``, прочие — ``UnknownButton``."""
