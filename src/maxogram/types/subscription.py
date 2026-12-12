"""Типы подписок (webhooks) Max API."""

from __future__ import annotations

from maxogram.types.base import MaxObject


class Subscription(MaxObject):
    """Подписка на webhook."""

    url: str
    time: int
    update_types: list[str] | None = None
    version: str | None = None
    """Версия API подписки. Нет в схеме v0.0.34 (оставлено для совместимости)."""


class SubscriptionRequestBody(MaxObject):
    """Тело запроса создания подписки."""

    url: str
    update_types: list[str] | None = None
    secret: str | None = None
    """Секрет, который Max присылает в заголовке ``X-Max-Bot-Api-Secret`` с каждым
    webhook-запросом. 5–256 символов, допустимы только ``A-Z a-z 0-9 _ -``
    (``^[\\w-]+$``). Формат на клиенте не проверяется."""
    version: str | None = None
    """Устарело: нет в схеме v0.0.34 (оставлено для совместимости)."""
