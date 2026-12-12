"""Терпимый разбор discriminated union: неизвестный ``type`` не должен ронять сообщение.

Max может добавить новый тип вложения, кнопки или разметки раньше, чем выйдет новая версия
библиотеки. Без этого модуля ``ValidationError`` одного элемента отбрасывал бы всё сообщение
(а значит, и весь update). Здесь неизвестный элемент разбирается в «неизвестный» объект,
который сохраняет ``type`` и сырые поля (``extra="allow"``), а в лог уходит WARNING —
один раз на каждый ``(вид, type)``.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

from pydantic import TypeAdapter, ValidationError, ValidatorFunctionWrapHandler
from pydantic.functional_validators import WrapValidator

from maxogram.types.base import MaxObject

if TYPE_CHECKING:
    from collections.abc import Iterator

logger = logging.getLogger(__name__)

_MAX_WARNED = 256
"""Предел запомненных пар (вид, type): типы приходят снаружи, рост множества ограничен."""

_warned: set[tuple[str, str]] = set()

_current_update_type: ContextVar[str | None] = ContextVar("maxogram_update_type", default=None)


@contextmanager
def update_type_scope(update_type: str | None) -> Iterator[None]:
    """Запомнить ``update_type`` на время разбора — он попадает в сообщение лога."""
    token = _current_update_type.set(update_type)
    try:
        yield
    finally:
        _current_update_type.reset(token)


def _warn_unknown(kind: str, type_name: str) -> None:
    """Записать WARNING о неизвестном типе — один раз на пару ``(kind, type_name)``."""
    key = (kind, type_name)
    if key in _warned:
        return
    if len(_warned) >= _MAX_WARNED:
        return
    _warned.add(key)
    where = _current_update_type.get() or "message"
    logger.warning("unknown %s type %r in %s", kind, type_name, where)


def tolerant_union(known: TypeAdapter[Any], unknown: type[MaxObject], kind: str) -> WrapValidator:
    """Собрать валидатор: известный ``type`` — по union ``known``, остальное — в ``unknown``.

    Ошибки внутри известного типа (например, нет обязательного поля) по-прежнему
    поднимаются как ``ValidationError``: терпимость — только к неизвестному ``type``.
    """

    def _validate(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
        if isinstance(value, MaxObject):
            return value  # уже готовый объект (в том числе собранный вручную)
        try:
            return known.validate_python(value)
        except ValidationError as exc:
            if isinstance(value, dict) and exc.errors()[0]["type"] == "union_tag_invalid":
                _warn_unknown(kind, str(value.get("type")))
                return unknown.model_validate(value)
            raise

    return WrapValidator(_validate)
