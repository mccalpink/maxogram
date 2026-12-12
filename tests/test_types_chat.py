"""Тесты для types/chat.py."""

from __future__ import annotations

from maxogram.enums import ChatAdminPermission
from maxogram.types.chat import (
    Chat,
    ChatAdmin,
    ChatAdminsList,
    ChatList,
    ChatMember,
    ChatMembersList,
    ChatPatch,
    FailedUserDetails,
    ModifyMembersResult,
)

CHAT_DATA = {
    "chat_id": 222,
    "type": "dialog",
    "status": "active",
    "title": "Тестовый чат",
    "last_event_time": 1711000000000,
    "participants_count": 2,
    "is_public": False,
}


class TestChat:
    def test_create(self) -> None:
        chat = Chat.model_validate(CHAT_DATA)
        assert chat.chat_id == 222
        assert chat.type == "dialog"
        assert chat.status == "active"
        assert chat.participants_count == 2
        assert chat.is_public is False

    def test_optional_fields(self) -> None:
        chat = Chat.model_validate(CHAT_DATA)
        assert chat.owner_id is None
        assert chat.link is None
        assert chat.description is None
        assert chat.pinned_message is None

    def test_round_trip(self) -> None:
        chat = Chat.model_validate(CHAT_DATA)
        dumped = chat.model_dump()
        chat2 = Chat.model_validate(dumped)
        assert chat2.chat_id == chat.chat_id


ALL_PERMISSIONS = [p.value for p in ChatAdminPermission]


class TestChatMember:
    def test_all_permissions_and_alias(self) -> None:
        """Given участник со всеми 11 правами и alias, When разбираем, Then всё разобрано."""
        data = {
            "user_id": 111,
            "name": "Иван",
            "first_name": "Иван",
            "is_bot": False,
            "last_activity_time": 1711000000000,
            "last_access_time": 1711000000000,
            "is_owner": False,
            "is_admin": True,
            "join_time": 1710000000000,
            "permissions": ALL_PERMISSIONS,
            "alias": "Модератор",
        }
        member = ChatMember.model_validate(data)
        assert member.permissions is not None
        assert len(member.permissions) == 11
        assert ChatAdminPermission.EDIT in member.permissions
        assert member.alias == "Модератор"

    def test_alias_default_none(self) -> None:
        """Given участник без alias, When разбираем, Then alias is None."""
        data = {
            "user_id": 111,
            "name": "Иван",
            "first_name": "Иван",
            "is_bot": False,
            "last_activity_time": 1711000000000,
            "last_access_time": 1711000000000,
            "is_owner": False,
            "is_admin": False,
            "join_time": 1710000000000,
        }
        assert ChatMember.model_validate(data).alias is None

    def test_create(self) -> None:
        data = {
            "user_id": 111,
            "name": "Иван",
            "is_bot": False,
            "last_activity_time": 1711000000000,
            "last_access_time": 1711000000000,
            "is_owner": True,
            "is_admin": True,
            "join_time": 1710000000000,
            "permissions": ["read_all_messages", "add_remove_members"],
        }
        member = ChatMember.model_validate(data)
        assert member.is_owner is True
        assert member.is_admin is True
        assert member.permissions is not None
        assert len(member.permissions) == 2


class TestChatPatch:
    def test_all_optional(self) -> None:
        patch = ChatPatch()
        assert patch.title is None
        assert patch.icon is None

    def test_description_in_dump(self) -> None:
        """Given description, When dump exclude_none, Then поле присутствует."""
        patch = ChatPatch(description="x")
        assert patch.model_dump(exclude_none=True) == {"description": "x"}

    def test_empty_description_kept(self) -> None:
        """Given пустое описание (удаление), When dump exclude_none, Then остаётся ''."""
        assert ChatPatch(description="").model_dump(exclude_none=True) == {"description": ""}


class TestChatAdmins:
    def test_admins_list_dump(self) -> None:
        """Given список админов, When dump exclude_none, Then значения enum как строки."""
        admins = ChatAdminsList(
            admins=[
                ChatAdmin(
                    user_id=1,
                    permissions=[ChatAdminPermission.EDIT, ChatAdminPermission.WRITE],
                )
            ]
        )
        assert admins.model_dump(exclude_none=True) == {
            "admins": [{"user_id": 1, "permissions": ["edit", "write"]}]
        }

    def test_admin_alias(self) -> None:
        """Given alias, When разбираем, Then alias сохранён."""
        admin = ChatAdmin.model_validate(
            {"user_id": 2, "permissions": ["view_stats", "can_call"], "alias": "A"}
        )
        assert admin.alias == "A"
        assert admin.permissions == [ChatAdminPermission.VIEW_STATS, ChatAdminPermission.CAN_CALL]


class TestModifyMembersResult:
    def test_with_failures(self) -> None:
        """Given ответ с failed-полями, When разбираем, Then они заполнены."""
        res = ModifyMembersResult.model_validate(
            {
                "success": True,
                "failed_user_ids": [5],
                "failed_user_details": [
                    {"error_code": "add.participant.privacy", "user_ids": [5]}
                ],
            }
        )
        assert res.success is True
        assert res.failed_user_ids == [5]
        assert res.failed_user_details == [
            FailedUserDetails(error_code="add.participant.privacy", user_ids=[5])
        ]

    def test_without_failures(self) -> None:
        """Given ответ без failed-полей, When разбираем, Then они None."""
        res = ModifyMembersResult.model_validate({"success": True})
        assert res.failed_user_ids is None
        assert res.failed_user_details is None


class TestChatList:
    def test_create(self) -> None:
        data = {
            "chats": [CHAT_DATA],
            "marker": 123,
        }
        chat_list = ChatList.model_validate(data)
        assert len(chat_list.chats) == 1
        assert chat_list.marker == 123


class TestChatMembersList:
    def test_create(self) -> None:
        data = {
            "members": [
                {
                    "user_id": 111,
                    "name": "Иван",
                    "is_bot": False,
                    "last_activity_time": 1711000000000,
                    "last_access_time": 1711000000000,
                    "is_owner": False,
                    "is_admin": False,
                    "join_time": 1710000000000,
                }
            ],
            "marker": None,
        }
        members = ChatMembersList.model_validate(data)
        assert len(members.members) == 1
        assert members.marker is None
