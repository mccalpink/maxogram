"""Тесты для types/comment.py и Recipient.post_id.

Сценарии (Given-When-Then):
- Given полный JSON комментария, When разбираем CommentMessage, Then поля по схеме.
- Given JSON с recipient.post_id, When разбираем, Then post_id заполнен; без него — None.
- Given NewCommentBody, When model_dump(exclude_none=True), Then только заданные ключи.
- Given CommentMessage без sender/link/stat, Then они None (nullable).
"""

from __future__ import annotations

from maxogram.types.comment import (
    CommentLinkedMessage,
    CommentMessage,
    CommentMessageBody,
    CommentMessageList,
    NewCommentBody,
    SendCommentResult,
)
from maxogram.types.message import MessageStat, NewMessageLink, Recipient

USER_JSON = {
    "user_id": 111,
    "name": "Иван",
    "first_name": "Иван",
    "is_bot": False,
    "last_activity_time": 1711000000000,
}

COMMENT_JSON = {
    "sender": USER_JSON,
    "recipient": {"chat_id": -222, "chat_type": "channel", "post_id": "mid_post_1"},
    "timestamp": 1711000000000,
    "link": {
        "type": "reply",
        "sender": USER_JSON,
        "chat_id": -222,
        "message": {"mid": "mid_c0", "seq": 5, "text": "Исходный комментарий"},
    },
    "body": {
        "mid": "mid_c1",
        "seq": 6,
        "text": "Привет, жирный",
        "markup": [{"type": "strong", "from": 8, "length": 6}],
    },
    "stat": {"views": 10},
}


class TestCommentMessageBody:
    def test_minimal(self) -> None:
        body = CommentMessageBody(mid="mid_1", seq=1)
        assert body.text is None
        assert body.markup is None

    def test_no_attachments_field(self) -> None:
        assert "attachments" not in CommentMessageBody.model_fields


class TestCommentMessage:
    def test_parse_full(self) -> None:
        msg = CommentMessage.model_validate(COMMENT_JSON)
        assert msg.sender is not None
        assert msg.sender.user_id == 111
        assert msg.recipient.chat_type == "channel"
        assert msg.recipient.post_id == "mid_post_1"
        assert msg.timestamp == 1711000000000
        assert msg.body.mid == "mid_c1"
        assert msg.body.markup is not None
        assert len(msg.body.markup) == 1
        assert isinstance(msg.link, CommentLinkedMessage)
        assert msg.link.type == "reply"
        assert msg.link.chat_id == -222
        assert msg.link.message.mid == "mid_c0"
        assert isinstance(msg.stat, MessageStat)
        assert msg.stat.views == 10

    def test_nullable_fields(self) -> None:
        msg = CommentMessage.model_validate(
            {
                "sender": None,
                "recipient": {"chat_id": -222, "chat_type": "channel"},
                "timestamp": 1,
                "link": None,
                "body": {"mid": "m", "seq": 1},
                "stat": None,
            }
        )
        assert msg.sender is None
        assert msg.link is None
        assert msg.stat is None

    def test_optional_fields_absent(self) -> None:
        msg = CommentMessage.model_validate(
            {
                "recipient": {"chat_type": "channel"},
                "timestamp": 1,
                "body": {"mid": "m", "seq": 1},
            }
        )
        assert msg.sender is None
        assert msg.link is None
        assert msg.stat is None


class TestCommentLinkedMessage:
    def test_minimal(self) -> None:
        link = CommentLinkedMessage.model_validate(
            {"type": "forward", "message": {"mid": "m", "seq": 1}}
        )
        assert link.type == "forward"
        assert link.sender is None
        assert link.chat_id is None


class TestCommentMessageList:
    def test_parse(self) -> None:
        lst = CommentMessageList.model_validate({"messages": [COMMENT_JSON, COMMENT_JSON]})
        assert len(lst.messages) == 2
        assert lst.messages[0].body.text == "Привет, жирный"

    def test_empty(self) -> None:
        assert CommentMessageList.model_validate({"messages": []}).messages == []


class TestSendCommentResult:
    def test_parse(self) -> None:
        res = SendCommentResult.model_validate({"message": COMMENT_JSON})
        assert res.message.body.mid == "mid_c1"


class TestNewCommentBody:
    def test_dump_text_and_format(self) -> None:
        body = NewCommentBody(text="Привет", format="markdown")
        assert body.model_dump(exclude_none=True) == {"text": "Привет", "format": "markdown"}

    def test_dump_with_link(self) -> None:
        body = NewCommentBody(text="Ответ", link=NewMessageLink(type="reply", mid="mid_c0"))
        assert body.model_dump(exclude_none=True) == {
            "text": "Ответ",
            "link": {"type": "reply", "mid": "mid_c0"},
        }

    def test_no_attachments_and_notify(self) -> None:
        assert "attachments" not in NewCommentBody.model_fields
        assert "notify" not in NewCommentBody.model_fields

    def test_empty(self) -> None:
        assert NewCommentBody().model_dump(exclude_none=True) == {}


class TestRecipientPostId:
    def test_with_post_id(self) -> None:
        r = Recipient(chat_id=-222, chat_type="channel", post_id="mid_post_1")
        assert r.post_id == "mid_post_1"

    def test_without_post_id(self) -> None:
        r = Recipient(chat_id=222, chat_type="dialog")
        assert r.post_id is None
