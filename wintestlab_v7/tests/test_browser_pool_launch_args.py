"""Unit tests for BrowserContextPool helper logic (coverage uplift)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from wintestlab_v7.core.browser_pool import BrowserContextPool, PerformanceConfig
from wintestlab_v7.core.gpu_fallback import GPUFallbackResult


def _fake_context() -> SimpleNamespace:
    closed = {"value": False}

    async def close():
        closed["value"] = True

    ctx = SimpleNamespace(pages=[], close=close)
    ctx.is_closed = lambda: closed["value"]
    return ctx


def test_build_launch_arguments_gpu_linux():
    pool = BrowserContextPool(PerformanceConfig(performance_preset="fast"))
    pool._platform = "Linux"
    fallback = GPUFallbackResult(mode="gpu", launch_args=["--base-flag"])

    launch = pool._build_launch_arguments_from_fallback(headless=False, fallback_result=fallback)

    args = launch["args"]
    assert launch["headless"] is False
    assert "--base-flag" in args
    assert "--use-gl=egl" in args  # Linux GPU extras
    assert "--disable-dev-shm-usage" in args  # preset arguments
    assert "--disable-blink-features=AutomationControlled" in args


def test_build_launch_arguments_software_headless():
    pool = BrowserContextPool(PerformanceConfig(performance_preset="quality"))
    pool._platform = "Windows"
    fallback = GPUFallbackResult(mode="software", launch_args=["--software-base"])

    launch = pool._build_launch_arguments_from_fallback(headless=True, fallback_result=fallback)
    args = launch["args"]
    assert "--software-base" in args
    assert "--force-color-profile=srgb" in args  # quality preset
    # headless software mode should not add platform GPU args
    assert "--use-angle=d3d11" not in args


def test_get_gpu_arguments_platforms(monkeypatch):
    pool = BrowserContextPool()
    pool._platform = "Windows"
    win_args = pool._get_gpu_arguments()
    assert "--use-angle=d3d11" in win_args

    pool._platform = "Darwin"
    mac_args = pool._get_gpu_arguments()
    assert "--use-angle=metal" in mac_args

    pool._platform = "Linux"
    linux_args = pool._get_gpu_arguments()
    assert "--use-gl=egl" in linux_args


@pytest.mark.asyncio
async def test_recycle_context_and_metrics():
    pool = BrowserContextPool()
    ctx = _fake_context()
    pool._available_contexts.append(ctx)
    pool._in_use_contexts["ctx"] = ctx

    await pool.recycle_context(ctx)

    assert ctx not in pool._available_contexts
    assert "ctx" not in pool._in_use_contexts
    # metrics counter incremented via recycle
    assert pool.metrics.total_contexts_recycled > 0


def test_tracked_process_ids(monkeypatch):
    proc = SimpleNamespace(pid=4242)
    transport = SimpleNamespace(_proc=proc)
    connection = SimpleNamespace(_transport=transport)
    impl = SimpleNamespace(_connection=connection)
    pool = BrowserContextPool()
    pool._browser = SimpleNamespace(_impl_obj=impl)

    assert pool.tracked_process_ids() == [4242]


def test_build_launch_arguments_deprecated_gpu():
    pool = BrowserContextPool(PerformanceConfig(performance_preset="fast"))
    pool._platform = "Windows"

    launch = pool._build_launch_arguments(headless=False, enable_gpu=True)
    args = launch["args"]
    assert "--use-angle=d3d11" in args
    assert "--enable-logging" in args


@pytest.mark.asyncio
async def test_clean_context_closes_pages():
    class DummyPage:
        def __init__(self):
            self.closed = False

        async def close(self):
            self.closed = True

        async def evaluate(self, script):
            return None

    class DummyContext:
        def __init__(self):
            self.pages = [DummyPage(), DummyPage()]

        async def clear_cookies(self):
            pass

        async def new_page(self):
            page = DummyPage()
            self.created_page = page
            return page

    pool = BrowserContextPool()
    ctx = DummyContext()

    await pool._clean_context(ctx)  # type: ignore[arg-type]

    assert all(page.closed for page in ctx.pages)
    assert getattr(ctx, "created_page").closed


@pytest.mark.asyncio
async def test_cleanup_orphaned_contexts(monkeypatch):
    pool = BrowserContextPool()

    class DummyCtx(SimpleNamespace):
        async def close(self):
            self.closed = True

    available = DummyCtx(closed=True, is_closed=lambda: True)
    in_use = DummyCtx(closed=True, is_closed=lambda: True)

    pool._available_contexts.append(available)
    pool._in_use_contexts["ctx"] = in_use

    cleaned = await pool.cleanup_orphaned_contexts()

    assert cleaned == 2
    assert available not in pool._available_contexts
    assert "ctx" not in pool._in_use_contexts
    assert pool.metrics.total_orphans_cleaned >= 2


@pytest.mark.asyncio
async def test_initialize_and_shutdown_without_playwright(monkeypatch):
    pool = BrowserContextPool()
    pool.performance_manager.performance_profile = "balanced"

    class DummyLauncher:
        async def launch(self, **kwargs):
            browser = SimpleNamespace(
                close=AsyncMock(),
                new_context=AsyncMock(return_value=SimpleNamespace(close=AsyncMock()))
            )
            browser._impl_obj = SimpleNamespace(_connection=None)
            return browser

    class DummyPlaywright:
        def __init__(self):
            self.chromium = DummyLauncher()

        async def stop(self):
            pass

    class DummyManager:
        async def start(self):
            return DummyPlaywright()

    monkeypatch.setattr(
        "wintestlab_v7.core.browser_pool.async_playwright",
        lambda: DummyManager()
    )

    pool.health_monitor = SimpleNamespace(start=AsyncMock(), stop=AsyncMock())
    pool.cleanup_service = SimpleNamespace(start=AsyncMock(), stop=AsyncMock())

    async def fake_fallback(preferred="gpu"):
        return GPUFallbackResult(mode="software" if preferred != "gpu" else "gpu", launch_args=["--enable-gpu"])

    monkeypatch.setattr(pool._gpu_fallback_handler, "initialize_with_fallback", fake_fallback)

    await pool.initialize(browser_type="chromium", headless=False)
    assert pool.initialized is True

    # Calling initialize again while already initialized should raise
    with pytest.raises(RuntimeError):
        await pool.initialize(browser_type="chromium", headless=False)

    pool._available_contexts.append(SimpleNamespace(close=AsyncMock()))
    pool._available_contexts.append(SimpleNamespace(close=AsyncMock()))
    pool._in_use_contexts["ctx"] = SimpleNamespace(close=AsyncMock())

    await pool.shutdown()
    assert pool.initialized is False

    # Second shutdown is a no-op
    await pool.shutdown()


@pytest.mark.asyncio
async def test_validate_gpu_acceleration():
    pool = BrowserContextPool()
    evaluate_mock = AsyncMock(return_value={"supported": True, "vendor": "nvidia", "renderer": "gpu"})
    page = SimpleNamespace(close=AsyncMock(), evaluate=evaluate_mock)
    context = SimpleNamespace(new_page=AsyncMock(return_value=page), close=AsyncMock())
    pool._browser = SimpleNamespace(new_context=AsyncMock(return_value=context))

    await pool._validate_gpu_acceleration()

    assert pool.gpu_enabled is True
    assert evaluate_mock.await_count == 1
