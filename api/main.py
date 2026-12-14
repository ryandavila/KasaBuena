import asyncio
from contextlib import asynccontextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException

from .alerts import (
    alert_center,
    alert_evaluator,
    alert_thresholds,
    run_alert_evaluator,
)
from .config import get_settings
from .energy_history import history, run_recorder
from .events import broadcaster
from .events import router as events_router
from .group_store import groups
from .kasa_service import registry
from .logging_config import get_logger, setup_logging
from .request_logging import (
    RequestIDMiddleware,
    correlated_http_error,
    correlated_validation_error,
)
from .routers import (
    alerts_router,
    backup_router,
    devices_router,
    diagnostics_router,
    energy_router,
    groups_router,
    scenes_router,
    schedules_router,
    vacation_router,
)
from .routers.backup import recover_restore
from .schedule_store import schedules
from .scheduler import run_scheduler
from .vacation import engine as vacation_engine
from .workers import Worker

logger = get_logger(__name__)

try:
    __version__ = version("kasabuena")
except PackageNotFoundError:  # not installed (e.g. running from a bare checkout)
    __version__ = "0.0.0"

# Built SvelteKit SPA. Present in production images; absent in dev (Vite serves it).
WEB_BUILD_DIR = Path(__file__).resolve().parent.parent / "web" / "build"


async def _discover() -> None:
    await registry.run_startup_discovery()
    if registry.startup_error:
        # The registry reports failure through readiness instead of raising.
        raise RuntimeError(registry.startup_error)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.kasa_log_level, settings.kasa_log_format)
    logger.info("Starting KasaBuena API")
    recover_restore()
    workers: list[Worker] = []
    if settings.kasa_fake_devices:
        # Keep real automation and discovery off the fake-device test server.
        from .testing.fake_devices import seed_registry

        logger.warning("KASA_FAKE_DEVICES set; serving in-process fake devices")
        seed_registry(registry)
        registry.startup_complete = True
        registry.startup_error = None
    else:
        # Set before siblings start so alerts never seed an empty registry.
        registry.discovering = True
        workers.extend(
            [
                Worker("discovery", _discover, once=True),
                Worker(
                    "scheduler",
                    lambda: run_scheduler(
                        schedules,
                        registry,
                        groups,
                        broadcaster,
                        location=settings.location,
                    ),
                ),
                Worker("vacation", vacation_engine.run),
            ]
        )

    workers.extend(
        [
            Worker(
                "energy_recorder",
                lambda: run_recorder(
                    registry, history, settings.kasa_energy_sample_interval
                ),
            ),
            Worker(
                "alerts",
                lambda: run_alert_evaluator(
                    registry,
                    alert_evaluator,
                    alert_center,
                    alert_thresholds,
                    interval=settings.kasa_alert_interval,
                    history=history,
                    webhook_url=settings.kasa_alert_webhook_url,
                ),
            ),
        ]
    )
    app.state.workers = workers
    tasks = [asyncio.create_task(worker.run(), name=worker.name) for worker in workers]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        registry.startup_complete = False
        await registry.aclose()


def _mount_spa(app: FastAPI) -> None:
    """Serve the SvelteKit build, falling back to index.html for client routes."""
    index = WEB_BUILD_DIR / "index.html"

    @app.get("/{path:path}")
    async def spa(path: str) -> FileResponse:
        candidate = (WEB_BUILD_DIR / path).resolve()
        if candidate.is_file() and WEB_BUILD_DIR in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)


def create_app() -> FastAPI:
    app = FastAPI(title="KasaBuena API", version=__version__, lifespan=lifespan)

    # Allow the Vite dev server origin so the frontend can run standalone in dev.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_exception_handler(HTTPException, correlated_http_error)
    app.add_exception_handler(RequestValidationError, correlated_validation_error)

    app.include_router(devices_router)
    app.include_router(diagnostics_router)
    app.include_router(energy_router)
    app.include_router(groups_router)
    app.include_router(scenes_router)
    app.include_router(schedules_router)
    app.include_router(alerts_router)
    app.include_router(backup_router)
    app.include_router(vacation_router)
    app.include_router(events_router)

    if WEB_BUILD_DIR.is_dir():
        _mount_spa(app)
    else:
        logger.warning(f"Frontend build not found at {WEB_BUILD_DIR}; serving API only")

    return app


app = create_app()


def run() -> None:
    import uvicorn

    settings = get_settings()
    setup_logging(settings.kasa_log_level, settings.kasa_log_format)
    logger.info(f"Running on {settings.kasa_host}:{settings.kasa_port}")
    uvicorn.run(app, host=settings.kasa_host, port=settings.kasa_port, log_config=None)


if __name__ == "__main__":
    run()
