"""Тесты Bot — фасад над Session для Max Bot API."""

from __future__ import annotations

import inspect
import json
import warnings
from typing import TYPE_CHECKING, Any

import pytest

from maxogram.client.bot import Bot
from maxogram.client.session.aiohttp import AiohttpSession
from maxogram.client.session.base import BaseSession
from maxogram.enums import SenderAction, UploadType
from maxogram.methods.base import MaxMethod
from maxogram.methods.bot import EditMyCommands, EditMyInfo
from maxogram.methods.callback import AnswerOnCallback, Construct
from maxogram.methods.chat import (
    DeleteChat,
    EditChat,
    GetChat,
    GetChatByLink,
    GetChats,
    SendAction,
)
from maxogram.methods.comment import (
    DeleteComment,
    EditComment,
    GetComment,
    GetComments,
    SendComment,
)
from maxogram.methods.member import AddAdmins, AddMembers, RemoveAdmin
from maxogram.methods.message import (
    DeleteMessage,
    EditMessage,
    GetMessages,
    SendMessage,
)
from maxogram.methods.pin import PinMessage
from maxogram.methods.subscription import Subscribe
from maxogram.methods.update import GetUpdates
from maxogram.methods.upload import GetUploadUrl
from maxogram.methods.video import GetVideoAttachmentDetails
from maxogram.types.base import MaxObject
from maxogram.types.chat import ChatAdmin
from maxogram.types.user import BotCommand, BotInfo

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


# ---------------------------------------------------------------------------
# MockSession
# ---------------------------------------------------------------------------


class MockSession(BaseSession):
    """Мок-сессия для тестирования Bot."""

    def __init__(self) -> None:
        super().__init__()
        self.last_method: MaxMethod[Any] | None = None
        self.call_count: int = 0
        self._closed: bool = False
        self._responses: dict[type, dict[str, Any]] = {}

    def set_response(self, method_type: type, data: dict[str, Any]) -> None:
        """Задать ответ для конкретного типа метода."""
        self._responses[method_type] = data

    async def make_request(
        self,
        bot: Any,
        method: MaxMethod[Any],
        timeout: float | None = None,
    ) -> Any:
        """Запомнить вызов, вернуть ответ через check_response."""
        self.last_method = method
        self.call_count += 1
        response_data = self._responses.get(type(method), {"success": True})
        return self.check_response(method, 200, json.dumps(response_data))

    async def stream_content(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        timeout: float = 30.0,
        chunk_size: int = 65536,
    ) -> AsyncGenerator[bytes, None]:
        """Пустой поток."""
        yield b""

    async def close(self) -> None:
        """Пометить сессию закрытой."""
        self._closed = True


# ---------------------------------------------------------------------------
# Фикстуры
# ---------------------------------------------------------------------------

BOT_INFO_DATA: dict[str, Any] = {
    "user_id": 123,
    "name": "TestBot",
    "is_bot": True,
    "last_activity_time": 1700000000,
}

SIMPLE_OK: dict[str, Any] = {"success": True}

CHAT_DATA: dict[str, Any] = {
    "chat_id": 42,
    "type": "chat",
    "status": "active",
    "last_event_time": 1700000000,
    "participants_count": 2,
    "is_public": False,
}

COMMENT_DATA: dict[str, Any] = {
    "recipient": {"chat_id": 1, "chat_type": "chat"},
    "timestamp": 1700000000,
    "body": {"mid": "c1", "seq": 1, "text": "hi"},
}

SEND_MESSAGE_DATA: dict[str, Any] = {
    "message": {
        "sender": {
            "user_id": 123,
            "name": "TestBot",
            "is_bot": True,
            "last_activity_time": 1700000000,
        },
        "recipient": {"chat_id": 1, "chat_type": "chat"},
        "timestamp": 1700000000,
        "body": {"mid": "mid.001", "seq": 1, "text": "hello"},
    },
}

MESSAGE_DATA: dict[str, Any] = {
    "sender": {
        "user_id": 123,
        "name": "TestBot",
        "is_bot": True,
        "last_activity_time": 1700000000,
    },
    "recipient": {"chat_id": 1, "chat_type": "chat"},
    "timestamp": 1700000000,
    "body": {"mid": "mid.002", "seq": 2, "text": "test"},
}

MESSAGE_LIST_DATA: dict[str, Any] = {
    "messages": [MESSAGE_DATA],
}

