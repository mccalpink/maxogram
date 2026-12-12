"""Тесты для methods/comment.py.

Сценарии (Given–When–Then):
- Given метод комментария, When читаем метаданные, Then путь, HTTP, ответ, query, path по схеме.
- Given заполненный метод, When считаем тело как сессия, Then в нём только поля NewCommentBody.
- Given мок сервера, When AiohttpSession выполняет метод, Then URL, query, тело и ответ верны.
"""

from __future__ import annotations

import json

import aresponses
import pytest

from maxogram.client.session.aiohttp import AiohttpSession
from maxogram.enums import MessageLinkType, TextFormat
from maxogram.methods.comment import (
    DeleteComment,
    EditComment,
    GetComment,
    GetComments,
    SendComment,
)
from maxogram.types.comment import CommentMessage, CommentMessageList, SendCommentResult
from maxogram.types.message import NewMessageLink
from maxogram.types.misc import SimpleQueryResult


def _body(
    m: GetComments | SendComment | EditComment | DeleteComment | GetComment,
) -> dict[str, object]:
    """Тело запроса так, как его строит сессия."""
    exclude = set(m.__query_params__) | set(m.__path_params__)
    return m.model_dump(exclude=exclude, exclude_none=True)


COMMENT = {
    "sender": {"user_id": 7, "name": "U", "is_bot": False, "last_activity_time": 0},
    "recipient": {"chat_id": 5, "chat_type": "channel"},
    "timestamp": 1700000000,
    "body": {"mid": "mid.c1", "seq": 1, "text": "Круто"},
}


class TestGetComments:
    """GET /messages/{messageId}/comments."""

    def test_metadata(self) -> None:
        assert GetComments.__api_path__ == "/messages/{messageId}/comments"
        assert GetComments.__http_method__ == "GET"
        assert GetComments.__returning__ is CommentMessageList
        assert GetComments.__query_params__ == {"comment_ids", "before", "after", "count"}
        assert GetComments.__path_params__ == {"message_id": "messageId"}

    def test_defaults(self) -> None:
        m = GetComments(message_id="mid.1")
        assert m.comment_ids is None
        assert m.before is None
        assert m.after is None
        assert m.count is None

    def test_body_empty(self) -> None:
        """GET: всё в path/query, тело пусто."""
        m = GetComments(message_id="mid.1", comment_ids=["a", "b"], before=10, after=1, count=20)
        assert _body(m) == {}

    def test_message_id_required(self) -> None:
        with pytest.raises(ValueError):
            GetComments()  # type: ignore[call-arg]


class TestSendComment:
    """POST /messages/{messageId}/comments."""

    def test_metadata(self) -> None:
        assert SendComment.__api_path__ == "/messages/{messageId}/comments"
        assert SendComment.__http_method__ == "POST"
        assert SendComment.__returning__ is SendCommentResult
        assert SendComment.__query_params__ == {"disable_link_preview"}
        assert SendComment.__path_params__ == {"message_id": "messageId"}

    def test_body_is_new_comment_body(self) -> None:
        """В теле только text/link/format; message_id и query — нет."""
        link = NewMessageLink(type=MessageLinkType.REPLY, mid="mid.x")
        m = SendComment(
            message_id="mid.1",
            disable_link_preview=True,
            text="Привет",
            link=link,
            format=TextFormat.HTML,
        )
        body = _body(m)
        assert set(body) == {"text", "link", "format"}
        assert body["text"] == "Привет"

    def test_body_excludes_none(self) -> None:
        body = _body(SendComment(message_id="mid.1", text="Т"))
        assert body == {"text": "Т"}

    def test_no_attachments_or_notify(self) -> None:
        """Комментарии без вложений и notify (NewCommentBody их не содержит)."""
        assert "attachments" not in SendComment.model_fields
        assert "notify" not in SendComment.model_fields


class TestEditComment:
    """PUT /messages/{messageId}/comments."""

    def test_metadata(self) -> None:
        assert EditComment.__api_path__ == "/messages/{messageId}/comments"
        assert EditComment.__http_method__ == "PUT"
        assert EditComment.__returning__ is SimpleQueryResult
        assert EditComment.__query_params__ == {"comment_id"}
        assert EditComment.__path_params__ == {"message_id": "messageId"}

    def test_body(self) -> None:
        m = EditComment(
            message_id="mid.1", comment_id="mid.c", text="Новый", format=TextFormat.MARKDOWN
        )
        body = _body(m)
        assert body == {"text": "Новый", "format": "markdown"}

    def test_comment_id_required(self) -> None:
        with pytest.raises(ValueError):
            EditComment(message_id="mid.1")  # type: ignore[call-arg]


class TestDeleteComment:
    """DELETE /messages/{messageId}/comments."""

    def test_metadata(self) -> None:
        assert DeleteComment.__api_path__ == "/messages/{messageId}/comments"
        assert DeleteComment.__http_method__ == "DELETE"
        assert DeleteComment.__returning__ is SimpleQueryResult
        assert DeleteComment.__query_params__ == {"comment_id"}
        assert DeleteComment.__path_params__ == {"message_id": "messageId"}

    def test_body_empty(self) -> None:
        assert _body(DeleteComment(message_id="mid.1", comment_id="mid.c")) == {}


