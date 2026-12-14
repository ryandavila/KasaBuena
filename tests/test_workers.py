import asyncio
from unittest.mock import AsyncMock

import pytest

from api import main, workers
from api.kasa_service import DeviceRegistry
from api.workers import Worker


def test_discovery_retries_failed_startup_then_stops(monkeypatch):
    monkeypatch.setattr(workers, "_RETRY_DELAYS", (0,))
    registry = DeviceRegistry()
    registry.discover_all = AsyncMock(side_effect=[RuntimeError("offline"), None])
    registry.attach_cloud = AsyncMock()
    monkeypatch.setattr(main, "registry", registry)
    worker = Worker("discovery", main._discover, once=True)
    asyncio.run(worker.run())
    assert registry.ready
    assert worker.state == "finished" and worker.retries == 1
    assert registry.discover_all.await_count == 2


def test_crashes_and_unexpected_exits_share_a_bounded_budget(monkeypatch, caplog):
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", sleep)
    start = AsyncMock(side_effect=[ValueError("private"), None, None, None])
    worker = Worker("recorder", start)
    asyncio.run(worker.run())
    assert [call.args[0] for call in sleep.await_args_list] == [1, 5, 30]
    assert start.await_count == 4
    assert worker.state == "failed" and worker.retries == 3
    assert "private" not in caplog.text


def test_cancel_during_backoff_never_restarts():
    async def scenario():
        start = AsyncMock(side_effect=RuntimeError())
        worker = Worker("scheduler", start)
        task = asyncio.create_task(worker.run())
        await asyncio.sleep(0)
        assert worker.state == "retrying"
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        start.assert_awaited_once()
        assert worker.state == "cancelled"

    asyncio.run(scenario())


def test_live_worker_cancellation_propagates():
    worker = Worker("alerts", AsyncMock(side_effect=asyncio.CancelledError))
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(worker.run())
    assert worker.state == "cancelled" and worker.retries == 0