UPLOAD_ENDPOINT_DATA: dict[str, Any] = {
    "url": "https://upload.example.com/file",
}

GET_UPDATES_DATA: dict[str, Any] = {
    "updates": [],
    "marker": None,
}


@pytest.fixture
def session() -> MockSession:
    """MockSession с дефолтными ответами."""
    s = MockSession()
    s.set_response(type(None), SIMPLE_OK)  # fallback
    return s


@pytest.fixture
def bot(session: MockSession) -> Bot:
    """Bot с MockSession."""
    return Bot(token="test-token-123", session=session)


# ---------------------------------------------------------------------------
# Тесты инициализации
# ---------------------------------------------------------------------------


class TestBotInit:
    """Тесты __init__."""

    def test_token_stored(self, bot: Bot) -> None:
        """Token сохраняется как атрибут."""
        assert bot.token == "test-token-123"

    def test_session_assigned(self, bot: Bot, session: MockSession) -> None:
        """Переданная session назначается."""
        assert bot.session is session

    async def test_default_session_is_aiohttp(self) -> None:
        """Без session — создаётся AiohttpSession."""
        bot = Bot(token="tok")
        try:
            assert isinstance(bot.session, AiohttpSession)
        finally:
            await bot.close()


# ---------------------------------------------------------------------------
# Тесты __call__
# ---------------------------------------------------------------------------


class TestBotCall:
    """Тесты __call__ — вызов метода через session."""

    async def test_call_invokes_session(self, bot: Bot, session: MockSession) -> None:
        """__call__ вызывает session, результат — correct type."""
        from maxogram.methods.bot import GetMyInfo

        session.set_response(GetMyInfo, BOT_INFO_DATA)
        result = await bot(GetMyInfo())

        assert isinstance(result, BotInfo)
        assert result.user_id == 123
        assert result.name == "TestBot"
        assert session.call_count == 1

    async def test_set_bot_propagation(self, bot: Bot, session: MockSession) -> None:
        """Результат MaxObject получает _bot == bot."""
        from maxogram.methods.bot import GetMyInfo

        session.set_response(GetMyInfo, BOT_INFO_DATA)
        result = await bot(GetMyInfo())

        assert isinstance(result, MaxObject)
        assert result._bot is bot


# ---------------------------------------------------------------------------
# Тест me() — кэширование
# ---------------------------------------------------------------------------


class TestBotMe:
    """Тест me() — кэширование."""

    async def test_me_cached(self, bot: Bot, session: MockSession) -> None:
        """2 вызова me() → 1 вызов session."""
        from maxogram.methods.bot import GetMyInfo

        session.set_response(GetMyInfo, BOT_INFO_DATA)

        result1 = await bot.me()
        result2 = await bot.me()

        assert result1 is result2
        assert session.call_count == 1
        assert result1.user_id == 123


# ---------------------------------------------------------------------------
# Тест context manager
# ---------------------------------------------------------------------------


class TestBotContextManager:
    """Тест async context manager."""

    async def test_context_manager_closes_session(self, session: MockSession) -> None:
        """async with bot → close() вызывается."""
        async with Bot(token="tok", session=session):
            assert not session._closed

        assert session._closed


# ---------------------------------------------------------------------------
# Тесты shortcut-методов
# ---------------------------------------------------------------------------


class TestShortcutSendMessage:
    """send_message — создаёт SendMessage с правильными параметрами."""

    async def test_send_message(self, bot: Bot, session: MockSession) -> None:
        """send_message передаёт все параметры в SendMessage."""
        session.set_response(SendMessage, SEND_MESSAGE_DATA)

        await bot.send_message(
            chat_id=42,
            text="hello world",
            notify=False,
            disable_link_preview=True,
        )

        method = session.last_method
        assert isinstance(method, SendMessage)
        assert method.chat_id == 42
        assert method.text == "hello world"
        assert method.notify is False
        assert method.disable_link_preview is True
        assert method.user_id is None
        assert method.attachments is None
        assert method.link is None
        assert method.format is None

    async def test_send_message_positional_chat_id(self, bot: Bot, session: MockSession) -> None:
        """send_message принимает chat_id как позиционный аргумент."""
        session.set_response(SendMessage, SEND_MESSAGE_DATA)

        await bot.send_message(42, text="positional chat_id")

        method = session.last_method
        assert isinstance(method, SendMessage)
        assert method.chat_id == 42
        assert method.text == "positional chat_id"

    async def test_send_message_keyword_only_after_chat_id(self) -> None:
        """text, user_id и остальные аргументы — keyword-only (нельзя позиционно)."""
        sig = inspect.signature(Bot.send_message)
        params = list(sig.parameters.values())
        # params[0] = self, params[1] = chat_id, params[2..] = keyword-only
        for param in params[2:]:
            assert param.kind == inspect.Parameter.KEYWORD_ONLY, (
                f"Параметр {param.name!r} должен быть keyword-only"
            )


