"""Тесты для methods/subscription.py."""

from __future__ import annotations

import warnings
from typing import Any

import pytest

from maxogram.methods.subscription import GetSubscriptions, Subscribe, Unsubscribe
from maxogram.types.misc import GetSubscriptionsResult, SimpleQueryResult


def _body(m: Subscribe) -> dict[str, Any]:
    """Тело запроса — тот же вызов, что делает сессия."""
    exclude = set(m.__query_params__) | set(m.__path_params__)
    return m.model_dump(exclude=exclude, exclude_none=True)


class TestGetSubscriptions:
    """Тесты GET /subscriptions — Список подписок."""

    def test_metadata(self) -> None:
        assert GetSubscriptions.__api_path__ == "/subscriptions"
        assert GetSubscriptions.__http_method__ == "GET"
        assert GetSubscriptions.__returning__ is GetSubscriptionsResult
        assert GetSubscriptions.__query_params__ == set()
        assert GetSubscriptions.__path_params__ == {}

    def test_create(self) -> None:
        m = GetSubscriptions()
        assert isinstance(m, GetSubscriptions)

    def test_body_empty(self) -> None:
        """GET без параметров — body пуст."""
        m = GetSubscriptions()
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert body == {}


class TestSubscribe:
    """Тесты POST /subscriptions — Создать webhook-подписку."""

    def test_metadata(self) -> None:
        assert Subscribe.__api_path__ == "/subscriptions"
        assert Subscribe.__http_method__ == "POST"
        assert Subscribe.__returning__ is SimpleQueryResult
        assert Subscribe.__query_params__ == set()
        assert Subscribe.__path_params__ == {}

    def test_create(self) -> None:
        m = Subscribe(
            url="https://example.com/webhook",
            update_types=["message_created", "bot_started"],
        )
        assert m.url == "https://example.com/webhook"
        assert m.update_types == ["message_created", "bot_started"]
        assert m.version is None

    def test_create_with_version(self) -> None:
        """Опциональный параметр version."""
        with pytest.warns(DeprecationWarning):
            m = Subscribe(
                url="https://example.com/webhook",
                update_types=["message_created"],
                version="0.3.0",
            )
        assert m.version == "0.3.0"

    def test_body_contains_url_and_update_types(self) -> None:
        """Body содержит url, update_types, version."""
        with pytest.warns(DeprecationWarning):
            m = Subscribe(
                url="https://example.com/webhook",
                update_types=["message_created"],
                version="0.3.0",
            )
        assert _body(m) == {
            "url": "https://example.com/webhook",
            "update_types": ["message_created"],
            "version": "0.3.0",
        }

    def test_body_excludes_none_version(self) -> None:
        """Если version=None — не попадает в body."""
        m = Subscribe(
            url="https://example.com/webhook",
            update_types=["message_created"],
        )
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert "version" not in body
        assert body == {
            "url": "https://example.com/webhook",
            "update_types": ["message_created"],
        }

    def test_body_with_secret(self) -> None:
        """Given secret, When тело, Then secret в теле, update_types нет."""
        m = Subscribe(url="https://example.com/webhook", secret="my_secret-1")
        assert _body(m) == {"url": "https://example.com/webhook", "secret": "my_secret-1"}

    def test_body_only_url(self) -> None:
        """Given только url, When тело, Then нет update_types, version, secret."""
        m = Subscribe(url="https://example.com/webhook")
        assert m.update_types is None
        assert _body(m) == {"url": "https://example.com/webhook"}

    def test_body_with_update_types(self) -> None:
        """Given update_types, When тело, Then список в теле."""
        m = Subscribe(url="https://example.com/webhook", update_types=["message_created"])
        assert _body(m) == {
            "url": "https://example.com/webhook",
            "update_types": ["message_created"],
        }

    def test_version_deprecated(self) -> None:
        """Given version, When создание, Then DeprecationWarning, значение в теле."""
        with pytest.warns(DeprecationWarning, match="version"):
            m = Subscribe(url="https://example.com/webhook", version="x")
        assert _body(m) == {"url": "https://example.com/webhook", "version": "x"}

    def test_version_warning_points_to_caller(self) -> None:
        """Given version, When создание, Then одно предупреждение на файл теста."""
        with pytest.warns(DeprecationWarning) as rec:
            Subscribe(url="https://example.com/webhook", version="x")
        assert len(rec) == 1
        assert rec[0].filename == __file__

    def test_no_warning_without_version(self) -> None:
        """Given version=None, When создание, Then предупреждений нет."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Subscribe(url="https://example.com/webhook", version=None, secret="abcde")


class TestUnsubscribe:
    """Тесты DELETE /subscriptions — Удалить webhook-подписку."""

    def test_metadata(self) -> None:
        assert Unsubscribe.__api_path__ == "/subscriptions"
        assert Unsubscribe.__http_method__ == "DELETE"
        assert Unsubscribe.__returning__ is SimpleQueryResult
        assert Unsubscribe.__query_params__ == {"url"}
        assert Unsubscribe.__path_params__ == {}

    def test_create(self) -> None:
        m = Unsubscribe(url="https://example.com/webhook")
        assert m.url == "https://example.com/webhook"

    def test_query_params_contains_url(self) -> None:
        """url передаётся как query parameter, не в body."""
        assert Unsubscribe.__query_params__ == {"url"}

    def test_body_empty(self) -> None:
        """Body пуст — url уходит в query params."""
        m = Unsubscribe(url="https://example.com/webhook")
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert body == {}
