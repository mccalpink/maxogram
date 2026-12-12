"""R2-A: статус ответа сервера загрузки и XML-ответ для video/audio (реальный aiohttp-сервер)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from types import SimpleNamespace
from typing import Any

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from maxogram.enums import UploadType
from maxogram.exceptions import MaxAPIError, MaxogramError
from maxogram.utils.media import _upload_bytes
from maxogram.utils.resumable import ResumableInputFile, ResumableUpload

# Фикстура официального Go SDK (max-bot-api-client-go, stabs/upload.video.response.xml)
XML_VIDEO_BODY = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<retval>1</retval>'

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]


@pytest.fixture
async def http_session() -> AsyncIterator[aiohttp.ClientSession]:
    async with aiohttp.ClientSession() as session:
        yield session


async def _serve(handler: Handler) -> TestServer:
    app = web.Application()
    app.router.add_post("/upload", handler)
    server = TestServer(app)
    await server.start_server()
    return server


def _bot(session: aiohttp.ClientSession, url: str, token: str | None = None) -> Any:
    async def get_upload_url(_type: UploadType) -> SimpleNamespace:
        return SimpleNamespace(url=url, token=token)

    async def get_session() -> aiohttp.ClientSession:
        return session

    return SimpleNamespace(
        get_upload_url=get_upload_url,
        session=SimpleNamespace(_get_session=get_session),
    )


class TestMultipartStatus:
    async def test_500_raises_api_error(self, http_session: aiohttp.ClientSession) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.json_response({"message": "boom"}, status=500)

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")), token="vid-token")
            with pytest.raises(MaxAPIError) as exc:
                await _upload_bytes(bot, b"x", "a.mp4", UploadType.VIDEO)
            assert exc.value.status_code == 500
            assert "boom" in exc.value.error_message
        finally:
            await server.close()

    async def test_500_non_json_body_raises_api_error(
        self, http_session: aiohttp.ClientSession
    ) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.Response(text="<html>bad gateway</html>", status=502)

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")), token="vid-token")
            with pytest.raises(MaxAPIError) as exc:
                await _upload_bytes(bot, b"x", "a.mp4", UploadType.VIDEO)
            assert exc.value.status_code == 502
        finally:
            await server.close()

    async def test_xml_200_uses_endpoint_token(self, http_session: aiohttp.ClientSession) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.Response(text=XML_VIDEO_BODY, content_type="text/xml")

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")), token="vid-token")
            assert await _upload_bytes(bot, b"x", "a.mp4", UploadType.VIDEO) == "vid-token"
        finally:
            await server.close()


class TestResumable:
    async def test_xml_response_video_token_from_endpoint(
        self, http_session: aiohttp.ClientSession
    ) -> None:
        ranges: list[str] = []

        async def handler(request: web.Request) -> web.StreamResponse:
            ranges.append(request.headers["Content-Range"])
            return web.Response(text=XML_VIDEO_BODY, content_type="text/xml")

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")))
            ru = ResumableUpload(
                str(server.make_url("/upload")),
                total_size=10,
                chunk_size=4,
                upload_type=UploadType.VIDEO,
                endpoint_token="vid-token",
            )
            assert await ru.upload(bot, b"0123456789") == "vid-token"
            assert ranges == ["bytes 0-3/10", "bytes 4-7/10", "bytes 8-9/10"]
        finally:
            await server.close()

    async def test_json_response_file_token_from_body(
        self, http_session: aiohttp.ClientSession
    ) -> None:
        async def handler(request: web.Request) -> web.StreamResponse:
            if request.headers["Content-Range"].endswith("-9/10"):
                return web.json_response({"token": "file-token"})
            return web.json_response({})

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")))
            ru = ResumableUpload(
                str(server.make_url("/upload")),
                total_size=10,
                chunk_size=5,
                upload_type=UploadType.FILE,
            )
            assert await ru.upload(bot, b"0123456789") == "file-token"
        finally:
            await server.close()

    async def test_json_response_image_photos_token(
        self, http_session: aiohttp.ClientSession
    ) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.json_response({"photos": {"p1": {"token": "img-token"}}})

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")))
            ru = ResumableUpload(
                str(server.make_url("/upload")),
                total_size=4,
                upload_type=UploadType.IMAGE,
            )
            assert await ru.upload(bot, b"abcd") == "img-token"
        finally:
            await server.close()

    async def test_500_non_json_raises_api_error(
        self, http_session: aiohttp.ClientSession
    ) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.Response(text="oops", status=500)

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")))
            ru = ResumableUpload(str(server.make_url("/upload")), total_size=4)
            with pytest.raises(MaxAPIError) as exc:
                await ru.upload(bot, b"abcd")
            assert exc.value.status_code == 500
        finally:
            await server.close()

    async def test_missing_token_raises(self, http_session: aiohttp.ClientSession) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.Response(text=XML_VIDEO_BODY, content_type="text/xml")

        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")))
            ru = ResumableUpload(
                str(server.make_url("/upload")), total_size=4, upload_type=UploadType.VIDEO
            )
            with pytest.raises(MaxogramError, match="token not found"):
                await ru.upload(bot, b"abcd")
        finally:
            await server.close()

    async def test_input_file_passes_endpoint_token(
        self, http_session: aiohttp.ClientSession, tmp_path: Any
    ) -> None:
        async def handler(_: web.Request) -> web.StreamResponse:
            return web.Response(text=XML_VIDEO_BODY, content_type="text/xml")

        path = tmp_path / "v.mp4"
        path.write_bytes(b"0123456789")
        server = await _serve(handler)
        try:
            bot = _bot(http_session, str(server.make_url("/upload")), token="vid-token")
            f = ResumableInputFile(path, chunk_size=4, threshold=5)
            assert await f.upload(bot) == "vid-token"
        finally:
            await server.close()
