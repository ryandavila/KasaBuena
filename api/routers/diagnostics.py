"""In-memory diagnostics and opt-in client error reporting."""

from importlib.metadata import PackageNotFoundError, version

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from ..config import get_settings
from ..kasa_service import registry
from ..logging_config import get_logger, request_id
from ..run_history import run_history
from ..schedule_store import schedules
from ..schemas import ClientErrorReport, Diagnostics

router = APIRouter(prefix="/api")


def package_version(package: str) -> str:
    try:
        return version(package)
    except PackageNotFoundError:
        return "unknown"


@router.get("/ready")
async def ready():
    if registry.ready:
        return {"status": "ready"}
    return JSONResponse(
        {"status": "not_ready", "request_id": request_id.get()},
        status_code=503,
    )


@router.get("/diagnostics", response_model=Diagnostics)
async def diagnostics(request: Request) -> Diagnostics:
    workers = getattr(request.app.state, "workers", [])
    states = {worker.name: worker.state for worker in workers}
    retries = {worker.name: worker.retries for worker in workers if worker.retries}
    warnings = []
    rules = schedules.list_rules()
    if registry.startup_error and states.get("discovery") != "retrying":
        warnings.append(
            f"Startup discovery failed ({registry.startup_error}). Restart to retry initialization."
        )
    if get_settings().location is None and any(
        rule.get("enabled") and rule.get("kind") in ("sunrise", "sunset")
        for rule in rules
    ):
        warnings.append(
            "Sunrise/sunset schedules cannot run until a location is configured."
        )
    warnings.extend(
        f"Background task {name} {state}."
        for name, state in states.items()
        if state in ("failed", "cancelled", "retrying")
    )
    for rule in rules:
        result = (rule.get("last_fired") or {}).get("result", "")
        if result == "missed":
            warnings.append(f"Schedule {rule.get('id')} missed its scheduled time.")
        elif result.startswith(("error", "partial")):
            warnings.append(
                f"Schedule {rule.get('id')} last run failed or only partly completed."
            )
    return Diagnostics(
        app_version=package_version("kasabuena"),
        python_kasa_version=package_version("python-kasa"),
        ready=registry.ready,
        startup_error=registry.startup_error,
        discovering=registry.discovering,
        last_scan_at=registry.last_scan_at,
        last_scan=registry.last_scan if registry.last_scan_at else None,
        devices=list(registry.device_health.values()),
        unreadable_hosts=sorted(registry._unreadable_hosts),
        unsupported_hosts=sorted(
            h.host
            for h in registry.device_health.values()
            if h.error_class == "UnsupportedDeviceError" and h.consecutive_failures
        ),
        cloud_fallback_enabled=registry._cloud_client is not None,
        cloud_device_count=len(registry._cloud_devices),
        background_tasks=states,
        worker_retries=retries,
        recent_runs=run_history.all(),
        warnings=warnings,
    )


@router.post("/client-errors", status_code=204)
async def client_errors(report: ClientErrorReport):
    if not get_settings().kasa_client_errors:
        raise HTTPException(404, "Client error reporting is disabled.")
    # No stack, URL, request body or browser state is collected.
    message = report.message.replace("\n", "\\n").replace("\r", "\\r")
    get_logger(__name__).warning(
        "Client %s: %s original_request_id=%s", report.kind, message, report.request_id
    )
