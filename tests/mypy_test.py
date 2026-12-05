from typing import Annotated, NewType, assert_type

import aioinject
from aioinject import Context, SyncContext


UserId = NewType("UserId", int)


class _Service:
    pass


class _Repository:
    def __init__(self, service: _Service) -> None:
        self.service = service


async def _async_resolve_type_forms(context: Context) -> None:
    assert_type(await context.resolve(_Service), _Service)
    assert_type(await context.resolve(UserId), UserId)
    assert_type(await context.resolve(_Service | None), _Service | None)
    assert_type(await context.resolve(list[_Service]), list[_Service])
    assert_type(
        await context.resolve(Annotated[_Service, "tag"]),
        Annotated[_Service, "tag"],
    )


def _sync_resolve_type_forms(context: SyncContext) -> None:
    assert_type(context.resolve(_Service), _Service)
    assert_type(context.resolve(UserId), UserId)
    assert_type(context.resolve(_Service | None), _Service | None)
    assert_type(context.resolve(_Repository), _Repository)


def _container_entry_points() -> None:
    container = aioinject.SyncContainer()
    with container:
        assert_type(container.root.resolve(_Service), _Service)
        with container.context() as ctx:
            assert_type(ctx.resolve(_Service | None), _Service | None)
