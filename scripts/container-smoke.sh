#!/usr/bin/env bash
# Test an existing image and platform, or build the native image by default.
set -euo pipefail
image=${1:-$(docker build --quiet .)}
platform=${2:-}
args=()
if [[ "${LEGACY_BENCHMARK:-0}" != 1 ]]; then
    args+=(--read-only --cap-drop ALL --security-opt no-new-privileges
           --tmpfs /tmp:mode=1777 --tmpfs "/app/logs:uid=1000,gid=1000"
           --tmpfs "/app/data:uid=1000,gid=1000")
fi
if [[ -n "$platform" ]]; then
    args+=(--platform "$platform" --pull never)
fi
container=$(docker run "${args[@]}" --detach --network none --env KASA_FAKE_DEVICES=1 \
    --env KASA_TIMEZONE=America/New_York "$image")
cleanup() {
    if (( $? != 0 )); then docker logs "$container" >&2 || true; fi
    docker rm --force "$container" >/dev/null
}
trap cleanup EXIT
if [[ "${LEGACY_BENCHMARK:-0}" != 1 ]]; then
    docker exec "$container" python -c 'import os; assert os.geteuid() != 0 and os.access("/app/data", os.W_OK)'
fi

# Loopback inside the container avoids host port conflicts and LAN traffic.
docker exec -i "$container" python - "$platform" <<'PY'
import json
import platform
import re
import sys
import time
from urllib.request import urlopen


if sys.argv[1]:
    expected = {"linux/amd64": "x86_64", "linux/arm64": "aarch64"}[sys.argv[1]]
    assert platform.machine() == expected, (platform.machine(), expected)
    print(f"Running smoke test on {platform.machine()}")


def fetch(path, content_type):
    with urlopen("http://127.0.0.1:8080" + path, timeout=3) as response:
        assert response.status == 200
        assert content_type in response.headers["Content-Type"], path
        return response.read()


def api(path):
    return json.loads(fetch("/api/" + path, "application/json"))


deadline = time.monotonic() + 45
while True:
    try:
        if api("ready")["status"] == "ready":
            break
    except OSError:
        pass
    if time.monotonic() >= deadline:
        raise TimeoutError("Container failed readiness")
    time.sleep(0.5)

assert api("health")["status"] == "ok"
assert api("config")["timezone"] == "America/New_York"
assert api("status")["device_count"] > 0
assert api("diagnostics")["background_tasks"]["energy_recorder"] == "running"
html = fetch("/", "text/html").decode()
entry = re.search(r"/_app/immutable/entry/start\.[\w-]+\.js", html)
assert entry, "Missing SvelteKit entry point"
assert fetch(entry[0], "javascript")
print("Production container passed readiness, API and frontend checks")
PY
