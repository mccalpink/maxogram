"""Тесты публичных экспортов maxogram.types / maxogram.methods / maxogram.utils.

Сценарии:
- Given контракт имён Max Bot API v0.0.34, When импортируем имя из пакета,
  Then оно доступно и перечислено в ``__all__``.
- Given ``__all__`` пакета, When берём каждое имя через ``getattr``,
  Then оно реально существует (нет «висячих» имён).
- Given ``__all__``, When ищем дубликаты, Then их нет.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

TYPES_CONTRACT = [
    "BotCommandsInfo",
    "BotCommandsPatch",
    "ChatAdmin",
    "ChatAdminsList",
    "ModifyMembersResult",
    "FailedUserDetails",
    "UploadedInfo",
    "UploadedFileInfo",
    "CommentMessage",
    "CommentMessageBody",
    "CommentMessageList",
    "CommentLinkedMessage",
    "NewCommentBody",
    "SendCommentResult",
    "VideoThumbnail",
    "VideoUrls",
    "VideoAttachmentDetails",
    "MessageButton",
    "OpenAppButton",
    "ClipboardButton",
    "QuoteMarkup",
    "CommentCreatedUpdate",
    "CommentEditedUpdate",
    "CommentRemovedUpdate",
    "BotStoppedUpdate",
    "DialogClearedUpdate",
    "DialogRemovedUpdate",
    "DialogMutedUpdate",
    "DialogUnmutedUpdate",
    "BotAdminPermissionsChangedUpdate",
]

METHODS_CONTRACT = [
    "EditMyCommands",
    "RemoveAdmin",
    "GetComments",
    "SendComment",
    "EditComment",
    "DeleteComment",
    "GetComment",
    "GetVideoAttachmentDetails",
]

UTILS_CONTRACT = ["Quote"]

PACKAGES = ["maxogram.types", "maxogram.methods", "maxogram.utils"]


def _pkg(name: str) -> ModuleType:
    return importlib.import_module(name)


@pytest.mark.parametrize("name", TYPES_CONTRACT)
def test_types_contract_name_exported(name: str) -> None:
    """Имя контракта доступно из maxogram.types и есть в __all__."""
    pkg = _pkg("maxogram.types")
    assert hasattr(pkg, name)
    assert name in pkg.__all__


@pytest.mark.parametrize("name", METHODS_CONTRACT)
def test_methods_contract_name_exported(name: str) -> None:
    """Имя контракта доступно из maxogram.methods и есть в __all__."""
    pkg = _pkg("maxogram.methods")
    assert hasattr(pkg, name)
    assert name in pkg.__all__


@pytest.mark.parametrize("name", UTILS_CONTRACT)
def test_utils_contract_name_exported(name: str) -> None:
    """Имя контракта доступно из maxogram.utils и есть в __all__."""
    pkg = _pkg("maxogram.utils")
    assert hasattr(pkg, name)
    assert name in pkg.__all__


@pytest.mark.parametrize("package", PACKAGES)
def test_all_names_exist(package: str) -> None:
    """Каждое имя из __all__ реально существует в пакете."""
    pkg = _pkg(package)
    missing = [n for n in pkg.__all__ if not hasattr(pkg, n)]
    assert missing == []


@pytest.mark.parametrize("package", PACKAGES)
def test_all_has_no_duplicates(package: str) -> None:
    """В __all__ нет повторов."""
    names = list(_pkg(package).__all__)
    assert len(names) == len(set(names))


def test_uploaded_file_info_alias_kept() -> None:
    """Старое имя UploadedFileInfo осталось доступным (обратная совместимость)."""
    from maxogram.types import UploadedFileInfo
    from maxogram.types.upload import UploadedInfo

    assert UploadedFileInfo is UploadedInfo


def test_all_public_classes_of_submodules_exported() -> None:
    """Каждый публичный pydantic-класс подмодулей types/methods экспортирован."""
    import pkgutil

    from maxogram.types.base import MaxObject

    for package in ("maxogram.types", "maxogram.methods"):
        pkg = _pkg(package)
        exported = {getattr(pkg, n) for n in pkg.__all__}
        for info in pkgutil.iter_modules(pkg.__path__):
            if info.name.startswith("_"):
                continue
            mod = importlib.import_module(f"{package}.{info.name}")
            for attr, obj in vars(mod).items():
                if (
                    isinstance(obj, type)
                    and issubclass(obj, MaxObject)
                    and obj.__module__ == mod.__name__
                    and obj.__name__ == attr
                    and "[" not in obj.__name__  # параметризации Generic — не публичные
                    and not attr.startswith("_")
                ):
                    assert obj in exported, f"{mod.__name__}.{attr} не экспортирован"
