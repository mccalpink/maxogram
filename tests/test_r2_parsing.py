"""Тесты r2-b: терпимый разбор неизвестных вложений, кнопок, разметки и прав админа.

Сценарии (Given–When–Then):
- Given сообщение с вложением неизвестного типа, When разбираем, Then остальные вложения целы,
  неизвестное сохраняет ``type`` и сырые поля, а в лог уходит один WARNING на тип.
- Given неизвестная кнопка/разметка внутри сообщения, When разбираем, Then сообщение цело.
- Given известный тип с битым payload, When разбираем, Then это по-прежнему ошибка.
- Given неизвестное право админа, When разбираем ChatMember/ChatAdmin, Then оно не роняет разбор.
- Given bot_removed без ``user``, When разбираем, Then апдейт валиден.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import pytest
from pydantic import TypeAdapter, ValidationError

from maxogram.enums import ChatAdminPermission
from maxogram.types import (
    BotRemovedUpdate,
    ChatAdminsList,
    ChatMembersList,
    GetUpdatesResult,
    InlineKeyboardAttachment,
    Message,
    PhotoAttachment,
    UnknownAttachment,
    UnknownButton,
    UnknownMarkup,
    _tolerant,
)
from maxogram.types.update import Update

if TYPE_CHECKING:
    from collections.abc import Iterator

PHOTO = {"type": "image", "payload": {"photo_id": 1, "url": "https://x/p.jpg", "token": "t"}}


def _message(**body: Any) -> dict[str, Any]:
    return {
        "recipient": {"chat_id": 1, "chat_type": "chat"},
        "timestamp": 1,
        "body": {"mid": "m1", "seq": 1, **body},
    }


@pytest.fixture(autouse=True)
def _reset_warned() -> Iterator[None]:
    _tolerant._warned.clear()
    yield
    _tolerant._warned.clear()


def test_unknown_attachment_keeps_other_attachments() -> None:
    future = {"type": "future_thing", "payload": {"a": 1}, "extra_field": "x"}
    msg = Message.model_validate(_message(attachments=[PHOTO, future, PHOTO]))

    atts = msg.body.attachments
    assert atts is not None
    assert [type(a) for a in atts] == [PhotoAttachment, UnknownAttachment, PhotoAttachment]
    unknown = atts[1]
    assert isinstance(unknown, UnknownAttachment)
    assert unknown.type == "future_thing"
    assert unknown.model_extra == {"payload": {"a": 1}, "extra_field": "x"}


def test_unknown_attachment_warning_once_per_type(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="maxogram.types._tolerant")
    data = _message(attachments=[{"type": "future_thing"}, {"type": "future_thing"}])
    Message.model_validate(data)
    Message.model_validate(data)
    Message.model_validate(_message(attachments=[{"type": "other_thing"}]))

    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert messages == [
        "unknown attachment type 'future_thing' in message",
        "unknown attachment type 'other_thing' in message",
    ]


def test_warning_names_update_type_in_get_updates(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="maxogram.types._tolerant")
    raw = {
        "updates": [
            {
                "update_type": "message_created",
                "timestamp": 1,
                "message": _message(attachments=[PHOTO, {"type": "future_thing"}]),
            }
        ],
        "marker": 5,
    }
    result = GetUpdatesResult.model_validate(raw)

    assert len(result.updates) == 1
    assert result.marker == 5
    assert [r.getMessage() for r in caplog.records] == [
        "unknown attachment type 'future_thing' in message_created"
    ]


def test_webhook_adapter_also_names_update_type(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="maxogram.types._tolerant")
    update = TypeAdapter(Update).validate_python(
        {
            "update_type": "message_edited",
            "timestamp": 1,
            "message": _message(attachments=[{"type": "future_thing"}]),
        }
    )
    assert update.update_type == "message_edited"
    assert [r.getMessage() for r in caplog.records] == [
        "unknown attachment type 'future_thing' in message_edited"
    ]


def test_unknown_button_inside_keyboard_keeps_message() -> None:
    keyboard = {
        "type": "inline_keyboard",
        "payload": {
            "buttons": [
                [
                    {"type": "callback", "text": "ok", "payload": "p"},
                    {"type": "future_button", "text": "новая", "foo": 1},
                ]
            ]
        },
    }
    msg = Message.model_validate(_message(attachments=[keyboard]))

    att = msg.body.attachments[0]  # type: ignore[index]
    assert isinstance(att, InlineKeyboardAttachment)
    button = att.payload.buttons[0][1]
    assert isinstance(button, UnknownButton)
    assert button.type == "future_button"
    assert button.model_extra == {"text": "новая", "foo": 1}


def test_unknown_markup_keeps_message() -> None:
    markup = [
        {"type": "strong", "from": 0, "length": 2},
        {"type": "spoiler", "from": 3, "length": 4},
    ]
    msg = Message.model_validate(_message(text="ab cdef", markup=markup))

    assert msg.body.markup is not None
    unknown = msg.body.markup[1]
    assert isinstance(unknown, UnknownMarkup)
    assert (unknown.type, unknown.from_, unknown.length) == ("spoiler", 3, 4)


def test_known_type_with_broken_payload_still_fails() -> None:
    with pytest.raises(ValidationError):
        Message.model_validate(_message(attachments=[{"type": "image"}]))


def test_missing_type_still_fails() -> None:
    with pytest.raises(ValidationError):
        Message.model_validate(_message(attachments=[{"payload": {}}]))


def test_unknown_attachment_roundtrip_dump() -> None:
    msg = Message.model_validate(_message(attachments=[{"type": "future_thing", "x": 1}]))
    dumped = msg.model_dump()
    assert dumped["body"]["attachments"] == [{"type": "future_thing", "x": 1}]


def test_chat_members_unknown_permission_does_not_fail() -> None:
    member = {
        "user_id": 1,
        "name": "A",
        "is_bot": False,
        "last_activity_time": 1,
        "last_access_time": 1,
        "is_owner": False,
        "is_admin": True,
        "join_time": 1,
        "permissions": ["write", "brand_new_permission"],
    }
    result = ChatMembersList.model_validate({"members": [member]})

    perms = result.members[0].permissions
    assert perms is not None
    assert perms == [ChatAdminPermission.WRITE, "brand_new_permission"]


def test_chat_admins_unknown_permission_does_not_fail() -> None:
    result = ChatAdminsList.model_validate(
        {"admins": [{"user_id": 1, "permissions": ["edit", "brand_new_permission"]}]}
    )
    assert result.admins[0].permissions == [ChatAdminPermission.EDIT, "brand_new_permission"]


def test_bot_removed_without_user() -> None:
    update = TypeAdapter(Update).validate_python(
        {"update_type": "bot_removed", "timestamp": 1, "chat_id": 5, "is_channel": False}
    )
    assert isinstance(update, BotRemovedUpdate)
    assert update.user is None
