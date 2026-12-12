"""Типы загрузки файлов Max API."""

from __future__ import annotations

from maxogram.types.base import MaxObject


class UploadEndpoint(MaxObject):
    """URL для загрузки файла (ответ POST /uploads)."""

    url: str
    token: str | None = None
    """Токен для video/audio: приходит сразу в ответе ``POST /uploads``."""


class UploadedInfo(MaxObject):
    """Информация о загруженном файле (схема ``UploadedInfo``).

    Единый класс: ответ сервера загрузки и payload ``Video/Audio/FileAttachmentRequest``
    (он же доступен как ``maxogram.types.attachment.UploadedInfo``).
    """

    token: str | None = None
    """Токен загруженного файла для отправки вложения."""


# Устаревшее имя UploadedInfo, сохранено для обратной совместимости (тот же класс).
UploadedFileInfo = UploadedInfo
