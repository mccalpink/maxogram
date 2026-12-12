"""Построитель inline-клавиатур для Max API."""

from __future__ import annotations

import warnings
from contextlib import contextmanager
from typing import TYPE_CHECKING

from maxogram.enums import Intent
from maxogram.types.attachment import InlineKeyboardAttachmentRequestWrapper
from maxogram.types.button import (
    Button,
    CallbackButton,
    ChatButton,
    ClipboardButton,
    LinkButton,
    MessageButton,
    OpenAppButton,
    RequestContactButton,
    RequestGeoLocationButton,
)
from maxogram.types.keyboard import InlineKeyboardAttachmentRequest

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["InlineKeyboardBuilder"]


@contextmanager
def _silence_model_deprecation() -> Iterator[None]:
    """Подавить ``DeprecationWarning`` самой модели кнопки.

    Билдер уже предупреждает сам (``stacklevel`` указывает на код пользователя),
    поэтому предупреждение модели, указывающее внутрь Pydantic, было бы дублем.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        yield


class InlineKeyboardBuilder:
    """Построитель inline-клавиатур для Max API.

    Пример::

        builder = InlineKeyboardBuilder()
        builder.button(text="Да", payload="yes")
        builder.button(text="Нет", payload="no")
        builder.adjust(2)  # 2 кнопки в ряд
        attachment = builder.as_attachment()
    """

    def __init__(self) -> None:
        self._buttons: list[Button] = []
        self._rows: list[list[Button]] | None = None

    def button(
        self,
        text: str,
        *,
        payload: str | None = None,
        intent: Intent | None = None,
        url: str | None = None,
        request_contact: bool = False,
        request_geo_location: bool = False,
        quick: bool = False,
        chat_title: str | None = None,
        chat_description: str | None = None,
        start_payload: str | None = None,
    ) -> InlineKeyboardBuilder:
        """Добавить кнопку. Тип определяется из параметров.

        Args:
            text: Текст кнопки.
            payload: Callback-данные (создаёт CallbackButton).
            intent: Устарело: в API v0.0.34 у кнопки нет визуального стиля
                (до 2026-12-12 был ``Intent``). По умолчанию не передаётся;
                явное значение вызывает ``DeprecationWarning``.
            url: URL ссылки (создаёт LinkButton).
            request_contact: Запросить контакт (создаёт RequestContactButton).
            request_geo_location: Запросить геолокацию (создаёт RequestGeoLocationButton).
            quick: Быстрая геолокация (только для RequestGeoLocationButton).
            chat_title: Устарело: кнопки ``chat`` нет в API v0.0.34
                (удалена 2026-12-12). Название чата (создаёт ChatButton);
                создание вызывает ``DeprecationWarning``.
            chat_description: Устарело вместе с ``chat_title``.
            start_payload: Устарело вместе с ``chat_title``.

        Returns:
            self для fluent API.

        Raises:
            ValueError: Если не удалось определить тип кнопки.

        Для кнопок message, open_app и clipboard см. :meth:`message_button`,
        :meth:`open_app_button` и :meth:`clipboard_button`.
        """
        btn: Button
        if url is not None:
            btn = LinkButton(text=text, url=url)
        elif request_contact:
            btn = RequestContactButton(text=text)
        elif request_geo_location:
            btn = RequestGeoLocationButton(text=text, quick=quick)
        elif chat_title is not None:
            warnings.warn(
                "Кнопка chat устарела: её нет в API v0.0.34 (удалена 2026-12-12)",
                DeprecationWarning,
                stacklevel=2,
            )
            with _silence_model_deprecation():
                btn = ChatButton(
                    text=text,
                    chat_title=chat_title,
                    chat_description=chat_description,
                    start_payload=start_payload,
                )
        elif payload is not None:
            if intent is None:
                btn = CallbackButton(text=text, payload=payload)
            else:
                warnings.warn(
                    "Параметр intent устарел: в API v0.0.34 у кнопки нет стиля "
                    "(удалён 2026-12-12)",
                    DeprecationWarning,
                    stacklevel=2,
                )
                with _silence_model_deprecation():
                    btn = CallbackButton(text=text, payload=payload, intent=intent)
        else:
            msg = (
                "Не удалось определить тип кнопки. "
                "Укажите payload, url, request_contact, "
                "request_geo_location или chat_title "
                "(для message, open_app и clipboard — отдельные методы)."
            )
            raise ValueError(msg)

        self._buttons.append(btn)
        return self

    def message_button(self, text: str) -> InlineKeyboardBuilder:
        """Добавить кнопку message.

        По нажатию клиент отправляет от имени пользователя сообщение с текстом кнопки.

        Args:
            text: Текст кнопки (он же текст отправляемого сообщения).

        Returns:
            self для fluent API.
        """
        self._buttons.append(MessageButton(text=text))
        return self

    def open_app_button(
        self,
        text: str,
        *,
        web_app: str,
        payload: str | None = None,
        contact_id: int | None = None,
    ) -> InlineKeyboardBuilder:
        """Добавить кнопку open_app (открытие мини-приложения).

        Args:
            text: Текст кнопки.
            web_app: Уникальное публичное имя бота, связанного с мини-приложением.
            payload: Payload кнопки (``^[\\w-]*$``, до 512 символов).
            contact_id: Уникальный идентификатор бота, связанного с мини-приложением.

        Returns:
            self для fluent API.
        """
        self._buttons.append(
            OpenAppButton(text=text, web_app=web_app, payload=payload, contact_id=contact_id)
        )
        return self

    def clipboard_button(self, text: str, *, payload: str) -> InlineKeyboardBuilder:
        """Добавить кнопку clipboard (копирование payload в буфер обмена).

        Args:
            text: Текст кнопки.
            payload: Текст, который клиент копирует в буфер обмена.

        Returns:
            self для fluent API.
        """
        self._buttons.append(ClipboardButton(text=text, payload=payload))
        return self

    def add(self, *buttons: Button) -> InlineKeyboardBuilder:
        """Добавить готовые кнопки.

        Args:
            buttons: Экземпляры кнопок.

        Returns:
            self для fluent API.
        """
        self._buttons.extend(buttons)
        return self

    def row(self, *buttons: Button) -> InlineKeyboardBuilder:
        """Добавить ряд кнопок.

        Накопленные через button()/add() кнопки сбрасываются
        в отдельный ряд перед добавлением нового.

        Args:
            buttons: Кнопки для ряда.

        Returns:
            self для fluent API.
        """
        if self._rows is None:
            self._rows = []
        if self._buttons:
            self._rows.append(list(self._buttons))
            self._buttons.clear()
        self._rows.append(list(buttons))
        return self

    def adjust(self, *sizes: int) -> InlineKeyboardBuilder:
        """Разбить кнопки на ряды по указанным размерам.

        Args:
            sizes: Размеры рядов. Если передано несколько значений,
                они циклически повторяются. adjust(2) — по 2 в ряду,
                adjust(2, 1) — первый ряд 2, второй 1, далее повторяется.

        Returns:
            self для fluent API.
        """
        all_buttons = self._collect_buttons()
        self._rows = []

        if not sizes:
            sizes = (1,)

        idx = 0
        size_idx = 0
        while idx < len(all_buttons):
            size = sizes[size_idx % len(sizes)]
            self._rows.append(all_buttons[idx : idx + size])
            idx += size
            size_idx += 1

        self._buttons.clear()
        return self

    def as_attachment(self) -> InlineKeyboardAttachmentRequestWrapper:
        """Собрать как AttachmentRequest для отправки.

        Returns:
            InlineKeyboardAttachmentRequestWrapper с type="inline_keyboard".
        """
        return InlineKeyboardAttachmentRequestWrapper(
            payload=self.as_keyboard(),
        )

    def as_keyboard(self) -> InlineKeyboardAttachmentRequest:
        """Собрать как InlineKeyboardAttachmentRequest.

        Returns:
            InlineKeyboardAttachmentRequest с рядами кнопок.
        """
        return InlineKeyboardAttachmentRequest(buttons=self._build_rows())

    def _collect_buttons(self) -> list[Button]:
        """Собрать все кнопки из _buttons и _rows в плоский список."""
        result: list[Button] = []
        if self._rows is not None:
            for row in self._rows:
                result.extend(row)
        result.extend(self._buttons)
        return result

    def _build_rows(self) -> list[list[Button]]:
        """Построить финальные ряды кнопок."""
        if self._rows is not None:
            rows = list(self._rows)
            if self._buttons:
                rows.append(list(self._buttons))
            return rows
        return [[b] for b in self._buttons]
