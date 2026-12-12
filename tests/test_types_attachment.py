"""Тесты для types/attachment.py — Attachment и AttachmentRequest discriminated unions."""

from __future__ import annotations

from pydantic import TypeAdapter

from maxogram.types.attachment import (
    Attachment,
    AttachmentRequest,
    AudioAttachment,
    AudioAttachmentRequest,
    ContactAttachment,
    FileAttachment,
    FileAttachmentRequest,
    InlineKeyboardAttachment,
    LocationAttachment,
    LocationAttachmentRequest,
    PhotoAttachment,
    PhotoAttachmentRequest,
    ShareAttachment,
    StickerAttachment,
    StickerAttachmentRequest,
    VideoAttachment,
    VideoAttachmentDetails,
    VideoAttachmentRequest,
    VideoThumbnail,
    VideoUrls,
)
from maxogram.types.message import Message
from maxogram.types.upload import UploadedFileInfo
from maxogram.types.upload import UploadedInfo as CanonicalUploadedInfo

attachment_adapter = TypeAdapter(Attachment)
request_adapter = TypeAdapter(AttachmentRequest)


class TestAttachmentDiscriminator:
    """Discriminated union по полю type (получение из API)."""

    def test_photo(self) -> None:
        data = {
            "type": "image",
            "payload": {"photo_id": 123, "url": "https://x.com/p.jpg", "token": "t1"},
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, PhotoAttachment)
        assert obj.payload.photo_id == 123

    def test_video(self) -> None:
        data = {
            "type": "video",
            "payload": {"url": "https://x.com/v.mp4", "token": "t2"},
            "width": 1920,
            "height": 1080,
            "duration": 120,
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, VideoAttachment)
        assert obj.width == 1920
        assert obj.duration == 120

    def test_audio(self) -> None:
        data = {"type": "audio", "payload": {"url": "https://x.com/a.mp3", "token": "t3"}}
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, AudioAttachment)

    def test_file(self) -> None:
        data = {
            "type": "file",
            "payload": {"url": "https://x.com/f.pdf", "token": "t4"},
            "filename": "doc.pdf",
            "size": 1048576,
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, FileAttachment)
        assert obj.filename == "doc.pdf"
        assert obj.size == 1048576

    def test_sticker(self) -> None:
        data = {
            "type": "sticker",
            "payload": {"code": "happy"},
            "width": 128,
            "height": 128,
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, StickerAttachment)
        assert obj.payload.code == "happy"

    def test_contact(self) -> None:
        data = {
            "type": "contact",
            "payload": {"vcf_info": "BEGIN:VCARD\nEND:VCARD"},
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, ContactAttachment)

    def test_inline_keyboard(self) -> None:
        data = {
            "type": "inline_keyboard",
            "payload": {"buttons": [[{"type": "callback", "text": "OK", "payload": "ok"}]]},
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, InlineKeyboardAttachment)
        assert len(obj.payload.buttons) == 1
        assert len(obj.payload.buttons[0]) == 1

    def test_share(self) -> None:
        data = {
            "type": "share",
            "payload": {"url": "https://example.com", "token": "t5"},
            "title": "Title",
            "description": "Desc",
        }
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, ShareAttachment)
        assert obj.title == "Title"

    def test_location(self) -> None:
        data = {"type": "location", "latitude": 55.7558, "longitude": 37.6173}
        obj = attachment_adapter.validate_python(data)
        assert isinstance(obj, LocationAttachment)
        assert obj.latitude == 55.7558
        assert obj.longitude == 37.6173


class TestAttachmentRequestDiscriminator:
    """Discriminated union для запросов (отправка в API)."""

    def test_photo_request(self) -> None:
        data = {"type": "image", "payload": {"token": "upload_token"}}
        obj = request_adapter.validate_python(data)
        assert isinstance(obj, PhotoAttachmentRequest)

    def test_sticker_request(self) -> None:
        data = {"type": "sticker", "payload": {"code": "happy"}}
        obj = request_adapter.validate_python(data)
        assert isinstance(obj, StickerAttachmentRequest)

    def test_location_request(self) -> None:
        data = {"type": "location", "latitude": 55.0, "longitude": 37.0}
        obj = request_adapter.validate_python(data)
        assert isinstance(obj, LocationAttachmentRequest)


class TestAttachmentRoundTrip:
    def test_photo_round_trip(self) -> None:
        data = {
            "type": "image",
            "payload": {"photo_id": 1, "url": "https://x.com/p.jpg", "token": "t"},
        }
        obj = attachment_adapter.validate_python(data)
        dumped = obj.model_dump()
        obj2 = attachment_adapter.validate_python(dumped)
        assert isinstance(obj2, PhotoAttachment)
        assert obj2.payload.token == "t"


USER_FIXTURE = {
    "user_id": 7,
    "name": "Ivan Petrov",
    "first_name": "Ivan",
    "last_name": "Petrov",
    "username": "ivan",
    "is_bot": False,
    "last_activity_time": 1700000000000,
}


