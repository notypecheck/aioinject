import functools
from typing import TypeVar

from aioinject import Singleton, SyncContainer
from aioinject.validation.rules import DEFAULT_RULES
from aioinject.validation.validate import validate_or_err


T = TypeVar("T")


class _Settings:
    def __init__(self, value: str = "settings") -> None:
        self.value = value


def _make_instance(cls: type[T]) -> T:
    return cls()


def test_generic_partial_returns_concrete_class() -> None:
    container = SyncContainer()
    container.register(Singleton(functools.partial(_make_instance, _Settings)))

    validate_or_err(container, DEFAULT_RULES)

    dependencies = container.registry.providers[_Settings][0].info.dependencies
    assert not dependencies, (
        "the settings class is passed as the first argument, so the accessor"
        f" has nothing to inject: {dependencies}"
    )

    with container:
        settings = container.root.resolve(_Settings)

    assert isinstance(settings, _Settings)
    assert settings.value == "settings"