class TestShortcutGetChat:
    """get_chat — создаёт GetChat с chat_id."""

    async def test_get_chat(self, bot: Bot, session: MockSession) -> None:
        """get_chat передаёт chat_id."""
        session.set_response(
            GetChat,
            {
                "chat_id": 10,
                "type": "chat",
                "status": "active",
                "last_event_time": 1700000000,
                "participants_count": 5,
                "is_public": False,
            },
        )

        await bot.get_chat(chat_id=10)

        method = session.last_method
        assert isinstance(method, GetChat)
        assert method.chat_id == 10


class TestShortcutEditMessage:
    """edit_message — создаёт EditMessage с message_id."""

    async def test_edit_message(self, bot: Bot, session: MockSession) -> None:
        """edit_message передаёт message_id и text."""
        await bot.edit_message(message_id="mid.123", text="updated")

        method = session.last_method
        assert isinstance(method, EditMessage)
        assert method.message_id == "mid.123"
        assert method.text == "updated"

    async def test_edit_message_keyword_only_after_message_id(self) -> None:
        """text и остальные аргументы edit_message — keyword-only."""
        sig = inspect.signature(Bot.edit_message)
        params = list(sig.parameters.values())
        # params[0] = self, params[1] = message_id, params[2..] = keyword-only
        for param in params[2:]:
            assert param.kind == inspect.Parameter.KEYWORD_ONLY, (
                f"Параметр {param.name!r} должен быть keyword-only"
            )


class TestShortcutDeleteMessage:
    """delete_message — создаёт DeleteMessage."""

    async def test_delete_message(self, bot: Bot, session: MockSession) -> None:
        """delete_message передаёт message_id."""
        await bot.delete_message(message_id="mid.456")

        method = session.last_method
        assert isinstance(method, DeleteMessage)
        assert method.message_id == "mid.456"


class TestShortcutAnswerOnCallback:
    """answer_on_callback — создаёт AnswerOnCallback с callback_id."""

    async def test_answer_on_callback(self, bot: Bot, session: MockSession) -> None:
        """answer_on_callback передаёт callback_id и notification."""
        await bot.answer_on_callback(
            callback_id="cb-001",
            notification="Done!",
        )

        method = session.last_method
        assert isinstance(method, AnswerOnCallback)
        assert method.callback_id == "cb-001"
        assert method.notification == "Done!"
        assert method.message is None


class TestShortcutGetUpdates:
    """get_updates — создаёт GetUpdates с параметрами."""

    async def test_get_updates(self, bot: Bot, session: MockSession) -> None:
        """get_updates передаёт limit, timeout, marker, types."""
        session.set_response(GetUpdates, GET_UPDATES_DATA)

        await bot.get_updates(
            limit=50,
            timeout=30,
            marker=100,
            types=["message_created", "message_callback"],
        )

        method = session.last_method
        assert isinstance(method, GetUpdates)
        assert method.limit == 50
        assert method.timeout == 30
        assert method.marker == 100
        assert method.types == ["message_created", "message_callback"]


class TestShortcutGetMessages:
    """get_messages — edge case: from_ alias."""

    async def test_get_messages_with_from(self, bot: Bot, session: MockSession) -> None:
        """get_messages передаёт from_ (alias 'from')."""
        session.set_response(GetMessages, MESSAGE_LIST_DATA)

        with pytest.warns(DeprecationWarning):
            await bot.get_messages(
                chat_id=42,
                from_=1000,
                to=2000,
                count=10,
            )

        method = session.last_method
        assert isinstance(method, GetMessages)
        assert method.chat_id == 42
        assert method.from_ == 1000
        assert method.to == 2000
        assert method.count == 10


