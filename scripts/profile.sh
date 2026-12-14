#!/usr/bin/env bash
# No published ports, real devices, local .env or persistent state.
set -euo pipefail
image=$(docker build --quiet .)
docker image inspect "$image" --format 'Local image {{.Size}} bytes (uncompressed)'
container=$(docker run --detach --network none --read-only --cap-drop ALL \
    --tmpfs /tmp --tmpfs /app/logs:uid=1000,gid=1000 --tmpfs /app/data:uid=1000,gid=1000 \
    --env KASA_FAKE_DEVICES=1 "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT
docker exec -i "$container" python - <<'PY'
import gzip
import time
from http.client import HTTPConnection
from pathlib import Path
from statistics import median

assets = [p.read_bytes() for p in Path("web/build").rglob("*") if p.suffix in {".js", ".css"}]
print(f"All JS and CSS chunks: {sum(map(len, assets))} bytes, {sum(len(gzip.compress(a)) for a in assets)} gzip")
for _ in range(60):
    try:
        conn = HTTPConnection("127.0.0.1", 8080, timeout=3)
        conn.request("GET", "/api/ready")
        response = conn.getresponse()
        response.read()
        if response.status == 200:
            break
    except OSError:
        pass
    time.sleep(0.5)
else:
    raise TimeoutError("Fake service did not become ready")
for path in ("/api/health", "/api/status", "/api/devices"):
    samples = []
    for _ in range(51):
        start = time.perf_counter()
        conn.request("GET", path)
        response = conn.getresponse()
        response.read()
        assert response.status == 200, (path, response.status)
        samples.append((time.perf_counter() - start) * 1000)
    samples = sorted(samples[1:])
    print(f"{path} median {median(samples):.2f} ms, p95 {samples[47]:.2f} ms")
PY
