"""Методы подписок (webhooks) — /subscriptions."""

from __future__ import annotations

import warnings
from typing import Any, ClassVar

from maxogram.methods.base import MaxMethod
from maxogram.types.misc import GetSubscriptionsResult, SimpleQueryResult


class GetSubscriptions(MaxMethod["GetSubscriptionsResult"]):
    """GET /subscriptions — Список подписок."""

    __api_path__: ClassVar[str] = "/subscriptions"
    __http_method__: ClassVar[str] = "GET"
    __returning__: ClassVar[type] = GetSubscriptionsResult


class Subscribe(MaxMethod["SimpleQueryResult"]):
    """POST /subscriptions — Создать webhook-подписку.

    ``update_types`` необязателен (по умолчанию — все типы обновлений);
    ``secret`` попадает в заголовок ``X-Max-Bot-Api-Secret`` webhook-запросов.
    Параметр ``version`` устарел.
    """

    __api_path__: ClassVar[str] = "/subscriptions"
    __http_method__: ClassVar[str] = "POST"
    __returning__: ClassVar[type] = SimpleQueryResult

    url: str
    update_types: list[str] | None = None
    secret: str | None = None
    """Секрет, который Max присылает в заголовке ``X-Max-Bot-Api-Secret`` с каждым
    webhook-запросом. 5–256 символов, допустимы только ``A-Z a-z 0-9 _ -``
    (``^[\\w-]+$``). Формат на клиенте не проверяется."""
    version: str | None = None
    """Устарело: нет в схеме v0.0.34. Значение по-прежнему уходит в тело запроса."""

    def model_post_init(self, context: Any, /) -> None:
        """Предупредить об устаревшем параметре ``version``."""
        super().model_post_init(context)
        if self.version is not None:
            warnings.warn(
                "Параметр version метода Subscribe устарел: его нет в схеме Max Bot API v0.0.34",
                DeprecationWarning,
                stacklevel=2,
            )


class Unsubscribe(MaxMethod["SimpleQueryResult"]):
    """DELETE /subscriptions — Удалить webhook-подписку."""

    __api_path__: ClassVar[str] = "/subscriptions"
    __http_method__: ClassVar[str] = "DELETE"
    __returning__: ClassVar[type] = SimpleQueryResult
    __query_params__: ClassVar[frozenset[str]] = frozenset({"url"})

    url: str