class TestShortcutGetUploadUrl:
    """get_upload_url — edge case: type_ alias."""

    async def test_get_upload_url(self, bot: Bot, session: MockSession) -> None:
        """get_upload_url передаёт type_ (alias 'type')."""
        session.set_response(GetUploadUrl, UPLOAD_ENDPOINT_DATA)

        await bot.get_upload_url(type_=UploadType.IMAGE)

        method = session.last_method
        assert isinstance(method, GetUploadUrl)
        assert method.type_ == UploadType.IMAGE


class TestShortcutSubscribe:
    """subscribe — url и update_types."""

    async def test_subscribe(self, bot: Bot, session: MockSession) -> None:
        """subscribe передаёт url, update_types, version."""
        with pytest.warns(DeprecationWarning):
            await bot.subscribe(
                url="https://example.com/webhook",
                update_types=["message_created"],
                version="0.3.0",
            )

        method = session.last_method
        assert isinstance(method, Subscribe)
        assert method.url == "https://example.com/webhook"
        assert method.update_types == ["message_created"]
        assert method.version == "0.3.0"


class TestShortcutPinMessage:
    """pin_message — chat_id и message_id."""

    async def test_pin_message(self, bot: Bot, session: MockSession) -> None:
        """pin_message передаёт chat_id, message_id, notify."""
        await bot.pin_message(chat_id=42, message_id="mid.789", notify=False)

        method = session.last_method
        assert isinstance(method, PinMessage)
        assert method.chat_id == 42
        assert method.message_id == "mid.789"
        assert method.notify is False


class TestShortcutAddMembers:
    """add_members — user_ids."""

    async def test_add_members(self, bot: Bot, session: MockSession) -> None:
        """add_members передаёт chat_id и user_ids."""
        await bot.add_members(chat_id=42, user_ids=[1, 2, 3])

        method = session.last_method
        assert isinstance(method, AddMembers)
        assert method.chat_id == 42
        assert method.user_ids == [1, 2, 3]


class TestShortcutSendAction:
    """send_action — action enum."""

    async def test_send_action(self, bot: Bot, session: MockSession) -> None:
        """send_action передаёт chat_id и action."""
        await bot.send_action(chat_id=42, action=SenderAction.TYPING_ON)

        method = session.last_method
        assert isinstance(method, SendAction)
        assert method.chat_id == 42
        assert method.action == SenderAction.TYPING_ON


# ---------------------------------------------------------------------------
# Новые и изменённые shortcut'ы (Max Bot API v0.0.34)
# ---------------------------------------------------------------------------


class TestShortcutEditMyCommands:
    """edit_my_commands — PATCH /me/commands."""

    async def test_edit_my_commands(self, bot: Bot, session: MockSession) -> None:
        """Given список команд, When edit_my_commands, Then EditMyCommands и BotCommandsInfo."""
        session.set_response(EditMyCommands, BOT_INFO_DATA)
        commands = [BotCommand(name="start", description="Старт")]

        await bot.edit_my_commands(commands)

        method = session.last_method
        assert isinstance(method, EditMyCommands)
        assert method.commands == commands

    async def test_empty_list_resets_commands(self, bot: Bot, session: MockSession) -> None:
        """Пустой список передаётся как есть (сброс команд)."""
        session.set_response(EditMyCommands, BOT_INFO_DATA)

        await bot.edit_my_commands([])

        method = session.last_method
        assert isinstance(method, EditMyCommands)
        assert method.commands == []


class TestShortcutAdmins:
    """add_admins (список ChatAdmin) и remove_admin."""

    async def test_add_admins(self, bot: Bot, session: MockSession) -> None:
        """add_admins передаёт chat_id и admins."""
        admins = [ChatAdmin(user_id=7, permissions=[], alias="boss")]

        await bot.add_admins(chat_id=42, admins=admins)

        method = session.last_method
        assert isinstance(method, AddAdmins)
        assert method.chat_id == 42
        assert method.admins == admins

    async def test_remove_admin(self, bot: Bot, session: MockSession) -> None:
        """remove_admin передаёт chat_id и user_id."""
        await bot.remove_admin(42, 7)

        method = session.last_method
        assert isinstance(method, RemoveAdmin)
        assert method.chat_id == 42
        assert method.user_id == 7


