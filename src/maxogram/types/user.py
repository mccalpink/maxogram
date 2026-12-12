"""Типы пользователей и ботов Max API."""

from __future__ import annotations

from typing import Any

from pydantic import model_validator

from maxogram.types.base import MaxObject
from maxogram.types.misc import PhotoAttachmentRequestPayload


class User(MaxObject):
    """Пользователь Max (схема API v0.0.34).

    Поддерживает и новый формат (``first_name``/``last_name``), и старый (``name``).
    """

    user_id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    is_bot: bool
    last_activity_time: int | None = None
    name: str
    """Устарело в API, не приходит; собирается из first_name/last_name для совместимости."""

    @model_validator(mode="before")
    @classmethod
    def _fill_names(cls, data: Any) -> Any:
        """Согласовать ``first_name`` и ``name`` для старого и нового форматов ответа."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        name = data.get("name")
        if data.get("first_name") is None and name:
            data["first_name"] = name
        if data.get("name") is None:
            data["name"] = " ".join(
                str(p) for p in (data.get("first_name"), data.get("last_name")) if p
            )
        return data


class UserWithPhoto(User):
    """Пользователь с фото и описанием."""

    description: str | None = None
    avatar_url: str | None = None
    full_avatar_url: str | None = None


class BotCommand(MaxObject):
    """Команда бота."""

    name: str
    description: str | None = None


class BotInfo(UserWithPhoto):
    """Информация о боте (ответ GET /me)."""

    commands: list[BotCommand] | None = None


class BotCommandsInfo(MaxObject):
    """Информация о командах бота (ответ методов работы с командами)."""

    commands: list[BotCommand] | None = None


class BotCommandsPatch(MaxObject):
    """Данные для обновления команд бота (не более 32 команд)."""

    commands: list[BotCommand]


class BotPatch(MaxObject):
    """Данные для редактирования бота.

    Устарело: PATCH /me удалён из API (июль 2026); используйте
    BotCommandsPatch / EditMyCommands.
    """

    name: str | None = None
    description: str | None = None
    commands: list[BotCommand] | None = None
    photo: PhotoAttachmentRequestPayload | None = None
