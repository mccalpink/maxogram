"""Тесты для types/user.py."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from maxogram.types.chat import ChatMember
from maxogram.types.user import (
    BotCommand,
    BotCommandsInfo,
    BotCommandsPatch,
    BotInfo,
    BotPatch,
    User,
    UserWithPhoto,
)

# Формат по схеме v0.0.34: first_name/last_name, без name
USER_DATA = {
    "user_id": 111,
    "first_name": "Иван",
    "last_name": "Петров",
    "username": "ivan",
    "is_bot": False,
}

# Старый формат: только name, с last_activity_time
LEGACY_USER_DATA = {
    "user_id": 111,
    "name": "Иван",
    "username": "ivan",
    "is_bot": False,
    "last_activity_time": 1711000000000,
}


class TestUser:
    def test_create_schema_format(self) -> None:
        """Given ответ по схеме без name/last_activity_time, Then name собирается."""
        user = User.model_validate(USER_DATA)
        assert user.user_id == 111
        assert user.first_name == "Иван"
        assert user.last_name == "Петров"
        assert user.name == "Иван Петров"
        assert user.username == "ivan"
        assert user.is_bot is False
        assert user.last_activity_time is None

    def test_legacy_format(self) -> None:
        """Given только name (старый формат), Then first_name == name."""
        user = User.model_validate(LEGACY_USER_DATA)
        assert user.first_name == "Иван"
        assert user.name == "Иван"
        assert user.last_name is None
        assert user.last_activity_time == 1711000000000

    def test_both_names_kept_as_is(self) -> None:
        data = {**USER_DATA, "name": "Ваня"}
        user = User.model_validate(data)
        assert user.first_name == "Иван"
        assert user.name == "Ваня"

    def test_first_name_only(self) -> None:
        data = {"user_id": 1, "first_name": "Иван", "is_bot": False}
        user = User.model_validate(data)
        assert user.name == "Иван"

    def test_null_names_filled(self) -> None:
        data = {**USER_DATA, "name": None, "last_name": None}
        user = User.model_validate(data)
        assert user.name == "Иван"

    def test_no_names_invalid(self) -> None:
        with pytest.raises(ValidationError):
            User.model_validate({"user_id": 1, "is_bot": False})

    def test_keyword_construction(self) -> None:
        user = User(user_id=1, first_name="А", last_name="Б", is_bot=False)
        assert user.name == "А Б"

    def test_username_optional(self) -> None:
        data = {**USER_DATA, "username": None}
        user = User.model_validate(data)
        assert user.username is None

    def test_round_trip(self) -> None:
        user = User.model_validate(USER_DATA)
        dumped = user.model_dump()
        user2 = User.model_validate(dumped)
        assert user2.user_id == user.user_id
        assert user2.name == user.name


class TestUserWithPhoto:
    def test_extends_user(self) -> None:
        data = {
            **USER_DATA,
            "description": "Описание",
            "avatar_url": "https://example.com/avatar.jpg",
            "full_avatar_url": "https://example.com/full.jpg",
        }
        user = UserWithPhoto.model_validate(data)
        assert user.user_id == 111
        assert user.description == "Описание"
        assert user.avatar_url is not None
        assert user.name == "Иван Петров"

    def test_legacy_format(self) -> None:
        user = UserWithPhoto.model_validate(LEGACY_USER_DATA)
        assert user.first_name == "Иван"


class TestBotCommand:
    def test_create(self) -> None:
        cmd = BotCommand(name="start", description="Начать")
        assert cmd.name == "start"
        assert cmd.description == "Начать"

    def test_description_optional(self) -> None:
        cmd = BotCommand(name="help")
        assert cmd.description is None


class TestBotInfo:
    def test_with_commands(self) -> None:
        data = {
            **USER_DATA,
            "is_bot": True,
            "commands": [
                {"name": "start", "description": "Начать"},
                {"name": "help"},
            ],
        }
        bot = BotInfo.model_validate(data)
        assert bot.is_bot is True
        assert bot.commands is not None
        assert len(bot.commands) == 2
        assert bot.commands[0].name == "start"
        assert bot.first_name == "Иван"
        assert bot.name == "Иван Петров"


class TestBotPatch:
    def test_all_optional(self) -> None:
        patch = BotPatch()
        assert patch.name is None
        assert patch.description is None
        assert patch.commands is None
        assert patch.photo is None

    def test_with_values(self) -> None:
        patch = BotPatch(name="NewBot", description="Desc")
        assert patch.name == "NewBot"


class TestBotCommandsInfo:
    def test_default_none(self) -> None:
        assert BotCommandsInfo().commands is None

    def test_with_commands(self) -> None:
        info = BotCommandsInfo.model_validate({"commands": [{"name": "start"}]})
        assert info.commands is not None
        assert info.commands[0].name == "start"


class TestBotCommandsPatch:
    def test_dump(self) -> None:
        patch = BotCommandsPatch(commands=[BotCommand(name="start", description="Запуск")])
        assert patch.model_dump(exclude_none=True) == {
            "commands": [{"name": "start", "description": "Запуск"}]
        }

    def test_commands_required(self) -> None:
        with pytest.raises(ValidationError):
            BotCommandsPatch.model_validate({})


class TestChatMemberSchema:
    def test_schema_response(self) -> None:
        data = {
            **USER_DATA,
            "last_access_time": 1,
            "is_owner": False,
            "is_admin": True,
            "join_time": 2,
        }
        member = ChatMember.model_validate(data)
        assert member.first_name == "Иван"
        assert member.name == "Иван Петров"
        assert member.last_activity_time is None
