"""Типы загрузки файлов Max API."""

from __future__ import annotations

from maxogram.types.base import MaxObject


class UploadEndpoint(MaxObject):
    """URL для загрузки файла (ответ POST /uploads)."""

    url: str
    token: str | None = None
    """Токен для video/audio: приходит сразу в ответе ``POST /uploads``."""


class UploadedInfo(MaxObject):
    """Информация о загруженном файле (ответ сервера загрузки)."""

    token: str | None = None


# Устаревшее имя UploadedInfo, сохранено для обратной совместимости.
UploadedFileInfo = UploadedInfo
