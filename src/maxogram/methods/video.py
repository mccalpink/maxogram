"""Методы видео — /videos."""

from __future__ import annotations

from typing import ClassVar

from maxogram.methods.base import MaxMethod
from maxogram.types.attachment import VideoAttachmentDetails


class GetVideoAttachmentDetails(MaxMethod["VideoAttachmentDetails"]):
    """GET /videos/{videoToken} — Детали видео-вложения.

    Возвращает прямые ссылки для воспроизведения и дополнительные метаданные видео.
    Ошибка 404 — сообщение не найдено или у бота нет к нему доступа.
    """

    __api_path__: ClassVar[str] = "/videos/{videoToken}"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = VideoAttachmentDetails
    __path_params__: ClassVar[dict[str, str]] = {"video_token": "videoToken"}

    video_token: str
