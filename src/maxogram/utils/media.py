"""MaxInputFile и наследники — абстракция загрузки файлов в Max API.

Двухэтапная загрузка:
1. ``bot.get_upload_url(type_)`` → получить URL для загрузки
   (для video/audio token приходит сразу в этом ответе — ``UploadEndpoint.token``)
2. ``POST <upload_url>`` multipart/form-data → загрузить файл
   (для image/file token — в ответе сервера загрузки)
3. Использовать token в attachments при отправке сообщения

Форматы и ограничения по докам ``POST /uploads`` (проверяет сервер, не библиотека):

- image — JPG, JPEG, PNG, GIF, TIFF, BMP, HEIC; до 50 МБ И не более 7680x7680 px;
- video — MP4, MOV, MKV, WEBM; до 250 МБ;
- audio — MP3, WAV, M4A и другие; до 256 МБ И не длиннее 60 минут;
- file — TXT, DOC, PDF и другие распространённые форматы; до 4 ГБ.

Один ``url`` — один файл. Сразу после загрузки отправка сообщения может вернуть
``attachment.not.ready`` — файл ещё обрабатывается, нужна повторная попытка.

Классы:
- :class:`BufferedInputFile` — из bytes в памяти
- :class:`FSInputFile` — из файла на диске
- :class:`URLInputFile` — скачивание по URL и загрузка
- :class:`TokenInputFile` — переиспользование уже загруженного файла
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import aiohttp

from maxogram.enums import UploadType
from maxogram.exceptions import MaxAPIError, MaxogramError

__all__ = [
    "BufferedInputFile",
    "FSInputFile",
    "MaxInputFile",
    "TokenInputFile",
    "URLInputFile",
]

# Маппинг расширений → UploadType (по докам POST /uploads; остальное — FILE)
_EXTENSION_MAP: dict[str, UploadType] = {}
for _ext in (".jpg", ".jpeg", ".png", ".gif", ".tiff", ".tif", ".bmp", ".heic"):
    _EXTENSION_MAP[_ext] = UploadType.IMAGE
for _ext in (".mp4", ".mov", ".mkv", ".webm"):
    _EXTENSION_MAP[_ext] = UploadType.VIDEO
for _ext in (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".wma"):
    _EXTENSION_MAP[_ext] = UploadType.AUDIO

# Типы, для которых token выдаётся сразу в ответе POST /uploads
_ENDPOINT_TOKEN_TYPES = frozenset({UploadType.VIDEO, UploadType.AUDIO})


def _detect_upload_type(filename: str) -> UploadType:
    """Определить UploadType по расширению файла."""
    ext = Path(filename).suffix.lower()
    return _EXTENSION_MAP.get(ext, UploadType.FILE)


def _extract_token(result: Any, upload_type: UploadType | None = None) -> str | None:
    """Достать token из ответа сервера загрузки (``None``, если его там нет).

    Для image сервер возвращает ``{"photos": {"<id>": {"token": "..."}}}`` — берётся
    первый токен (как в официальном Go SDK: max-bot-api-client-go, ``upload.go``,
    ``UploadImage``). Запасной источник и для остальных типов — верхнеуровневый ``token``.
    """
    if not isinstance(result, dict):
        return None
    if upload_type is UploadType.IMAGE:
        photos = result.get("photos")
        if isinstance(photos, dict):
            for photo in photos.values():
                photo_token = photo.get("token") if isinstance(photo, dict) else None
                if isinstance(photo_token, str) and photo_token:
                    return photo_token
    token = result.get("token")
    if isinstance(token, str) and token:
        return token
    return None


async def _read_upload_body(response: Any) -> Any:
    """Прочитать тело ответа сервера загрузки как JSON; не JSON (например XML) → ``None``.

    Сервер загрузки видео отвечает XML (``<retval>1</retval>``, фикстура официального
    Go SDK), поэтому не-JSON тело — штатная ситуация, а не ошибка.
    """
    try:
        return await response.json(content_type=None)
    except (ValueError, aiohttp.ContentTypeError):
        return None


def _raise_for_upload_status(status: int, body: Any) -> None:
    """Бросить :class:`MaxAPIError`, если сервер загрузки ответил не 2xx.

    Args:
        status: HTTP-статус ответа сервера загрузки.
        body: Разобранное JSON-тело (или ``None``) — из него берутся детали ошибки.

    Raises:
        MaxAPIError: При статусе вне 200–299.
    """
    if 200 <= status < 300:
        return
    details = body if isinstance(body, dict) else {}
    raise MaxAPIError(
        status_code=status,
        error=details.get("error"),
        error_message=details.get("message") or f"Upload failed: HTTP {status}",
        code=details.get("code"),
    )


async def _upload_bytes(
    bot: Any,
    data: bytes,
    filename: str,
    upload_type: UploadType,
) -> str:
    """Выполнить двухэтапную загрузку bytes в Max API.

    Шаг 1: ``bot.get_upload_url(type_)`` → URL (и token для video/audio).
    Шаг 2: ``POST <url>`` multipart → файл загружен (и token для image/file).

    Для video/audio token берётся из ``UploadEndpoint.token``, запасной источник —
    ответ сервера загрузки; для image/file — наоборот. Для image токен в ответе сервера
    загрузки лежит в ``photos[*].token`` (запасной вариант — верхнеуровневый ``token``).

    Returns:
        Upload token для использования в attachments.

    Raises:
        MaxAPIError: Сервер загрузки ответил не 2xx.
        MaxogramError: Token не найден ни в ответе ``POST /uploads``,
            ни в ответе сервера загрузки.
    """
    # Шаг 1: получить URL для загрузки
    endpoint = await bot.get_upload_url(upload_type)
    upload_url: str = endpoint.url
    endpoint_token: str | None = getattr(endpoint, "token", None) or None

    # Шаг 2: загрузить файл по URL
    session: aiohttp.ClientSession = await bot.session._get_session()

    form = aiohttp.FormData()
    form.add_field(
        "data",
        data,
        filename=filename,
        content_type="application/octet-stream",
    )

    async with session.post(upload_url, data=form) as response:
        # Тело не JSON: допустимо, если token уже пришёл в ответе POST /uploads
        result = await _read_upload_body(response)
        _raise_for_upload_status(response.status, result)

    response_token = _extract_token(result, upload_type)
    if upload_type in _ENDPOINT_TOKEN_TYPES:
        token = endpoint_token or response_token
    else:
        token = response_token or endpoint_token

    if token is None:
        msg = (
            f"Upload token not found for {upload_type.value!r} file {filename!r}: "
            "neither POST /uploads nor the upload server response contain it"
        )
        raise MaxogramError(msg)
    return token


class MaxInputFile(ABC):
    """Абстрактный базовый класс для загрузки файлов в Max API.

    Все конкретные реализации должны реализовать :meth:`upload`,
    который возвращает upload token.
    """

    @abstractmethod
    async def upload(self, bot: Any) -> str:
        """Загрузить файл и вернуть upload token.

        Args:
            bot: Экземпляр :class:`Bot`.

        Returns:
            Upload token для использования в attachments.
        """
        ...

    @property
    @abstractmethod
    def filename(self) -> str | None:
        """Имя файла."""
        ...

    @property
    @abstractmethod
    def upload_type(self) -> UploadType:
        """Тип загрузки."""
        ...


class BufferedInputFile(MaxInputFile):
    """Загрузка файла из bytes в памяти.

    Args:
        data: Бинарные данные файла.
        filename: Имя файла (по умолчанию ``"file"``).
        upload_type: Тип загрузки (автоопределение по расширению, если не указан).
    """

    def __init__(
        self,
        data: bytes,
        filename: str = "file",
        upload_type: UploadType | None = None,
    ) -> None:
        self._data = data
        self._filename = filename
        self._upload_type = upload_type or _detect_upload_type(filename)

    @property
    def filename(self) -> str:
        """Имя файла."""
        return self._filename

    @property
    def upload_type(self) -> UploadType:
        """Тип загрузки."""
        return self._upload_type

    async def read(self) -> bytes:
        """Прочитать данные.

        Returns:
            Копия бинарных данных.
        """
        return self._data

    async def upload(self, bot: Any) -> str:
        """Загрузить данные из памяти в Max API."""
        data = await self.read()
        return await _upload_bytes(bot, data, self._filename, self._upload_type)

    @classmethod
    def from_text(
        cls,
        text: str,
        filename: str = "text.txt",
        encoding: str = "utf-8",
    ) -> BufferedInputFile:
        """Создать из текстовой строки.

        Args:
            text: Текст для загрузки.
            filename: Имя файла.
            encoding: Кодировка.
        """
        return cls(text.encode(encoding), filename=filename)


class FSInputFile(MaxInputFile):
    """Загрузка файла с диска.

    Args:
        path: Путь к файлу (строка или Path).
        filename: Имя файла (по умолчанию из пути).
        upload_type: Тип загрузки (автоопределение по расширению, если не указан).

    Raises:
        FileNotFoundError: Если файл не существует.
    """

    def __init__(
        self,
        path: str | Path,
        filename: str | None = None,
        upload_type: UploadType | None = None,
    ) -> None:
        self._path = Path(path)
        if not self._path.exists():
            msg = f"File not found: {self._path}"
            raise FileNotFoundError(msg)
        self._filename = filename or self._path.name
        self._upload_type = upload_type or _detect_upload_type(self._filename)

    @property
    def path(self) -> Path:
        """Путь к файлу."""
        return self._path

    @property
    def filename(self) -> str:
        """Имя файла."""
        return self._filename

    @property
    def upload_type(self) -> UploadType:
        """Тип загрузки."""
        return self._upload_type

    async def read(self) -> bytes:
        """Прочитать содержимое файла.

        Returns:
            Бинарное содержимое файла.
        """
        return self._path.read_bytes()

    async def upload(self, bot: Any) -> str:
        """Загрузить файл с диска в Max API."""
        data = await self.read()
        return await _upload_bytes(bot, data, self._filename, self._upload_type)


class URLInputFile(MaxInputFile):
    """Скачивание файла по URL и загрузка в Max API.

    Args:
        url: URL файла для скачивания.
        filename: Имя файла (по умолчанию извлекается из URL).
        upload_type: Тип загрузки (автоопределение по расширению, если не указан).
        headers: HTTP-заголовки для запроса скачивания.
        timeout: Таймаут скачивания в секундах.
    """

    def __init__(
        self,
        url: str,
        filename: str | None = None,
        upload_type: UploadType | None = None,
        headers: dict[str, str] | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._url = url
        self._filename = filename or self._extract_filename(url)
        self._upload_type = upload_type or _detect_upload_type(self._filename)
        self._headers = headers
        self._timeout = timeout

    @staticmethod
    def _extract_filename(url: str) -> str:
        """Извлечь имя файла из URL."""
        parsed = urlparse(url)
        path = parsed.path.rstrip("/")
        if path:
            name = Path(path).name
            if name and "." in name:
                return name
        return "file"

    @property
    def url(self) -> str:
        """URL для скачивания."""
        return self._url

    @property
    def filename(self) -> str:
        """Имя файла."""
        return self._filename

    @property
    def upload_type(self) -> UploadType:
        """Тип загрузки."""
        return self._upload_type

    @property
    def headers(self) -> dict[str, str] | None:
        """HTTP-заголовки для скачивания."""
        return self._headers

    @property
    def timeout(self) -> float:
        """Таймаут скачивания."""
        return self._timeout

    async def read(self, bot: Any) -> bytes:
        """Скачать файл по URL.

        Args:
            bot: Экземпляр Bot (для использования HTTP-сессии).

        Returns:
            Бинарное содержимое файла.
        """
        session: aiohttp.ClientSession = await bot.session._get_session()
        request_timeout = aiohttp.ClientTimeout(total=self._timeout)
        async with session.get(
            self._url,
            headers=self._headers,
            timeout=request_timeout,
        ) as response:
            return await response.read()

    async def upload(self, bot: Any) -> str:
        """Скачать файл по URL и загрузить в Max API."""
        data = await self.read(bot)
        return await _upload_bytes(bot, data, self._filename, self._upload_type)


class TokenInputFile(MaxInputFile):
    """Переиспользование ранее загруженного файла по upload token.

    Не выполняет HTTP-запросов — просто хранит token.

    Args:
        token: Upload token ранее загруженного файла.
    """

    def __init__(self, token: str) -> None:
        self._token = token

    @property
    def token(self) -> str:
        """Upload token."""
        return self._token

    @property
    def filename(self) -> None:
        """TokenInputFile не имеет файла — возвращает None."""
        return None

    @property
    def upload_type(self) -> UploadType:
        """Тип загрузки (не используется, но для совместимости)."""
        return UploadType.FILE

    async def upload(self, bot: Any) -> str:
        """Вернуть существующий token без HTTP-запросов."""
        return self._token
