"""Тесты для types/update.py — Update discriminated union (22 типа)."""

from __future__ import annotations

import logging

import pytest
from pydantic import TypeAdapter

from maxogram.types.update import (
    BotAddedUpdate,
    BotAdminPermissionsChangedUpdate,
    BotRemovedUpdate,
    BotStartedUpdate,
    BotStoppedUpdate,
    ChatTitleChangedUpdate,
    CommentCreatedUpdate,
    CommentEditedUpdate,
    CommentRemovedUpdate,
    DialogClearedUpdate,
    DialogMutedUpdate,
    DialogRemovedUpdate,
    DialogUnmutedUpdate,
    GetUpdatesResult,
    MessageCallbackUpdate,
    MessageChatCreatedUpdate,
    MessageConstructedUpdate,
    MessageConstructionRequestUpdate,
    MessageCreatedUpdate,
    MessageEditedUpdate,
    MessageRemovedUpdate,
    Update,
    UserAddedUpdate,
    UserRemovedUpdate,
)

update_adapter = TypeAdapter(Update)

USER_DATA = {
    "user_id": 111,
    "name": "Иван",
    "first_name": "Иван",
    "is_bot": False,
    "last_activity_time": 1711000000000,
}

MESSAGE_DATA = {
    "sender": USER_DATA,
    "recipient": {"chat_id": 222, "chat_type": "dialog"},
    "timestamp": 1711000000000,
    "body": {"mid": "mid_12345", "seq": 1, "text": "Привет"},
}


class TestUpdateDiscriminator:
    """Discriminated union по полю update_type."""

    def test_message_created(self) -> None:
        data = {
            "update_type": "message_created",
            "timestamp": 1711000000000,
            "message": MESSAGE_DATA,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageCreatedUpdate)
        assert obj.message.body.text == "Привет"

    def test_message_callback(self) -> None:
        data = {
            "update_type": "message_callback",
            "timestamp": 1711000000000,
            "callback": {
                "timestamp": 1711000000000,
                "callback_id": "cb_1",
                "payload": "action",
                "user": USER_DATA,
            },
            "message": MESSAGE_DATA,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageCallbackUpdate)
        assert obj.callback.callback_id == "cb_1"

    def test_message_edited(self) -> None:
        data = {
            "update_type": "message_edited",
            "timestamp": 1711000000000,
            "message": MESSAGE_DATA,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageEditedUpdate)

    def test_message_removed(self) -> None:
        data = {
            "update_type": "message_removed",
            "timestamp": 1711000000000,
            "message_id": "mid_12345",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageRemovedUpdate)
        assert obj.message_id == "mid_12345"

    def test_message_chat_created(self) -> None:
        data = {
            "update_type": "message_chat_created",
            "timestamp": 1711000000000,
            "chat": {"chat_id": 333},
            "message_id": "mid_1",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageChatCreatedUpdate)

    def test_message_construction_request(self) -> None:
        data = {
            "update_type": "message_construction_request",
            "timestamp": 1711000000000,
            "user": USER_DATA,
            "session_id": "sess_1",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageConstructionRequestUpdate)
        assert obj.session_id == "sess_1"

    def test_message_constructed(self) -> None:
        data = {
            "update_type": "message_constructed",
            "timestamp": 1711000000000,
            "session_id": "sess_1",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageConstructedUpdate)

    def test_bot_started(self) -> None:
        data = {
            "update_type": "bot_started",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
            "payload": "deep_link",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotStartedUpdate)
        assert obj.chat_id == 222
        assert obj.payload == "deep_link"

    def test_bot_added(self) -> None:
        data = {
            "update_type": "bot_added",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
            "is_channel": True,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotAddedUpdate)
        assert obj.is_channel is True

    def test_bot_removed(self) -> None:
        data = {
            "update_type": "bot_removed",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotRemovedUpdate)

    def test_user_added(self) -> None:
        data = {
            "update_type": "user_added",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
            "inviter_id": 999,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, UserAddedUpdate)
        assert obj.inviter_id == 999

    def test_user_removed(self) -> None:
        data = {
            "update_type": "user_removed",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
            "admin_id": 888,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, UserRemovedUpdate)
        assert obj.admin_id == 888

    def test_chat_title_changed(self) -> None:
        data = {
            "update_type": "chat_title_changed",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": USER_DATA,
            "title": "New Title",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, ChatTitleChangedUpdate)
        assert obj.title == "New Title"


