import anyio

from aioinject import Container, Singleton


async def test_concurrent_singleton_resolve() -> None:
    creation_count = 0
    instances: list[object] = []

    async def make_resource() -> object:
        nonlocal creation_count
        creation_count += 1
        instance = object()
        instances.append(instance)
        await anyio.sleep(0.01)
        return instance

    container = Container(lock_factory=anyio.Lock)
    container.register(Singleton(make_resource, object))

    async def resolve_once(results: list[object]) -> None:
        async with container.context() as ctx:
            results.append(await ctx.resolve(object))

    results: list[object] = []
    async with anyio.create_task_group() as tg:
        for _ in range(20):
            tg.start_soon(resolve_once, results)

    assert creation_count == 1, f"expected 1 creation, got {creation_count}"
    assert all(r is instances[0] for r in results)
