"""Тесты r2-c: ответы на комментарии комментариями, не-объектный JSON в вебхуке."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from maxogram.client.bot import Bot
from maxogram.dispatcher.dispatcher import Dispatcher
from maxogram.enums import MessageLinkType, TextFormat
from maxogram.types.message import Message
from maxogram.webhook.handler import WebhookHandler

COMMENT_JSON = {
    "sender": {"user_id": 111, "name": "Иван", "is_bot": False},
    "recipient": {"chat_id": 222, "chat_type": "channel", "post_id": "post_1"},
    "timestamp": 1711000000000,
    "body": {"mid": "comment_1", "seq": 1, "text": "Коммент"},
}


def _comment() -> Message:
    msg = Message.model_validate(COMMENT_JSON)
    bot = AsyncMock()
    msg.set_bot(bot)
    return msg


class TestCommentAnswer:
    """answer()/reply() в контексте комментария отвечают комментарием."""

    @pytest.mark.asyncio
    async def test_answer_sends_comment(self) -> None:
        msg = _comment()
        await msg.answer("ответ", format=TextFormat.MARKDOWN)
        msg.bot.send_comment.assert_called_once_with(
            message_id="post_1", text="ответ", link=None, format=TextFormat.MARKDOWN
        )
        msg.bot.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_reply_sends_comment_with_reply_link(self) -> None:
        msg = _comment()
        await msg.reply("ответ")
        msg.bot.send_comment.assert_called_once()
        kwargs = msg.bot.send_comment.call_args.kwargs
        assert kwargs["message_id"] == "post_1"
        assert kwargs["link"].type == MessageLinkType.REPLY
        assert kwargs["link"].mid == "comment_1"
        msg.bot.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_answer_with_attachments_raises(self) -> None:
        msg = _comment()
        with pytest.raises(ValueError, match="не поддерживают вложения"):
            await msg.answer("x", attachments=[MagicMock()])
        msg.bot.send_comment.assert_not_called()

    @pytest.mark.asyncio
    async def test_reply_with_attachments_raises(self) -> None:
        msg = _comment()
        with pytest.raises(ValueError, match="не поддерживают вложения"):
            await msg.reply("x", attachments=[MagicMock()])

    @pytest.mark.asyncio
    async def test_regular_message_still_uses_send_message(self) -> None:
        data = {**COMMENT_JSON, "recipient": {"chat_id": 222, "chat_type": "channel"}}
        msg = Message.model_validate(data)
        msg.set_bot(AsyncMock())
        await msg.answer("x")
        msg.bot.send_message.assert_called_once()
        msg.bot.send_comment.assert_not_called()


class TestWebhookNonObjectJson:
    """Тело JSON не объект → 400, а не 500."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "body", ["[]", '[{"update_type": "message_created"}]', '"str"', "42", "null"]
    )
    async def test_non_object_json_returns_400(self, body: str) -> None:
        dp = MagicMock(spec=Dispatcher)
        dp.feed_update = AsyncMock()
        bot = AsyncMock(spec=Bot)
        bot.token = "t"
        application = web.Application()
        WebhookHandler(dispatcher=dp, bot=bot).register(application, path="/webhook")
        client = TestClient(TestServer(application))
        await client.start_server()
        try:
            resp = await client.post(
                "/webhook", data=body, headers={"Content-Type": "application/json"}
            )
            payload: dict[str, Any] = await resp.json()
        finally:
            await client.close()
        assert resp.status == 400
        assert payload["ok"] is False
        dp.feed_update.assert_not_called()