class TestUpdateWithLocale:
    """Webhook-обновления содержат user_locale."""

    def test_message_created_with_locale(self) -> None:
        data = {
            "update_type": "message_created",
            "timestamp": 1711000000000,
            "message": MESSAGE_DATA,
            "user_locale": "ru",
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, MessageCreatedUpdate)
        assert obj.user_locale == "ru"


class TestGetUpdatesResult:
    """Тест результата long polling."""

    def test_parse(self) -> None:
        data = {
            "updates": [
                {
                    "update_type": "message_created",
                    "timestamp": 1711000000000,
                    "message": MESSAGE_DATA,
                },
                {
                    "update_type": "bot_started",
                    "timestamp": 1711000000000,
                    "chat_id": 222,
                    "user": USER_DATA,
                },
            ],
            "marker": 789,
        }
        result = GetUpdatesResult.model_validate(data)
        assert len(result.updates) == 2
        assert isinstance(result.updates[0], MessageCreatedUpdate)
        assert isinstance(result.updates[1], BotStartedUpdate)
        assert result.marker == 789


class TestUpdateRoundTrip:
    """Round-trip: validate → dump → validate."""

    def test_message_created_round_trip(self) -> None:
        data = {
            "update_type": "message_created",
            "timestamp": 1711000000000,
            "message": MESSAGE_DATA,
        }
        obj = update_adapter.validate_python(data)
        dumped = obj.model_dump()
        obj2 = update_adapter.validate_python(dumped)
        assert isinstance(obj2, MessageCreatedUpdate)
        assert obj2.message.body.text == "Привет"


NEW_EVENTS = [
    (
        "comment_created",
        CommentCreatedUpdate,
        {"message": MESSAGE_DATA},
    ),
    (
        "comment_edited",
        CommentEditedUpdate,
        {"message": MESSAGE_DATA},
    ),
    (
        "comment_removed",
        CommentRemovedUpdate,
        {"message_id": "mid_1", "chat_id": 222, "post_id": "mid_0", "user_id": 111},
    ),
    ("bot_stopped", BotStoppedUpdate, {"chat_id": 222, "user": USER_DATA, "user_locale": "ru"}),
    ("dialog_cleared", DialogClearedUpdate, {"chat_id": 222, "user": USER_DATA}),
    ("dialog_removed", DialogRemovedUpdate, {"chat_id": 222, "user": USER_DATA}),
    (
        "dialog_muted",
        DialogMutedUpdate,
        {"chat_id": 222, "user": USER_DATA, "muted_until": 1711999999000},
    ),
    ("dialog_unmuted", DialogUnmutedUpdate, {"chat_id": 222, "user": USER_DATA}),
    (
        "bot_admin_permissions_changed",
        BotAdminPermissionsChangedUpdate,
        {
            "chat_id": 222,
            "user_id": 111,
            "bot_id": 999,
            "is_channel": True,
            "is_admin": True,
            "permissions": ["read_all_messages", "write"],
        },
    ),
]


class TestNewUpdates:
    """Новые события схемы v0.0.34."""

    @pytest.mark.parametrize(("update_type", "cls", "fields"), NEW_EVENTS)
    def test_parse(self, update_type: str, cls: type, fields: dict[str, object]) -> None:
        """Given payload по схеме, When разбор, Then нужный класс."""
        data = {"update_type": update_type, "timestamp": 1711000000000, **fields}
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, cls)
        assert obj.update_type == update_type

    def test_comment_removed_fields(self) -> None:
        data = {
            "update_type": "comment_removed",
            "timestamp": 1,
            "message_id": "m",
            "chat_id": 2,
            "post_id": "p",
            "user_id": 3,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, CommentRemovedUpdate)
        assert (obj.message_id, obj.chat_id, obj.post_id, obj.user_id) == ("m", 2, "p", 3)

    def test_dialog_muted_until(self) -> None:
        data = {
            "update_type": "dialog_muted",
            "timestamp": 1,
            "chat_id": 2,
            "user": USER_DATA,
            "muted_until": 5,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, DialogMutedUpdate)
        assert obj.muted_until == 5

    def test_admin_permissions(self) -> None:
        data = {
            "update_type": "bot_admin_permissions_changed",
            "timestamp": 1,
            "chat_id": 2,
            "user_id": 3,
            "bot_id": 4,
            "is_channel": False,
            "is_admin": False,
        }
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotAdminPermissionsChangedUpdate)
        assert obj.permissions is None
        assert obj.bot_id == 4


