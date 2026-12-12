"""Тесты WebhookHandler — aiohttp web handler для приёма webhook-уведомлений."""

from __future__ import annotations

import json
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from maxogram.client.bot import Bot
from maxogram.types.update import (
    BotStartedUpdate,
    MessageCallbackUpdate,
    MessageCreatedUpdate,
)


def _make_bot() -> AsyncMock:
    """Создать мок Bot."""
    bot = AsyncMock(spec=Bot)
    bot.token = "test-token"
    return bot


def _make_dispatcher() -> MagicMock:
    """Создать мок Dispatcher."""
    from maxogram.dispatcher.dispatcher import Dispatcher

    dp = MagicMock(spec=Dispatcher)
    dp.feed_update = AsyncMock()
    return dp


def _message_created_payload(text: str = "Привет") -> dict[str, Any]:
    """Webhook payload для message_created."""
    return {
        "update_type": "message_created",
        "timestamp": 1711000000000,
        "user_locale": "ru",
        "message": {
            "sender": {
                "user_id": 111,
                "name": "Иван",
                "is_bot": False,
                "last_activity_time": 0,
            },
            "recipient": {"chat_id": 222, "chat_type": "dialog"},
            "timestamp": 1711000000000,
            "body": {"mid": "mid_12345", "seq": 1, "text": text},
        },
    }


def _bot_started_payload() -> dict[str, Any]:
    """Webhook payload для bot_started."""
    return {
        "update_type": "bot_started",
        "timestamp": 1711000000000,
        "user_locale": "ru",
        "chat_id": 222,
        "user": {
            "user_id": 111,
            "name": "Иван",
            "is_bot": False,
            "last_activity_time": 0,
        },
        "payload": "deep_link",
    }


def _callback_payload() -> dict[str, Any]:
    """Webhook payload для message_callback."""
    return {
        "update_type": "message_callback",
        "timestamp": 1711000000000,
        "user_locale": "ru",
        "callback": {
            "timestamp": 1711000000000,
            "callback_id": "cb_123",
            "payload": "btn_action",
            "user": {
                "user_id": 111,
                "name": "Иван",
                "is_bot": False,
                "last_activity_time": 0,
            },
        },
        "message": {
            "sender": {
                "user_id": 999,
                "name": "MyBot",
                "is_bot": True,
                "last_activity_time": 0,
            },
            "recipient": {"chat_id": 222, "chat_type": "dialog"},
            "timestamp": 1711000000000,
            "body": {"mid": "mid_67890", "seq": 2, "text": "Выберите"},
        },
    }


@pytest.fixture
def bot() -> AsyncMock:
    return _make_bot()


@pytest.fixture
def dispatcher() -> MagicMock:
    return _make_dispatcher()


@pytest.fixture
def handler(dispatcher: MagicMock, bot: AsyncMock) -> Any:
    from maxogram.webhook.handler import WebhookHandler

    return WebhookHandler(dispatcher=dispatcher, bot=bot)


@pytest.fixture
def app(handler: Any) -> web.Application:
    """Создать aiohttp Application с webhook handler."""
    application = web.Application()
    handler.register(application, path="/webhook")
    return application


@pytest.fixture
async def client(app: web.Application) -> Any:
    """Создать тестовый клиент aiohttp."""
    server = TestServer(app)
    test_client = TestClient(server)
    await test_client.start_server()
    yield test_client
    await test_client.close()


class TestWebhookHandlerInit:
    """Тесты инициализации WebhookHandler."""

    def test_stores_parameters(self, dispatcher: MagicMock, bot: AsyncMock) -> None:
        from maxogram.webhook.handler import WebhookHandler

        handler = WebhookHandler(dispatcher=dispatcher, bot=bot)

        assert handler._dispatcher is dispatcher
        assert handler._bot is bot

    def test_register_adds_route(self, handler: Any) -> None:
        """register() добавляет POST route в aiohttp Application."""
        app = web.Application()
        handler.register(app, path="/webhook")

        routes = [r.resource.canonical for r in app.router.routes() if hasattr(r, "resource")]
        assert "/webhook" in routes

    def test_register_custom_path(self, handler: Any) -> None:
        """register() поддерживает custom path."""
        app = web.Application()
        handler.register(app, path="/custom/path")

        routes = [r.resource.canonical for r in app.router.routes() if hasattr(r, "resource")]
        assert "/custom/path" in routes


