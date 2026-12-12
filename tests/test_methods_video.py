"""Тесты для methods/video.py."""

from __future__ import annotations

from maxogram.methods.video import GetVideoAttachmentDetails
from maxogram.types.attachment import VideoAttachmentDetails

VIDEO_DETAILS_JSON = {
    "token": "vid-token_1",
    "urls": {
        "mp4_720": "https://cdn.example/720.mp4",
        "mp4_144": "https://cdn.example/144.mp4",
        "hls": "https://cdn.example/index.m3u8",
    },
    "thumbnail": {"url": "https://cdn.example/t.jpg", "token": "thumb-token"},
    "width": 1280,
    "height": 720,
    "duration": 42,
}


class TestGetVideoAttachmentDetails:
    """Тесты GET /videos/{videoToken} — детали видео-вложения."""

    def test_metadata(self) -> None:
        """Given класс метода, When читаем метаданные, Then путь/метод/ответ по схеме."""
        assert GetVideoAttachmentDetails.__api_path__ == "/videos/{videoToken}"
        assert GetVideoAttachmentDetails.__http_method__ == "GET"
        assert GetVideoAttachmentDetails.__returning__ is VideoAttachmentDetails
        assert GetVideoAttachmentDetails.__query_params__ == set()
        assert GetVideoAttachmentDetails.__path_params__ == {"video_token": "videoToken"}

    def test_create(self) -> None:
        """Given токен, When создаём метод, Then поле video_token заполнено."""
        m = GetVideoAttachmentDetails(video_token="vid-token_1")
        assert m.video_token == "vid-token_1"

    def test_path_substitution(self) -> None:
        """Given токен, When подставляем path-параметры, Then путь содержит токен."""
        m = GetVideoAttachmentDetails(video_token="vid-token_1")
        path = m.__api_path__
        for field_name, api_name in m.__path_params__.items():
            path = path.replace(f"{{{api_name}}}", str(getattr(m, field_name)))
        assert path == "/videos/vid-token_1"

    def test_body_empty(self) -> None:
        """Тело пустое: video_token — path-параметр, query-параметров нет."""
        m = GetVideoAttachmentDetails(video_token="vid-token_1")
        exclude = m.__query_params__ | set(m.__path_params__)
        assert m.model_dump(exclude=exclude, exclude_none=True) == {}

    def test_parse_response(self) -> None:
        """Given пример ответа по схеме, When разбираем, Then поля VideoAttachmentDetails."""
        details = VideoAttachmentDetails.model_validate(VIDEO_DETAILS_JSON)
        assert details.token == "vid-token_1"
        assert details.urls is not None
        assert details.urls.mp4_720 == "https://cdn.example/720.mp4"
        assert details.urls.mp4_1080 is None
        assert details.urls.hls == "https://cdn.example/index.m3u8"
        assert details.thumbnail is not None
        assert details.thumbnail.token == "thumb-token"
        assert (details.width, details.height, details.duration) == (1280, 720, 42)

    def test_parse_response_urls_null(self) -> None:
        """Видео недоступно: urls и thumbnail могут быть null."""
        data = {**VIDEO_DETAILS_JSON, "urls": None, "thumbnail": None}
        details = VideoAttachmentDetails.model_validate(data)
        assert details.urls is None
        assert details.thumbnail is None
