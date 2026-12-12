"""Тесты для methods/member.py — методы участников чата."""

from __future__ import annotations

import pytest

from maxogram.enums import ChatAdminPermission
from maxogram.methods.member import (
    AddAdmins,
    AddMembers,
    GetAdmins,
    GetMembers,
    GetMembership,
    RemoveAdmin,
    RemoveMember,
)
from maxogram.types.chat import (
    ChatAdmin,
    ChatMember,
    ChatMembersList,
    ModifyMembersResult,
)
from maxogram.types.misc import SimpleQueryResult


class TestGetMembers:
    """Тесты GET /chats/{chatId}/members."""

    def test_metadata(self) -> None:
        assert GetMembers.__api_path__ == "/chats/{chatId}/members"
        assert GetMembers.__http_method__ == "GET"
        assert GetMembers.__returning__ is ChatMembersList
        assert GetMembers.__path_params__ == {"chat_id": "chatId"}
        assert GetMembers.__query_params__ == {"user_ids", "marker", "count"}

    def test_create(self) -> None:
        method = GetMembers(chat_id=10)
        assert method.chat_id == 10
        assert method.user_ids is None
        assert method.marker is None
        assert method.count is None

    def test_create_with_optionals(self) -> None:
        method = GetMembers(chat_id=10, user_ids=[1, 2], marker=5, count=20)
        assert method.user_ids == [1, 2]
        assert method.marker == 5
        assert method.count == 20

    def test_body_serialization(self) -> None:
        """Body не содержит query_params и path_params."""
        method = GetMembers(chat_id=10, user_ids=[1, 2], marker=5, count=20)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}
        assert "chat_id" not in body
        assert "user_ids" not in body
        assert "marker" not in body
        assert "count" not in body

    def test_body_serialization_defaults(self) -> None:
        """При None-полях и exclude_none body тоже пуст."""
        method = GetMembers(chat_id=10)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}


class TestAddMembers:
    """Тесты POST /chats/{chatId}/members."""

    def test_metadata(self) -> None:
        assert AddMembers.__api_path__ == "/chats/{chatId}/members"
        assert AddMembers.__http_method__ == "POST"
        assert AddMembers.__returning__ is ModifyMembersResult
        assert AddMembers.__path_params__ == {"chat_id": "chatId"}
        assert AddMembers.__query_params__ == set()

    def test_create(self) -> None:
        method = AddMembers(chat_id=10, user_ids=[100, 200])
        assert method.chat_id == 10
        assert method.user_ids == [100, 200]

    def test_body_serialization(self) -> None:
        """Body содержит user_ids, но НЕ chat_id."""
        method = AddMembers(chat_id=10, user_ids=[100, 200])
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {"user_ids": [100, 200]}
        assert "chat_id" not in body


class TestRemoveMember:
    """Тесты DELETE /chats/{chatId}/members."""

    def test_metadata(self) -> None:
        assert RemoveMember.__api_path__ == "/chats/{chatId}/members"
        assert RemoveMember.__http_method__ == "DELETE"
        assert RemoveMember.__returning__ is SimpleQueryResult
        assert RemoveMember.__path_params__ == {"chat_id": "chatId"}
        assert RemoveMember.__query_params__ == {"user_id", "block"}

    def test_create(self) -> None:
        method = RemoveMember(chat_id=10, user_id=999)
        assert method.chat_id == 10
        assert method.user_id == 999
        assert method.block is None

    def test_create_with_block(self) -> None:
        method = RemoveMember(chat_id=10, user_id=999, block=True)
        assert method.block is True

    def test_body_serialization(self) -> None:
        """Body не содержит query_params (user_id, block) и path_params (chat_id)."""
        method = RemoveMember(chat_id=10, user_id=999, block=True)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}
        assert "chat_id" not in body
        assert "user_id" not in body
        assert "block" not in body


class TestGetMembership:
    """Тесты GET /chats/{chatId}/members/me."""

    def test_metadata(self) -> None:
        assert GetMembership.__api_path__ == "/chats/{chatId}/members/me"
        assert GetMembership.__http_method__ == "GET"
        assert GetMembership.__returning__ is ChatMember
        assert GetMembership.__path_params__ == {"chat_id": "chatId"}
        assert GetMembership.__query_params__ == set()

    def test_create(self) -> None:
        method = GetMembership(chat_id=42)
        assert method.chat_id == 42

    def test_body_serialization(self) -> None:
        """Body пуст — только path-параметры."""
        method = GetMembership(chat_id=42)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}


class TestGetAdmins:
    """Тесты GET /chats/{chatId}/members/admins."""

    def test_metadata(self) -> None:
        assert GetAdmins.__api_path__ == "/chats/{chatId}/members/admins"
        assert GetAdmins.__http_method__ == "GET"
        assert GetAdmins.__returning__ is ChatMembersList
        assert GetAdmins.__path_params__ == {"chat_id": "chatId"}
        assert GetAdmins.__query_params__ == set()

    def test_create(self) -> None:
        method = GetAdmins(chat_id=77)
        assert method.chat_id == 77

    def test_body_serialization(self) -> None:
        """Body пуст — только path-параметры."""
        method = GetAdmins(chat_id=77)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}