class TestShortcutComments:
    """Shortcut'ы комментариев к постам каналов."""

    async def test_get_comments(self, bot: Bot, session: MockSession) -> None:
        """get_comments передаёт message_id и фильтры."""
        session.set_response(GetComments, {"messages": []})

        await bot.get_comments("mid.1", comment_ids=["c1"], before=10, after=5, count=3)

        method = session.last_method
        assert isinstance(method, GetComments)
        assert method.message_id == "mid.1"
        assert method.comment_ids == ["c1"]
        assert (method.before, method.after, method.count) == (10, 5, 3)

    async def test_get_comments_defaults(self, bot: Bot, session: MockSession) -> None:
        """Без фильтров необязательные поля — None."""
        session.set_response(GetComments, {"messages": []})

        await bot.get_comments("mid.1")

        method = session.last_method
        assert isinstance(method, GetComments)
        assert method.comment_ids is None
        assert method.before is None
        assert method.after is None
        assert method.count is None

    async def test_send_comment(self, bot: Bot, session: MockSession) -> None:
        """send_comment передаёт message_id, text, format, disable_link_preview."""
        from maxogram.enums import TextFormat

        session.set_response(SendComment, {"message": COMMENT_DATA})

        await bot.send_comment(
            "mid.1", "привет", format=TextFormat.MARKDOWN, disable_link_preview=True
        )

        method = session.last_method
        assert isinstance(method, SendComment)
        assert method.message_id == "mid.1"
        assert method.text == "привет"
        assert method.format == TextFormat.MARKDOWN
        assert method.disable_link_preview is True

    async def test_edit_comment(self, bot: Bot, session: MockSession) -> None:
        """edit_comment передаёт message_id, comment_id, text."""
        await bot.edit_comment("mid.1", "c1", text="новый")

        method = session.last_method
        assert isinstance(method, EditComment)
        assert method.message_id == "mid.1"
        assert method.comment_id == "c1"
        assert method.text == "новый"

    async def test_delete_comment(self, bot: Bot, session: MockSession) -> None:
        """delete_comment передаёт message_id и comment_id."""
        await bot.delete_comment("mid.1", "c1")

        method = session.last_method
        assert isinstance(method, DeleteComment)
        assert method.message_id == "mid.1"
        assert method.comment_id == "c1"

    async def test_get_comment(self, bot: Bot, session: MockSession) -> None:
        """get_comment передаёт message_id и comment_id."""
        session.set_response(GetComment, COMMENT_DATA)

        await bot.get_comment("mid.1", "c1")

        method = session.last_method
        assert isinstance(method, GetComment)
        assert method.message_id == "mid.1"
        assert method.comment_id == "c1"


class TestShortcutVideo:
    """get_video_attachment_details — GET /videos/{videoToken}."""

    async def test_get_video_attachment_details(self, bot: Bot, session: MockSession) -> None:
        """Передаёт video_token."""
        session.set_response(
            GetVideoAttachmentDetails,
            {
                "token": "vt",
                "urls": {"mp4_720": "https://v/720.mp4"},
                "width": 1280,
                "height": 720,
                "duration": 5,
            },
        )

        await bot.get_video_attachment_details("vt")

        method = session.last_method
        assert isinstance(method, GetVideoAttachmentDetails)
        assert method.video_token == "vt"