class TestVideoThumbnail:
    """Превью видео (T11)."""

    def test_message_with_video_thumbnail(self) -> None:
        """Given сообщение с видео и превью {url} When разбор Then без ошибок."""
        data = {
            "sender": USER_FIXTURE,
            "recipient": {"chat_id": 1, "chat_type": "chat"},
            "timestamp": 1700000000000,
            "body": {
                "mid": "m1",
                "seq": 1,
                "attachments": [
                    {
                        "type": "video",
                        "payload": {"url": "u", "token": "t"},
                        "thumbnail": {"url": "th"},
                    }
                ],
            },
        }
        msg = Message.model_validate(data)
        assert msg.body.attachments is not None
        att = msg.body.attachments[0]
        assert isinstance(att, VideoAttachment)
        assert isinstance(att.thumbnail, VideoThumbnail)
        assert att.thumbnail.url == "th"

    def test_video_without_thumbnail(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "video", "payload": {"url": "u", "token": "t"}}
        )
        assert isinstance(obj, VideoAttachment)
        assert obj.thumbnail is None

    def test_video_thumbnail_null(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "video", "payload": {"url": "u", "token": "t"}, "thumbnail": None}
        )
        assert isinstance(obj, VideoAttachment)
        assert obj.thumbnail is None


class TestVideoAttachmentDetails:
    """VideoAttachmentDetails и VideoUrls по схеме (T11)."""

    def test_full(self) -> None:
        details = VideoAttachmentDetails.model_validate(
            {
                "token": "tok",
                "urls": {
                    "mp4_1080": "a",
                    "mp4_720": "b",
                    "mp4_480": "c",
                    "mp4_360": "d",
                    "mp4_240": "e",
                    "mp4_144": "f",
                    "hls": "g",
                },
                "thumbnail": {"url": "https://x.com/t.jpg", "token": "tt"},
                "width": 1280,
                "height": 720,
                "duration": 10,
            }
        )
        assert details.token == "tok"
        assert isinstance(details.urls, VideoUrls)
        assert details.urls.mp4_1080 == "a"
        assert details.urls.hls == "g"
        assert details.thumbnail is not None
        assert details.thumbnail.token == "tt"
        assert (details.width, details.height, details.duration) == (1280, 720, 10)

    def test_urls_null_and_partial(self) -> None:
        """urls может быть null; в VideoUrls все поля необязательны."""
        details = VideoAttachmentDetails.model_validate(
            {"token": "t", "urls": None, "width": 1, "height": 2, "duration": 3}
        )
        assert details.urls is None
        assert details.thumbnail is None
        urls = VideoUrls.model_validate({"mp4_360": "x"})
        assert urls.mp4_360 == "x"
        assert urls.mp4_1080 is None
        assert urls.hls is None


class TestNewAttachmentFields:
    """Новые поля аудио, стикера, контакта (T12)."""

    def test_audio_transcription(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "audio", "payload": {"url": "u", "token": "t"}, "transcription": "привет"}
        )
        assert isinstance(obj, AudioAttachment)
        assert obj.transcription == "привет"

    def test_audio_without_transcription(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "audio", "payload": {"url": "u", "token": "t"}}
        )
        assert isinstance(obj, AudioAttachment)
        assert obj.transcription is None

    def test_sticker_url(self) -> None:
        obj = attachment_adapter.validate_python(
            {
                "type": "sticker",
                "payload": {"code": "c", "url": "https://x.com/s.webp"},
                "width": 1,
                "height": 1,
            }
        )
        assert isinstance(obj, StickerAttachment)
        assert obj.payload.url == "https://x.com/s.webp"

    def test_sticker_without_url(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "sticker", "payload": {"code": "c"}, "width": 1, "height": 1}
        )
        assert isinstance(obj, StickerAttachment)
        assert obj.payload.url is None

    def test_contact_max_info_and_hash(self) -> None:
        obj = attachment_adapter.validate_python(
            {
                "type": "contact",
                "payload": {"vcf_info": "v", "hash": "h", "max_info": USER_FIXTURE},
            }
        )
        assert isinstance(obj, ContactAttachment)
        assert obj.payload.hash == "h"
        assert obj.payload.max_info is not None
        assert obj.payload.max_info.user_id == 7

    def test_contact_legacy_tam_info(self) -> None:
        obj = attachment_adapter.validate_python(
            {"type": "contact", "payload": {"tam_info": USER_FIXTURE}}
        )
        assert isinstance(obj, ContactAttachment)
        assert obj.payload.tam_info is not None
        assert obj.payload.tam_info.user_id == 7
        assert obj.payload.max_info is None
        assert obj.payload.hash is None


class TestUploadedInfoUnified:
    """Единый класс UploadedInfo для payload Video/Audio/FileAttachmentRequest."""

    def test_single_class(self) -> None:
        """Given: три пути импорта. Then: это один и тот же класс."""
        from maxogram.types.attachment import UploadedInfo

        assert UploadedInfo is CanonicalUploadedInfo
        assert CanonicalUploadedInfo is UploadedFileInfo

    def test_request_dump_video_audio_file(self) -> None:
        """Given: UploadedInfo(token). When: dump. Then: {"type", "payload": {"token"}}."""
        info = CanonicalUploadedInfo(token="t")
        cases = [
            (VideoAttachmentRequest, "video"),
            (AudioAttachmentRequest, "audio"),
            (FileAttachmentRequest, "file"),
        ]
        for cls, type_ in cases:
            att = cls(payload=info)
            assert att.model_dump(exclude_none=True) == {
                "type": type_,
                "payload": {"token": "t"},
            }
