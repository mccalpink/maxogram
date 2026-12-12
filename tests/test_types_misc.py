"""Тесты для types/misc.py."""

from __future__ import annotations

from maxogram.types.misc import (
    ActionRequestBody,
    Error,
    Image,
    PhotoAttachmentRequestPayload,
    PhotoToken,
    PinMessageBody,
    SimpleQueryResult,
    UserIdsList,
)
from maxogram.types.upload import UploadedFileInfo, UploadedInfo, UploadEndpoint


class TestImage:
    def test_create(self) -> None:
        img = Image(url="https://example.com/img.jpg")
        assert img.url == "https://example.com/img.jpg"


class TestError:
    def test_create(self) -> None:
        err = Error(error="not.found", code="404", message="Chat not found")
        assert err.error == "not.found"
        assert err.code == "404"

    def test_error_nullable(self) -> None:
        err = Error(error=None, code="500", message="Internal")
        assert err.error is None


class TestSimpleQueryResult:
    def test_success(self) -> None:
        r = SimpleQueryResult(success=True)
        assert r.success is True
        assert r.message is None

    def test_with_message(self) -> None:
        r = SimpleQueryResult(success=False, message="Error")
        assert r.success is False
        assert r.message == "Error"

    def test_with_code(self) -> None:
        """Given: ответ с success=false и code. Then: code доступен."""
        r = SimpleQueryResult.model_validate(
            {"success": False, "message": "m", "code": "chat.not.found"}
        )
        assert r.code == "chat.not.found"

    def test_without_code(self) -> None:
        """Given: ответ без code. Then: code is None."""
        r = SimpleQueryResult.model_validate({"success": True})
        assert r.code is None

    def test_code_null(self) -> None:
        """Given: code: null. Then: code is None."""
        r = SimpleQueryResult.model_validate({"success": False, "code": None})
        assert r.code is None


class TestUploadEndpoint:
    def test_with_token(self) -> None:
        """Given: ответ POST /uploads для video/audio с token. Then: token заполнен."""
        e = UploadEndpoint.model_validate({"url": "https://u.example/up", "token": "tok"})
        assert e.url == "https://u.example/up"
        assert e.token == "tok"

    def test_without_token(self) -> None:
        """Given: ответ без token (image/file). Then: token is None."""
        e = UploadEndpoint.model_validate({"url": "https://u.example/up"})
        assert e.token is None

    def test_token_null(self) -> None:
        e = UploadEndpoint.model_validate({"url": "https://u.example/up", "token": None})
        assert e.token is None


class TestUploadedInfo:
    def test_without_token(self) -> None:
        """Given: пустой объект. Then: token is None."""
        assert UploadedInfo.model_validate({}).token is None

    def test_with_token(self) -> None:
        assert UploadedInfo.model_validate({"token": "t"}).token == "t"

    def test_old_name_alias(self) -> None:
        """Старое имя UploadedFileInfo — тот же класс."""
        assert UploadedFileInfo is UploadedInfo


class TestActionRequestBody:
    def test_create(self) -> None:
        body = ActionRequestBody(action="typing_on")
        assert body.action == "typing_on"


class TestPhotoAttachmentRequestPayload:
    def test_by_url(self) -> None:
        p = PhotoAttachmentRequestPayload(url="https://example.com/photo.jpg")
        assert p.url == "https://example.com/photo.jpg"
        assert p.token is None

    def test_by_token(self) -> None:
        p = PhotoAttachmentRequestPayload(token="abc123")
        assert p.token == "abc123"

    def test_with_photos(self) -> None:
        p = PhotoAttachmentRequestPayload(
            photos={"small": PhotoToken(token="t1"), "large": PhotoToken(token="t2")}
        )
        assert p.photos is not None
        assert p.photos["small"].token == "t1"


class TestPinMessageBody:
    def test_create(self) -> None:
        body = PinMessageBody(message_id="mid_123")
        assert body.message_id == "mid_123"
        assert body.notify is True


class TestUserIdsList:
    def test_create(self) -> None:
        lst = UserIdsList(user_ids=[1, 2, 3])
        assert lst.user_ids == [1, 2, 3]
