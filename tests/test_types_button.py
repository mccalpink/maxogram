"""Тесты для types/button.py — Button discriminated union."""

from __future__ import annotations

import warnings

import pytest
from pydantic import TypeAdapter, ValidationError

from maxogram.enums import Intent
from maxogram.types.button import (
    Button,
    CallbackButton,
    ChatButton,
    ClipboardButton,
    LinkButton,
    MessageButton,
    OpenAppButton,
    RequestContactButton,
    RequestGeoLocationButton,
)

button_adapter = TypeAdapter(Button)


class TestButtonDiscriminator:
    """Discriminated union по полю type."""

    def test_callback(self) -> None:
        obj = button_adapter.validate_python(
            {"type": "callback", "text": "OK", "payload": "action_ok"}
        )
        assert isinstance(obj, CallbackButton)
        assert obj.text == "OK"
        assert obj.payload == "action_ok"
        assert obj.intent is None

    def test_callback_with_intent(self) -> None:
        """Given intent в ответе, When разбор, Then значение сохранено, без предупреждений."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            obj = button_adapter.validate_python(
                {"type": "callback", "text": "Delete", "payload": "del", "intent": "negative"}
            )
        assert isinstance(obj, CallbackButton)
        assert obj.intent == "negative"

    def test_link(self) -> None:
        obj = button_adapter.validate_python(
            {"type": "link", "text": "Open", "url": "https://example.com"}
        )
        assert isinstance(obj, LinkButton)
        assert obj.url == "https://example.com"

    def test_request_contact(self) -> None:
        obj = button_adapter.validate_python({"type": "request_contact", "text": "Share contact"})
        assert isinstance(obj, RequestContactButton)

    def test_request_geo_location(self) -> None:
        obj = button_adapter.validate_python(
            {"type": "request_geo_location", "text": "Share location", "quick": True}
        )
        assert isinstance(obj, RequestGeoLocationButton)
        assert obj.quick is True

    def test_message(self) -> None:
        obj = button_adapter.validate_python({"type": "message", "text": "Say hi"})
        assert isinstance(obj, MessageButton)
        assert obj.text == "Say hi"

    def test_open_app(self) -> None:
        obj = button_adapter.validate_python(
            {
                "type": "open_app",
                "text": "App",
                "web_app": "my_bot",
                "payload": "p-1",
                "contact_id": 42,
            }
        )
        assert isinstance(obj, OpenAppButton)
        assert obj.web_app == "my_bot"
        assert obj.payload == "p-1"
        assert obj.contact_id == 42

    def test_open_app_optional_fields(self) -> None:
        obj = button_adapter.validate_python({"type": "open_app", "text": "App", "web_app": "b"})
        assert isinstance(obj, OpenAppButton)
        assert obj.payload is None
        assert obj.contact_id is None

    def test_open_app_requires_web_app(self) -> None:
        with pytest.raises(ValidationError):
            button_adapter.validate_python({"type": "open_app", "text": "App"})

    def test_clipboard(self) -> None:
        obj = button_adapter.validate_python(
            {"type": "clipboard", "text": "Copy", "payload": "secret"}
        )
        assert isinstance(obj, ClipboardButton)
        assert obj.payload == "secret"

    def test_clipboard_requires_payload(self) -> None:
        with pytest.raises(ValidationError):
            button_adapter.validate_python({"type": "clipboard", "text": "Copy"})

    def test_chat(self) -> None:
        """Given chat-кнопка в ответе, When разбор, Then без предупреждений."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            obj = button_adapter.validate_python(
                {
                    "type": "chat",
                    "text": "Create chat",
                    "chat_title": "New chat",
                    "start_payload": "start_data",
                }
            )
        assert isinstance(obj, ChatButton)
        assert obj.chat_title == "New chat"


class TestButtonRoundTrip:
    def test_callback_round_trip(self) -> None:
        btn = CallbackButton(text="OK", payload="action")
        dumped = btn.model_dump()
        obj = button_adapter.validate_python(dumped)
        assert isinstance(obj, CallbackButton)
        assert obj.text == "OK"
        assert obj.payload == "action"


class TestDeprecations:
    """Устаревшие: chat-кнопка и intent."""

    def test_callback_dump_without_intent(self) -> None:
        """Given кнопка без intent, When dump(exclude_none), Then intent не уходит."""
        dumped = CallbackButton(text="t", payload="p").model_dump(exclude_none=True)
        assert dumped == {"type": "callback", "text": "t", "payload": "p"}

    def test_callback_intent_model_validate_no_warning(self) -> None:
        """Given входящий callback с intent, When model_validate, Then без предупреждений."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            btn = CallbackButton.model_validate(
                {"type": "callback", "text": "t", "payload": "p", "intent": "default"}
            )
        assert btn.intent == "default"

    def test_callback_intent_direct_creation_no_warning(self) -> None:
        """Given intent, When прямое создание модели, Then без предупреждений (warn — билдер)."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            btn = CallbackButton(text="t", payload="p", intent=Intent.POSITIVE)
        assert btn.intent == "positive"

    def test_chat_button_no_warning(self) -> None:
        """Given ChatButton, When создание и model_validate, Then без предупреждений."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ChatButton(text="Create")
            ChatButton.model_validate({"type": "chat", "text": "Create", "chat_title": "x"})


class TestNewButtonsSerialization:
    def test_open_app_dump(self) -> None:
        btn = OpenAppButton(text="App", web_app="bot", payload="x", contact_id=7)
        assert btn.model_dump(exclude_none=True) == {
            "type": "open_app",
            "text": "App",
            "web_app": "bot",
            "payload": "x",
            "contact_id": 7,
        }

    def test_open_app_dump_minimal(self) -> None:
        btn = OpenAppButton(text="App", web_app="bot")
        assert btn.model_dump(exclude_none=True) == {
            "type": "open_app",
            "text": "App",
            "web_app": "bot",
        }

    def test_clipboard_dump(self) -> None:
        btn = ClipboardButton(text="Copy", payload="abc")
        assert btn.model_dump(exclude_none=True) == {
            "type": "clipboard",
            "text": "Copy",
            "payload": "abc",
        }

    def test_message_dump(self) -> None:
        assert MessageButton(text="Hi").model_dump() == {"type": "message", "text": "Hi"}


class TestKeyboardParsing:
    def test_keyboard_with_new_buttons(self) -> None:
        """Given клавиатура с message/open_app/clipboard, When разбор, Then все типы распознаны."""
        raw = [
            [{"type": "message", "text": "m"}],
            [{"type": "open_app", "text": "o", "web_app": "bot"}],
            [{"type": "clipboard", "text": "c", "payload": "x"}],
        ]
        rows = TypeAdapter(list[list[Button]]).validate_python(raw)
        assert [type(r[0]) for r in rows] == [MessageButton, OpenAppButton, ClipboardButton]
