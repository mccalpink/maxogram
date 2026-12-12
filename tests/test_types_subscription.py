"""Тесты для types/subscription.py."""

from __future__ import annotations

from maxogram.types.subscription import Subscription, SubscriptionRequestBody


class TestSubscriptionRequestBody:
    """Тело запроса POST /subscriptions по схеме v0.0.34."""

    def test_parse_full(self) -> None:
        """Given полный JSON, When разбор, Then все поля заполнены."""
        body = SubscriptionRequestBody.model_validate(
            {
                "url": "https://example.com/hook",
                "update_types": ["message_created", "bot_started"],
                "secret": "my_secret-1",
            }
        )
        assert body.url == "https://example.com/hook"
        assert body.update_types == ["message_created", "bot_started"]
        assert body.secret == "my_secret-1"
        assert body.version is None

    def test_only_url_required(self) -> None:
        """Given только url, When разбор и сериализация, Then остальное опущено."""
        body = SubscriptionRequestBody.model_validate({"url": "https://example.com/hook"})
        assert body.update_types is None
        assert body.secret is None
        assert body.model_dump(exclude_none=True) == {"url": "https://example.com/hook"}

    def test_dump_roundtrip(self) -> None:
        """Given модель, When dump, Then JSON по схеме (secret, update_types)."""
        body = SubscriptionRequestBody(
            url="https://example.com/hook", update_types=["message_created"], secret="abcde"
        )
        assert body.model_dump(exclude_none=True) == {
            "url": "https://example.com/hook",
            "update_types": ["message_created"],
            "secret": "abcde",
        }


class TestSubscription:
    """Подписка из ответа GET /subscriptions."""

    def test_version_optional(self) -> None:
        """Given ответ без version, When разбор, Then version=None."""
        sub = Subscription.model_validate({"url": "https://example.com/hook", "time": 1})
        assert sub.version is None
        assert sub.update_types is None

    def test_version_kept_without_warning(self) -> None:
        """Given ответ с version, When разбор, Then значение сохранено."""
        sub = Subscription.model_validate(
            {"url": "https://example.com/hook", "time": 1, "version": "0.1.0"}
        )
        assert sub.version == "0.1.0"