class TestWebhookHandlerPost:
    """Тесты POST handler — приём webhook update."""

    @pytest.mark.asyncio
    async def test_message_created_update(self, client: Any, dispatcher: MagicMock) -> None:
        """Корректный message_created update обрабатывается и возвращает 200."""
        payload = _message_created_payload("Привет")

        resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

        # Проверяем, что update правильно распарсен
        call_args = dispatcher.feed_update.call_args
        update = call_args[0][1]  # второй позиционный аргумент
        assert isinstance(update, MessageCreatedUpdate)
        assert update.update_type == "message_created"
        assert update.timestamp == 1711000000000
        assert update.user_locale == "ru"
        assert update.message.body.text == "Привет"

    @pytest.mark.asyncio
    async def test_bot_started_update(self, client: Any, dispatcher: MagicMock) -> None:
        """bot_started update корректно парсится."""
        payload = _bot_started_payload()

        resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

        call_args = dispatcher.feed_update.call_args
        update = call_args[0][1]
        assert isinstance(update, BotStartedUpdate)
        assert update.chat_id == 222
        assert update.payload == "deep_link"
        assert update.user_locale == "ru"

    @pytest.mark.asyncio
    async def test_message_callback_update(self, client: Any, dispatcher: MagicMock) -> None:
        """message_callback update корректно парсится."""
        payload = _callback_payload()

        resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

        call_args = dispatcher.feed_update.call_args
        update = call_args[0][1]
        assert isinstance(update, MessageCallbackUpdate)
        assert update.callback.callback_id == "cb_123"

    @pytest.mark.asyncio
    async def test_bot_passed_to_feed_update(
        self,
        client: Any,
        dispatcher: MagicMock,
        bot: AsyncMock,
    ) -> None:
        """Bot передаётся первым аргументом в feed_update."""
        payload = _message_created_payload()

        await client.post("/webhook", json=payload)

        call_args = dispatcher.feed_update.call_args
        assert call_args[0][0] is bot

    @pytest.mark.asyncio
    async def test_invalid_json_returns_400(self, client: Any, dispatcher: MagicMock) -> None:
        """Невалидный JSON возвращает 400."""
        resp = await client.post(
            "/webhook",
            data=b"not json",
            headers={"Content-Type": "application/json"},
        )

        assert resp.status == 400
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_missing_update_type_returns_400(
        self,
        client: Any,
        dispatcher: MagicMock,
    ) -> None:
        """Отсутствие update_type возвращает 400."""
        payload = {"timestamp": 1711000000000, "message": {}}

        resp = await client.post("/webhook", json=payload)

        assert resp.status == 400
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_unknown_update_type_returns_200(
        self,
        client: Any,
        dispatcher: MagicMock,
    ) -> None:
        """Неизвестный update_type: возвращаем 200 (не блокируем Max API), но не обрабатываем."""
        payload = {
            "update_type": "future_unknown_event",
            "timestamp": 1711000000000,
        }

        resp = await client.post("/webhook", json=payload)

        # 200 — чтобы Max не считал webhook сломанным
        assert resp.status == 200
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_feed_update_error_returns_200(self, client: Any, dispatcher: MagicMock) -> None:
        """Ошибка в feed_update не должна ломать webhook (возвращаем 200)."""
        dispatcher.feed_update.side_effect = ValueError("handler error")
        payload = _message_created_payload()

        resp = await client.post("/webhook", json=payload)

        # 200 — ошибка обработки не должна вызвать повторную отправку от Max
        assert resp.status == 200

    @pytest.mark.asyncio
    async def test_empty_body_returns_400(self, client: Any, dispatcher: MagicMock) -> None:
        """Пустое тело запроса возвращает 400."""
        resp = await client.post(
            "/webhook",
            data=b"",
            headers={"Content-Type": "application/json"},
        )

        assert resp.status == 400
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_get_request_returns_405(self, client: Any) -> None:
        """GET запрос на webhook endpoint возвращает 405 Method Not Allowed."""
        resp = await client.get("/webhook")

        assert resp.status == 405

    @pytest.mark.asyncio
    async def test_response_body_ok(self, client: Any) -> None:
        """Тело ответа содержит ok."""
        payload = _message_created_payload()

        resp = await client.post("/webhook", json=payload)

        data = await resp.json()
        assert data == {"ok": True}


_SECRET = "s3cret-Value_1"


@pytest.fixture
async def secret_client(dispatcher: MagicMock, bot: AsyncMock) -> Any:
    """Тестовый клиент с handler, у которого задан secret."""
    from maxogram.webhook.handler import WebhookHandler

    application = web.Application()
    WebhookHandler(dispatcher=dispatcher, bot=bot, secret=_SECRET).register(
        application, path="/webhook"
    )
    test_client = TestClient(TestServer(application))
    await test_client.start_server()
    yield test_client
    await test_client.close()


