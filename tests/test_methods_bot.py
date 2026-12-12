"""Тесты для methods/bot.py."""

from __future__ import annotations

import warnings
from typing import Any

import pytest

from maxogram.methods.bot import EditMyCommands, EditMyInfo, GetMyInfo
from maxogram.types.user import BotCommand, BotCommandsInfo, BotInfo


def _body(m: Any) -> dict[str, Any]:
    """Тело запроса так, как его собирает сессия."""
    exclude = m.__query_params__ | set(m.__path_params__)
    return m.model_dump(exclude=exclude, exclude_none=True)


@pytest.fixture(autouse=True)
def _ignore_edit_my_info_deprecation() -> Any:
    """Тесты старого поведения EditMyInfo не должны падать из-за предупреждения."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=DeprecationWarning, module=__name__)
        yield


class TestEditMyCommands:
    """Тесты PATCH /me/commands — редактирование команд бота.

    Given: список команд; When: создаём метод; Then: путь, метод, тело и тип ответа по схеме.
    """

    def test_metadata(self) -> None:
        assert EditMyCommands.__api_path__ == "/me/commands"
        assert EditMyCommands.__http_method__ == "PATCH"
        assert EditMyCommands.__returning__ is BotCommandsInfo
        assert EditMyCommands.__query_params__ == set()
        assert EditMyCommands.__path_params__ == {}

    def test_body(self) -> None:
        m = EditMyCommands(
            commands=[
                BotCommand(name="start", description="Начать"),
                BotCommand(name="help", description="Помощь"),
            ]
        )
        assert _body(m) == {
            "commands": [
                {"name": "start", "description": "Начать"},
                {"name": "help", "description": "Помощь"},
            ]
        }

    def test_body_from_dicts(self) -> None:
        """Команды можно передать словарями — они валидируются в BotCommand."""
        m = EditMyCommands(commands=[{"name": "start", "description": "Начать"}])  # type: ignore[list-item]
        assert isinstance(m.commands[0], BotCommand)
        assert _body(m) == {"commands": [{"name": "start", "description": "Начать"}]}

    def test_empty_list_resets_commands(self) -> None:
        """Пустой список остаётся в теле (сброс команд), exclude_none его не убирает."""
        assert _body(EditMyCommands(commands=[])) == {"commands": []}

    def test_commands_required(self) -> None:
        with pytest.raises(ValueError):
            EditMyCommands()  # type: ignore[call-arg]

    def test_no_deprecation_warning(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            EditMyCommands(commands=[BotCommand(name="start")])


class TestGetMyInfo:
    """Тесты GET /me — получение информации о боте."""

    def test_metadata(self) -> None:
        assert GetMyInfo.__api_path__ == "/me"
        assert GetMyInfo.__http_method__ == "GET"
        assert GetMyInfo.__returning__ is BotInfo
        assert GetMyInfo.__query_params__ == set()
        assert GetMyInfo.__path_params__ == {}

    def test_create(self) -> None:
        m = GetMyInfo()
        assert isinstance(m, GetMyInfo)

    def test_body_empty(self) -> None:
        """GET без параметров — body пуст."""
        m = GetMyInfo()
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert body == {}


class TestEditMyInfo:
    """Тесты PATCH /me — редактирование информации о боте."""

    def test_metadata(self) -> None:
        assert EditMyInfo.__api_path__ == "/me"
        assert EditMyInfo.__http_method__ == "PATCH"
        assert EditMyInfo.__returning__ is BotInfo
        assert EditMyInfo.__query_params__ == set()
        assert EditMyInfo.__path_params__ == {}

    def test_create_empty(self) -> None:
        """Все поля опциональны — можно создать без аргументов."""
        m = EditMyInfo()
        assert m.name is None
        assert m.description is None
        assert m.commands is None
        assert m.photo is None

    def test_create_with_name(self) -> None:
        m = EditMyInfo(name="MyBot")
        assert m.name == "MyBot"

    def test_create_with_commands(self) -> None:
        cmds = [
            BotCommand(name="start", description="Начать"),
            BotCommand(name="help"),
        ]
        m = EditMyInfo(commands=cmds)
        assert m.commands is not None
        assert len(m.commands) == 2
        assert m.commands[0].name == "start"

    def test_create_with_all_fields(self) -> None:
        m = EditMyInfo(
            name="Bot",
            description="Описание",
            commands=[BotCommand(name="start")],
            photo={"url": "https://example.com/photo.jpg"},  # type: ignore[arg-type]
        )
        assert m.name == "Bot"
        assert m.description == "Описание"
        assert m.commands is not None
        assert m.photo is not None

    def test_body_excludes_none(self) -> None:
        """Только заполненные поля попадают в body."""
        m = EditMyInfo(name="Bot")
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert body == {"name": "Bot"}

    def test_body_all_none(self) -> None:
        """Если ничего не задано — body пуст."""
        m = EditMyInfo()
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert body == {}

    def test_body_with_commands(self) -> None:
        """Команды сериализуются корректно."""
        m = EditMyInfo(
            commands=[BotCommand(name="start", description="Начать")],
        )
        exclude = m.__query_params__ | set(m.__path_params__)
        body = m.model_dump(exclude=exclude, exclude_none=True)
        assert "commands" in body
        assert len(body["commands"]) == 1
        assert body["commands"][0]["name"] == "start"
        assert body["commands"][0]["description"] == "Начать"

    def test_deprecation_warning(self) -> None:
        """Создание EditMyInfo предупреждает; stacklevel указывает на этот файл."""
        with pytest.warns(DeprecationWarning, match="EditMyCommands") as rec:
            m = EditMyInfo(name="Bot")
        assert len(rec) == 1
        assert rec[0].filename == __file__
        # Запрос прежний
        assert m.__api_path__ == "/me"
        assert m.__http_method__ == "PATCH"
        assert _body(m) == {"name": "Bot"}

    def test_init_not_overridden(self) -> None:
        """__init__ не переопределён: сохраняется типизированный __init__ Pydantic."""
        assert "__init__" not in vars(EditMyInfo)

    def test_docstring_mentions_removal(self) -> None:
        assert EditMyInfo.__doc__ is not None
        assert "июле 2026" in EditMyInfo.__doc__
        assert "EditMyCommands" in EditMyInfo.__doc__