class TestShortcutChangedParams:
    """Новые параметры существующих shortcut'ов."""

    async def test_edit_chat_description(self, bot: Bot, session: MockSession) -> None:
        """edit_chat передаёт description."""
        session.set_response(EditChat, CHAT_DATA)
        await bot.edit_chat(42, description="описание")

        method = session.last_method
        assert isinstance(method, EditChat)
        assert method.description == "описание"

    async def test_get_messages_before_after(self, bot: Bot, session: MockSession) -> None:
        """get_messages передаёт before/after без предупреждений."""
        session.set_response(GetMessages, MESSAGE_LIST_DATA)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            await bot.get_messages(chat_id=42, before=2000, after=1000)

        method = session.last_method
        assert isinstance(method, GetMessages)
        assert method.before == 2000
        assert method.after == 1000
        assert method.from_ is None
        assert method.to is None

    async def test_answer_on_callback_disable_link_preview(
        self, bot: Bot, session: MockSession
    ) -> None:
        """answer_on_callback передаёт disable_link_preview."""
        await bot.answer_on_callback("cb-1", notification="ok", disable_link_preview=True)

        method = session.last_method
        assert isinstance(method, AnswerOnCallback)
        assert method.disable_link_preview is True

    async def test_subscribe_without_update_types(self, bot: Bot, session: MockSession) -> None:
        """subscribe(url) — update_types, secret и version не заданы."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            await bot.subscribe("https://example.com/webhook")

        method = session.last_method
        assert isinstance(method, Subscribe)
        assert method.url == "https://example.com/webhook"
        assert method.update_types is None
        assert method.secret is None
        assert method.version is None

    async def test_subscribe_with_secret(self, bot: Bot, session: MockSession) -> None:
        """subscribe(url, secret=...) передаёт secret в метод."""
        await bot.subscribe("https://example.com/webhook", secret="s3cret")

        method = session.last_method
        assert isinstance(method, Subscribe)
        assert method.secret == "s3cret"
        assert method.update_types is None

    async def test_subscribe_version_only_when_set(self, bot: Bot, session: MockSession) -> None:
        """version передаётся в метод, только если задан."""
        with pytest.warns(DeprecationWarning):
            await bot.subscribe("https://example.com/webhook", version="0.3.0")

        method = session.last_method
        assert isinstance(method, Subscribe)
        assert method.version == "0.3.0"


class TestDeprecatedShortcuts:
    """Устаревшие shortcut'ы: ровно одно DeprecationWarning, на код пользователя."""

    @pytest.mark.parametrize(
        ("call", "method_type"),
        [
            (lambda b: b.get_chats(count=1), GetChats),
            (lambda b: b.get_chat_by_link("link"), GetChatByLink),
            (lambda b: b.delete_chat(42), DeleteChat),
            (lambda b: b.edit_my_info(name="x"), EditMyInfo),
            (lambda b: b.construct("sid"), Construct),
        ],
        ids=["get_chats", "get_chat_by_link", "delete_chat", "edit_my_info", "construct"],
    )
    async def test_exactly_one_warning(
        self, bot: Bot, session: MockSession, call: Any, method_type: type
    ) -> None:
        """When вызов устаревшего shortcut'а, Then одно предупреждение из этого файла."""
        session.set_response(GetChats, {"chats": [], "marker": None})
        session.set_response(GetChatByLink, CHAT_DATA)
        session.set_response(EditMyInfo, BOT_INFO_DATA)

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            await call(bot)

        deprecations = [w for w in caught if issubclass(w.category, DeprecationWarning)]
        assert len(deprecations) == 1
        assert deprecations[0].filename == __file__
        assert isinstance(session.last_method, method_type)

    async def test_subscribe_version_one_warning_at_user_code(
        self, bot: Bot, session: MockSession
    ) -> None:
        """Given version, When subscribe, Then одно предупреждение на код пользователя."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            await bot.subscribe("https://example.com/webhook", version="1")

        deprecations = [w for w in caught if issubclass(w.category, DeprecationWarning)]
        assert len(deprecations) == 1
        assert deprecations[0].filename == __file__
        assert isinstance(session.last_method, Subscribe)
        assert session.last_method.version == "1"

    @pytest.mark.parametrize(
        "kwargs",
        [{"from_": 5}, {"to": 7}, {"from_": 5, "to": 7}],
        ids=["from", "to", "from_and_to"],
    )
    async def test_get_messages_range_one_warning_at_user_code(
        self, bot: Bot, session: MockSession, kwargs: dict[str, int]
    ) -> None:
        """Given from_/to, When get_messages, Then одно предупреждение на код пользователя."""
        session.set_response(GetMessages, MESSAGE_LIST_DATA)

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            await bot.get_messages(chat_id=1, **kwargs)

        deprecations = [w for w in caught if issubclass(w.category, DeprecationWarning)]
        assert len(deprecations) == 1
        assert deprecations[0].filename == __file__
        method = session.last_method
        assert isinstance(method, GetMessages)
        assert method.from_ == kwargs.get("from_")
        assert method.to == kwargs.get("to")

    async def test_get_messages_without_deprecated_no_warning(
        self, bot: Bot, session: MockSession
    ) -> None:
        """Given before/after, When get_messages, Then без предупреждений."""
        session.set_response(GetMessages, MESSAGE_LIST_DATA)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            await bot.get_messages(chat_id=1, before=10, after=5, count=3)

        method = session.last_method
        assert isinstance(method, GetMessages)
        assert method.before == 10
        assert method.after == 5

    async def test_get_chats_pytest_warns(self, bot: Bot, session: MockSession) -> None:
        """pytest.warns видит предупреждение shortcut'а."""
        session.set_response(GetChats, {"chats": [], "marker": None})

        with pytest.warns(DeprecationWarning, match="Bot.get_chats") as record:
            await bot.get_chats()

        assert len(record) == 1