class TestGetComment:
    """GET /messages/{messageId}/comments/{commentId}."""

    def test_metadata(self) -> None:
        assert GetComment.__api_path__ == "/messages/{messageId}/comments/{commentId}"
        assert GetComment.__http_method__ == "GET"
        assert GetComment.__returning__ is CommentMessage
        assert GetComment.__query_params__ == frozenset()
        assert GetComment.__path_params__ == {
            "message_id": "messageId",
            "comment_id": "commentId",
        }

    def test_body_empty(self) -> None:
        assert _body(GetComment(message_id="mid.1", comment_id="mid.c")) == {}


# --- Сквозные тесты через AiohttpSession ---


class MockBot:
    """Мок бота с токеном."""

    token = "test-token-12345"


@pytest.fixture()
def session() -> AiohttpSession:
    return AiohttpSession(max_retries=1)


class TestSession:
    """Метод → запрос → разбор ответа."""

    async def test_get_comments(self, session: AiohttpSession) -> None:
        """Path messageId, query comment_ids через запятую, count; тела нет."""
        async with aresponses.ResponsesMockServer() as rsps:

            async def handler(request: aresponses.request) -> aresponses.Response:  # type: ignore[name-defined]
                assert request.query["comment_ids"] == "c1,c2"
                assert request.query["count"] == "5"
                assert request.query["before"] == "100"
                assert "after" not in request.query
                assert await request.read() == b""
                return aresponses.Response(
                    body=json.dumps({"messages": [COMMENT]}),
                    content_type="application/json",
                )

            rsps.add("platform-api2.max.ru", "/messages/mid.1/comments", "GET", handler)
            result = await session.make_request(
                MockBot(),
                GetComments(message_id="mid.1", comment_ids=["c1", "c2"], before=100, count=5),
            )

        assert isinstance(result, CommentMessageList)
        assert result.messages[0].body.text == "Круто"
        await session.close()

    async def test_send_comment(self, session: AiohttpSession) -> None:
        """POST: тело — NewCommentBody, disable_link_preview — в query."""
        async with aresponses.ResponsesMockServer() as rsps:

            async def handler(request: aresponses.request) -> aresponses.Response:  # type: ignore[name-defined]
                assert request.query["disable_link_preview"] == "true"
                assert json.loads(await request.read()) == {"text": "Круто", "format": "html"}
                return aresponses.Response(
                    body=json.dumps({"message": COMMENT}),
                    content_type="application/json",
                )

            rsps.add("platform-api2.max.ru", "/messages/mid.1/comments", "POST", handler)
            result = await session.make_request(
                MockBot(),
                SendComment(
                    message_id="mid.1",
                    disable_link_preview=True,
                    text="Круто",
                    format=TextFormat.HTML,
                ),
            )

        assert isinstance(result, SendCommentResult)
        assert result.message.body.mid == "mid.c1"
        await session.close()

    async def test_edit_comment(self, session: AiohttpSession) -> None:
        """PUT: comment_id в query, тело — текст."""
        async with aresponses.ResponsesMockServer() as rsps:

            async def handler(request: aresponses.request) -> aresponses.Response:  # type: ignore[name-defined]
                assert request.query["comment_id"] == "mid.c1"
                assert json.loads(await request.read()) == {"text": "Правка"}
                return aresponses.Response(
                    body=json.dumps({"success": True}),
                    content_type="application/json",
                )

            rsps.add("platform-api2.max.ru", "/messages/mid.1/comments", "PUT", handler)
            result = await session.make_request(
                MockBot(),
                EditComment(message_id="mid.1", comment_id="mid.c1", text="Правка"),
            )

        assert result.success is True
        await session.close()

    async def test_delete_comment(self, session: AiohttpSession) -> None:
        """DELETE: comment_id в query, без тела."""
        async with aresponses.ResponsesMockServer() as rsps:

            async def handler(request: aresponses.request) -> aresponses.Response:  # type: ignore[name-defined]
                assert request.query["comment_id"] == "mid.c1"
                assert await request.read() == b""
                return aresponses.Response(
                    body=json.dumps({"success": True}),
                    content_type="application/json",
                )

            rsps.add("platform-api2.max.ru", "/messages/mid.1/comments", "DELETE", handler)
            result = await session.make_request(
                MockBot(),
                DeleteComment(message_id="mid.1", comment_id="mid.c1"),
            )

        assert result.success is True
        await session.close()

    async def test_get_comment(self, session: AiohttpSession) -> None:
        """GET: оба path-параметра подставляются в URL."""
        async with aresponses.ResponsesMockServer() as rsps:
            rsps.add(
                "platform-api2.max.ru",
                "/messages/mid.1/comments/mid.c1",
                "GET",
                aresponses.Response(body=json.dumps(COMMENT), content_type="application/json"),
            )
            result = await session.make_request(
                MockBot(),
                GetComment(message_id="mid.1", comment_id="mid.c1"),
            )

        assert isinstance(result, CommentMessage)
        assert result.timestamp == 1700000000
        await session.close()
