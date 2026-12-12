"""Методы Bot API — /me."""

from __future__ import annotations

import warnings
from typing import ClassVar, Self

from pydantic import model_validator

from maxogram.methods.base import MaxMethod
from maxogram.types.misc import PhotoAttachmentRequestPayload
from maxogram.types.user import BotCommand, BotCommandsInfo, BotInfo


class GetMyInfo(MaxMethod["BotInfo"]):
    """GET /me — Получение информации о боте."""

    __api_path__: ClassVar[str] = "/me"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = BotInfo


class EditMyCommands(MaxMethod["BotCommandsInfo"]):
    """PATCH /me/commands — Редактирование команд бота.

    Передаётся полный список команд (не более 32): он заменяет текущий.
    Пустой список сбрасывает команды бота.
    """

    __api_path__: ClassVar[str] = "/me/commands"
    __http_method__: ClassVar[str] = "PATCH"
    __returning__: ClassVar[type] = BotCommandsInfo

    commands: list[BotCommand]


class EditMyInfo(MaxMethod["BotInfo"]):
    """PATCH /me — Редактирование информации о боте.

    Устарело: операция удалена из API в июле 2026, вместо неё появился
    PATCH /me/commands — используйте EditMyCommands. Поведение сохранено,
    но сервер может отклонить запрос.
    """

    __api_path__: ClassVar[str] = "/me"
    __http_method__: ClassVar[str] = "PATCH"
    __returning__: ClassVar[type] = BotInfo

    name: str | None = None
    description: str | None = None
    commands: list[BotCommand] | None = None
    photo: PhotoAttachmentRequestPayload | None = None

    @model_validator(mode="after")
    def _warn_deprecated(self) -> Self:
        """Предупредить об устаревании метода (PATCH /me удалён из API)."""
        # stacklevel=3: валидатор -> BaseModel.__init__ -> код пользователя
        warnings.warn(
            "EditMyInfo устарел: PATCH /me удалён из API в июле 2026, используйте EditMyCommands",
            DeprecationWarning,
            stacklevel=3,
        )
        return self
