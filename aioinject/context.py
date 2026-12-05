from __future__ import annotations

import contextlib
import dataclasses
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager, AbstractContextManager
from types import TracebackType
from typing import TYPE_CHECKING, Final, Generic, Self, cast

from aioinject.scope import BaseScope, next_scope


if TYPE_CHECKING:
    from typing_extensions import TypeForm

    from aioinject import Container, Provider, SyncContainer
    from aioinject.extensions import ProviderExtension
    from aioinject.extensions.providers import ProviderInfo

from aioinject._types import ExecutionContext, T


__all__ = ["Context", "ProviderRecord", "SyncContext"]


@dataclasses.dataclass(slots=True, kw_only=True)
class ProviderRecord(Generic[T]):
    provider: Provider[T]
    info: ProviderInfo[T]
    ext: ProviderExtension[Provider[T]]


class Context:
    def __init__(
        self,
        scope: BaseScope,
        context: ExecutionContext,
        container: Container,
        lock_factory: Callable[[], AbstractAsyncContextManager[object]],
        cache: dict[type[object], object] | None = None,
    ) -> None:
        self.scope: Final = scope
        self.container: Final = container
        self._lock_factory: Callable[
            [], AbstractAsyncContextManager[object]
        ] = lock_factory

        self._context = context.copy()
        self._context[scope] = self

        self.cache: dict[type[object], object] = (
            cache if cache is not None else {}
        )
        self.cache[type(self)] = self
        self._exit_stack: contextlib.AsyncExitStack | None = None
        self._lock: AbstractAsyncContextManager[object] | None = None

    @property
    def exit_stack(self) -> contextlib.AsyncExitStack:
        if self._exit_stack is None:
            self._exit_stack = contextlib.AsyncExitStack()
        return self._exit_stack

    @property
    def lock(self) -> AbstractAsyncContextManager[object]:
        if self._lock is None:
            self._lock = self._lock_factory()
        return self._lock

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._exit_stack is not None:
            await self._exit_stack.__aexit__(exc_type, exc_val, exc_tb)

    async def resolve(self, /, type_: TypeForm[T]) -> T:
        return await self.container.registry.compile(
            cast("type[T]", type_),
            is_async=True,
        )(
            self._context,
            self.scope,
        )

    def context(
        self,
        context: dict[type[object], object] | None = None,
    ) -> Context:
        return Context(
            context=self._context,
            scope=next_scope(self.container.scopes, self.scope),
            container=self.container,
            cache=context,
            lock_factory=self._lock_factory,
        )

    def add_context(
        self,
        context: dict[type[object], object],
    ) -> None:
        for key, value in context.items():
            self.cache[key] = value


class SyncContext:
    def __init__(
        self,
        scope: BaseScope,
        context: ExecutionContext,
        container: SyncContainer,
        lock_factory: Callable[[], AbstractContextManager[object]],
        cache: dict[type[object], object] | None = None,
    ) -> None:
        self.scope: Final = scope
        self.container: Final = container
        self._lock_factory: Callable[[], AbstractContextManager[object]] = (
            lock_factory
        )

        self._context = context.copy()
        self._context[scope] = self

        self.cache: dict[type[object], object] = (
            cache if cache is not None else {}
        )
        self.cache[type(self)] = self
        self._exit_stack: contextlib.ExitStack | None = None
        self._lock: AbstractContextManager[object] | None = None

    @property
    def exit_stack(self) -> contextlib.ExitStack:
        if self._exit_stack is None:
            self._exit_stack = contextlib.ExitStack()
        return self._exit_stack

    @property
    def lock(self) -> AbstractContextManager[object]:
        if self._lock is None:
            self._lock = self._lock_factory()
        return self._lock

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._exit_stack is not None:
            self._exit_stack.__exit__(exc_type, exc_val, exc_tb)

    def resolve(self, /, type_: TypeForm[T]) -> T:
        return self.container.registry.compile(
            cast("type[T]", type_),
            is_async=False,
        )(
            self._context,
            self.scope,
        )

    def context(
        self,
        context: dict[type[object], object] | None = None,
    ) -> SyncContext:
        return SyncContext(
            context=self._context,
            scope=next_scope(self.container.scopes, self.scope),
            container=self.container,
            cache=context,
            lock_factory=self._lock_factory,
        )

    def add_context(
        self,
        context: dict[type[object], object],
    ) -> None:  # pragma: no cover
        for key, value in context.items():
            self.cache[key] = value
