"""Типы кнопок Max API."""

from __future__ import annotations

import warnings
from typing import Annotated, Any, Literal, Union

from pydantic import Field

from maxogram.enums import Intent
from maxogram.types.base import MaxObject


class CallbackButton(MaxObject):
    """Кнопка с callback-данными.

    Поле ``intent`` устарело: в API v0.0.34 у кнопки нет визуального стиля.
    По умолчанию оно равно ``None`` и в запрос не попадает (тело собирается
    с ``exclude_none=True``); явная передача вызывает ``DeprecationWarning``.
    """

    type: Literal["callback"] = "callback"
    text: str
    payload: str
    intent: Intent | None = None
    """Устарело: в API v0.0.34 поля нет; по умолчанию не отправляется."""

    def model_post_init(self, context: Any, /) -> None:
        """Предупредить об устаревшем ``intent``, если он задан явно."""
        super().model_post_init(context)
        if self.intent is not None:
            warnings.warn(
                "CallbackButton.intent устарел: поля нет в API v0.0.34",
                DeprecationWarning,
                stacklevel=2,
            )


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

    Устарело: кнопки ``chat`` нет в API v0.0.34. Создание вызывает ``DeprecationWarning``.
    """

    type: Literal["chat"] = "chat"
    text: str
    chat_title: str | None = None
    chat_description: str | None = None
    start_payload: str | None = None
    uuid: int | None = None

    def model_post_init(self, context: Any, /) -> None:
        """Предупредить, что кнопка ``chat`` устарела."""
        super().model_post_init(context)
        warnings.warn(
            "ChatButton устарел: кнопки chat нет в API v0.0.34",
            DeprecationWarning,
            stacklevel=2,
        )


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
    ],
    Field(discriminator="type"),
]