class TestChangedFields:
    """bot_added без user, is_channel у user_added/user_removed."""

    def test_bot_added_without_user(self) -> None:
        data = {"update_type": "bot_added", "timestamp": 1, "chat_id": 2, "is_channel": False}
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotAddedUpdate)
        assert obj.user is None

    def test_bot_added_with_user(self) -> None:
        data = {"update_type": "bot_added", "timestamp": 1, "chat_id": 2, "user": USER_DATA}
        obj = update_adapter.validate_python(data)
        assert isinstance(obj, BotAddedUpdate)
        assert obj.user is not None
        assert obj.user.user_id == 111

    @pytest.mark.parametrize(
        ("update_type", "cls"),
        [("user_added", UserAddedUpdate), ("user_removed", UserRemovedUpdate)],
    )
    def test_is_channel(self, update_type: str, cls: type) -> None:
        base = {"update_type": update_type, "timestamp": 1, "chat_id": 2, "user": USER_DATA}
        with_flag = update_adapter.validate_python({**base, "is_channel": True})
        assert isinstance(with_flag, cls)
        assert with_flag.is_channel is True
        default = update_adapter.validate_python(base)
        assert default.is_channel is False


class TestGetUpdatesResultResilience:
    """D4: одно неизвестное/битое событие не валит пачку."""

    VALID_MUTED = {
        "update_type": "dialog_muted",
        "timestamp": 1,
        "chat_id": 2,
        "user": USER_DATA,
        "muted_until": 3,
    }
    VALID_CREATED = {"update_type": "message_created", "timestamp": 1, "message": MESSAGE_DATA}

    def test_created_and_muted(self) -> None:
        """Given [message_created, dialog_muted], Then разобраны оба."""
        result = GetUpdatesResult.model_validate(
            {"updates": [self.VALID_CREATED, self.VALID_MUTED], "marker": 5}
        )
        assert isinstance(result.updates[0], MessageCreatedUpdate)
        assert isinstance(result.updates[1], DialogMutedUpdate)
        assert result.marker == 5

    def test_unknown_type_skipped_with_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        """Given неизвестный update_type, Then пропуск, warning с типом, marker на месте."""
        future = {"update_type": "some_future_event", "timestamp": 1}
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate(
                {"updates": [future, self.VALID_MUTED], "marker": 42}
            )
        assert len(result.updates) == 1
        assert isinstance(result.updates[0], DialogMutedUpdate)
        assert result.marker == 42
        warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        assert "some_future_event" in warnings[0].getMessage()

    def test_broken_known_skipped_with_error(self, caplog: pytest.LogCaptureFixture) -> None:
        """Given message_created без message, Then пропуск, error, валидное остаётся."""
        broken = {"update_type": "message_created", "timestamp": 1}
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate(
                {"updates": [broken, self.VALID_MUTED], "marker": 7}
            )
        assert len(result.updates) == 1
        assert isinstance(result.updates[0], DialogMutedUpdate)
        assert result.marker == 7
        errors = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(errors) == 1
        assert "message_created" in errors[0].getMessage()

    def test_non_dict_skipped_with_error(self, caplog: pytest.LogCaptureFixture) -> None:
        """Given не-dict элемент, Then пропуск и error."""
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate(
                {"updates": ["junk", None, self.VALID_MUTED], "marker": 1}
            )
        assert len(result.updates) == 1
        assert len([r for r in caplog.records if r.levelno == logging.ERROR]) == 2

    def test_missing_update_type_skipped(self, caplog: pytest.LogCaptureFixture) -> None:
        """Given dict без update_type, Then пропуск (error), пачка цела."""
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate(
                {"updates": [{"timestamp": 1}, self.VALID_MUTED]}
            )
        assert len(result.updates) == 1
        assert result.marker is None
        assert any(r.levelno == logging.ERROR for r in caplog.records)

    def test_all_broken_keeps_marker(self) -> None:
        result = GetUpdatesResult.model_validate(
            {"updates": [{"update_type": "x", "timestamp": 1}], "marker": 9}
        )
        assert result.updates == []
        assert result.marker == 9

    def test_ready_objects_pass_through(self) -> None:
        """Given готовые объекты Update, Then остаются как есть."""
        obj = update_adapter.validate_python(self.VALID_MUTED)
        result = GetUpdatesResult(updates=[obj], marker=1)
        assert result.updates == [obj]

    def test_non_validation_error_skips_only_that_item(
        self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Given разбор одного элемента бросает не-ValidationError, Then остальные разобраны.

        marker сохранён, в логе error с update_type и классом исключения; секретный
        текст из входных данных в лог не попадает.
        """
        from maxogram.types import update as update_module

        real = update_module._update_adapter.validate_python
        secret_text = "СЕКРЕТНЫЙ-ТЕКСТ-ПОЛЬЗОВАТЕЛЯ"

        def flaky(item: object, *args: object, **kwargs: object) -> object:
            if isinstance(item, dict) and item.get("update_type") == "message_created":
                raise RuntimeError("сбой разбора")
            return real(item, *args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(update_module._update_adapter, "validate_python", flaky)
        created = {
            **self.VALID_CREATED,
            "message": {**MESSAGE_DATA, "body": {"mid": "m", "seq": 1, "text": secret_text}},
        }
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate(
                {"updates": [created, self.VALID_MUTED], "marker": 11}
            )
        assert len(result.updates) == 1
        assert isinstance(result.updates[0], DialogMutedUpdate)
        assert result.marker == 11
        errors = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(errors) == 1
        text = errors[0].getMessage()
        assert "message_created" in text
        assert "RuntimeError" in text
        assert secret_text not in caplog.text

    def test_warning_as_error_skips_item(self, caplog: pytest.LogCaptureFixture) -> None:
        """Given предупреждение, превращённое в ошибку (-W error), Then элемент пропущен."""
        import warnings

        from pydantic import BaseModel

        from maxogram.types import update as update_module

        class _Warns(BaseModel):
            update_type: str = "x"

            def __init__(self, **data: object) -> None:
                warnings.warn("устарело", DeprecationWarning, stacklevel=2)
                super().__init__(**data)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with pytest.MonkeyPatch.context() as mp:
                mp.setattr(
                    update_module._update_adapter,
                    "validate_python",
                    lambda item, *a, **k: _Warns(),
                )
                with caplog.at_level(logging.ERROR, logger="maxogram.types.update"):
                    result = GetUpdatesResult.model_validate(
                        {"updates": [{"update_type": "x"}], "marker": 3}
                    )
        assert result.updates == []
        assert result.marker == 3
        assert any("DeprecationWarning" in r.getMessage() for r in caplog.records)

    def test_validation_error_log_has_no_input_value(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Given битое событие с текстом, Then в логе loc/msg, но не входные данные."""
        secret_text = "СЕКРЕТНЫЙ-ТЕКСТ-ПОЛЬЗОВАТЕЛЯ"
        broken = {
            "update_type": "message_removed",
            "timestamp": 1,
            "message_id": 12345,  # не строка -> ValidationError
            "chat_id": secret_text,  # не число -> значение попадает в input_value
        }
        with caplog.at_level(logging.WARNING, logger="maxogram.types.update"):
            result = GetUpdatesResult.model_validate({"updates": [broken]})
        assert result.updates == []
        assert any(r.levelno == logging.ERROR for r in caplog.records)
        assert secret_text not in caplog.text