class TestAddMembersResult:
    """Ответ POST /chats/{chatId}/members разбирается в ModifyMembersResult."""

    def test_parse_partial_failure(self) -> None:
        """Given ответ с failed_user_ids/details, When разбор, Then поля заполнены."""
        result = AddMembers.__returning__.model_validate(
            {
                "success": False,
                "message": "partial",
                "failed_user_ids": [5, 6],
                "failed_user_details": [
                    {"error_code": "add.participant.privacy", "user_ids": [5]},
                    {"error_code": "add.participant.not.found", "user_ids": [6]},
                ],
            }
        )
        assert isinstance(result, ModifyMembersResult)
        assert result.failed_user_ids == [5, 6]
        assert result.failed_user_details is not None
        assert result.failed_user_details[0].error_code == "add.participant.privacy"
        assert result.failed_user_details[1].user_ids == [6]

    def test_parse_success_without_failures(self) -> None:
        """Given ответ без failed_*, When разбор, Then поля None."""
        result = ModifyMembersResult.model_validate({"success": True})
        assert result.success is True
        assert result.failed_user_ids is None
        assert result.failed_user_details is None


class TestAddAdmins:
    """Тесты POST /chats/{chatId}/members/admins."""

    def test_metadata(self) -> None:
        assert AddAdmins.__api_path__ == "/chats/{chatId}/members/admins"
        assert AddAdmins.__http_method__ == "POST"
        assert AddAdmins.__returning__ is SimpleQueryResult
        assert AddAdmins.__path_params__ == {"chat_id": "chatId"}
        assert AddAdmins.__query_params__ == set()

    def test_create(self) -> None:
        method = AddAdmins(
            chat_id=1,
            admins=[ChatAdmin(user_id=2, permissions=[ChatAdminPermission.PIN_MESSAGE])],
        )
        assert method.chat_id == 1
        assert method.admins[0].user_id == 2

    def test_body_serialization(self) -> None:
        """Body = {"admins": [...]} без chat_id; alias опускается, если не задан."""
        method = AddAdmins(
            chat_id=1,
            admins=[
                ChatAdmin(user_id=2, permissions=["pin_message"]),  # type: ignore[list-item]
                ChatAdmin(user_id=3, permissions=["add_admins"], alias="Шеф"),  # type: ignore[list-item]
            ],
        )
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {
            "admins": [
                {"user_id": 2, "permissions": ["pin_message"]},
                {"user_id": 3, "permissions": ["add_admins"], "alias": "Шеф"},
            ]
        }

    def test_user_ids_rejected(self) -> None:
        """Given user_ids вместо admins, When создание, Then ValueError с подсказкой."""
        with pytest.raises(ValueError, match="admins: list\\[ChatAdmin\\]"):
            AddAdmins(chat_id=1, user_ids=[2])  # type: ignore[call-arg]

    def test_user_ids_with_admins_rejected(self) -> None:
        """Лишнее user_ids не уходит в тело даже рядом с валидным admins."""
        with pytest.raises(ValueError, match="user_ids"):
            AddAdmins(  # type: ignore[call-arg]
                chat_id=1,
                admins=[ChatAdmin(user_id=2, permissions=["pin_message"])],  # type: ignore[list-item]
                user_ids=[2],
            )

    def test_admins_required(self) -> None:
        with pytest.raises(ValueError):
            AddAdmins(chat_id=1)  # type: ignore[call-arg]


class TestRemoveAdmin:
    """Тесты DELETE /chats/{chatId}/members/admins/{userId}."""

    def test_metadata(self) -> None:
        assert RemoveAdmin.__api_path__ == "/chats/{chatId}/members/admins/{userId}"
        assert RemoveAdmin.__http_method__ == "DELETE"
        assert RemoveAdmin.__returning__ is SimpleQueryResult
        assert RemoveAdmin.__path_params__ == {"chat_id": "chatId", "user_id": "userId"}
        assert RemoveAdmin.__query_params__ == set()

    def test_path_substitution(self) -> None:
        """Оба id подставляются в путь так же, как это делает сессия."""
        method = RemoveAdmin(chat_id=11, user_id=22)
        path = method.__api_path__
        for field_name, api_name in method.__path_params__.items():
            path = path.replace(f"{{{api_name}}}", str(getattr(method, field_name)))
        assert path == "/chats/11/members/admins/22"

    def test_body_empty(self) -> None:
        method = RemoveAdmin(chat_id=11, user_id=22)
        body = method.model_dump(
            exclude=method.__query_params__ | set(method.__path_params__),
            exclude_none=True,
        )
        assert body == {}
