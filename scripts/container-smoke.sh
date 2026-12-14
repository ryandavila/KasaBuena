#!/usr/bin/env bash
# Build the production Dockerfile and test its default startup command.
set -euo pipefail
image=$(docker build --quiet .)
container=$(docker run --detach --network none --env KASA_FAKE_DEVICES=1 \
    --env KASA_TIMEZONE=America/New_York "$image")
cleanup() {
    if (( $? != 0 )); then docker logs "$container" >&2 || true; fi
    docker rm --force "$container" >/dev/null
}
trap cleanup EXIT

# Loopback inside the container avoids host port conflicts and LAN traffic.
docker exec -i "$container" python - <<'PY'
import json
import re
import time
from urllib.request import urlopen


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