class TestWebhookHandlerSecret:
    """Проверка заголовка X-Max-Bot-Api-Secret."""

    @pytest.mark.asyncio
    async def test_correct_secret_processed(
        self, secret_client: Any, dispatcher: MagicMock
    ) -> None:
        """Given secret; When верный заголовок; Then 200 и апдейт обработан."""
        resp = await secret_client.post(
            "/webhook",
            json=_message_created_payload(),
            headers={"X-Max-Bot-Api-Secret": _SECRET},
        )

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_wrong_secret_returns_401(
        self,
        secret_client: Any,
        dispatcher: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Неверный секрет -> 401, warning в логе, хендлер не вызван."""
        with caplog.at_level(logging.WARNING):
            resp = await secret_client.post(
                "/webhook",
                json=_message_created_payload(),
                headers={"X-Max-Bot-Api-Secret": "wrong"},
            )

        assert resp.status == 401
        dispatcher.feed_update.assert_not_awaited()
        assert any(r.levelname == "WARNING" for r in caplog.records)

    @pytest.mark.asyncio
    async def test_missing_secret_returns_401(
        self, secret_client: Any, dispatcher: MagicMock
    ) -> None:
        """Нет заголовка при заданном секрете -> 401, хендлер не вызван."""
        resp = await secret_client.post("/webhook", json=_message_created_payload())

        assert resp.status == 401
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_no_secret_configured_skips_check(
        self, client: Any, dispatcher: MagicMock
    ) -> None:
        """Секрет не задан -> заголовок не проверяется (даже если прислан)."""
        resp = await client.post(
            "/webhook",
            json=_message_created_payload(),
            headers={"X-Max-Bot-Api-Secret": "anything"},
        )

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_non_ascii_secret_returns_401(
        self, secret_client: Any, dispatcher: MagicMock
    ) -> None:
        """Заголовок секрета с не-ASCII символами -> 401, хендлер не вызван."""
        resp = await secret_client.post(
            "/webhook",
            json=_message_created_payload(),
            headers={"X-Max-Bot-Api-Secret": "секрет-é"},
        )

        assert resp.status == 401
        dispatcher.feed_update.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_surrogate_secret_returns_401(
        self, secret_client: Any, dispatcher: MagicMock
    ) -> None:
        """Заголовок с невалидными UTF-8 байтами (суррогаты) -> 401, а не 500."""
        import asyncio

        body = json.dumps(_message_created_payload()).encode()
        request = (
            b"POST /webhook HTTP/1.1\r\nHost: localhost\r\n"
            b"Content-Type: application/json\r\n"
            b"X-Max-Bot-Api-Secret: bad\xff\xfe\r\n"
            b"Content-Length: " + str(len(body)).encode() + b"\r\nConnection: close\r\n\r\n" + body
        )
        reader, writer = await asyncio.open_connection(secret_client.host, secret_client.port)
        writer.write(request)
        await writer.drain()
        raw = await reader.read()
        writer.close()

        assert raw.startswith(b"HTTP/1.1 401")
        dispatcher.feed_update.assert_not_awaited()


class TestWebhookHandlerLogging:
    """Логи вебхука не содержат пользовательских данных."""

    @pytest.mark.asyncio
    async def test_broken_known_update_logged_without_payload_values(
        self, client: Any, dispatcher: MagicMock, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Битое известное событие -> 200, в логе нет текста сообщения и имён."""
        secret_text = "СЕКРЕТНЫЙ-ТЕКСТ-ПОЛЬЗОВАТЕЛЯ"
        payload = _message_created_payload(text=secret_text)
        payload["message"]["sender"]["user_id"] = "не-число-Иван"
        payload["message"]["recipient"]["chat_id"] = secret_text

        with caplog.at_level(logging.DEBUG):
            resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_not_awaited()
        assert any(r.levelname == "ERROR" for r in caplog.records)
        assert secret_text not in caplog.text
        assert "не-число-Иван" not in caplog.text
        assert "message_created" in caplog.text

    @pytest.mark.asyncio
    async def test_unknown_update_type_logged_as_warning(
        self, client: Any, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Неизвестный update_type -> 200 и warning (как в polling)."""
        with caplog.at_level(logging.INFO):
            resp = await client.post(
                "/webhook", json={"update_type": "future_unknown_event", "timestamp": 1}
            )

        assert resp.status == 200
        warnings = [r for r in caplog.records if r.levelname == "WARNING"]
        assert any("future_unknown_event" in r.getMessage() for r in warnings)


class TestWebhookHandlerUpdateTypes:
    """Известные типы берутся из UpdateType; битые апдейты не вызывают ретраев."""

    def test_known_types_from_update_type_enum(self) -> None:
        from maxogram.enums import UpdateType
        from maxogram.webhook.handler import _KNOWN_UPDATE_TYPES

        assert {t.value for t in UpdateType} == _KNOWN_UPDATE_TYPES
        assert "dialog_muted" in _KNOWN_UPDATE_TYPES

    @pytest.mark.asyncio
    async def test_new_type_dialog_muted_accepted(
        self, client: Any, dispatcher: MagicMock
    ) -> None:
        """Апдейт нового типа dialog_muted принимается и доходит до dispatcher."""
        payload = {
            "update_type": "dialog_muted",
            "timestamp": 1711000000000,
            "chat_id": 222,
            "user": {
                "user_id": 111,
                "name": "Иван",
                "is_bot": False,
                "last_activity_time": 0,
            },
            "muted_until": 1711999999000,
            "user_locale": "ru",
        }

        resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_broken_known_update_returns_200_and_logs_error(
        self,
        client: Any,
        dispatcher: MagicMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Известный тип с битым телом -> 200 (без ретраев Max) и error в логе."""
        payload = {"update_type": "message_created", "timestamp": "не число", "message": 1}

        with caplog.at_level(logging.ERROR):
            resp = await client.post("/webhook", json=payload)

        assert resp.status == 200
        dispatcher.feed_update.assert_not_awaited()
        assert any(r.levelname == "ERROR" for r in caplog.records)
