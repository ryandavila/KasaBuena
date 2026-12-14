#!/usr/bin/env bash
set -euo pipefail

options=(--scanners vuln --severity "HIGH,CRITICAL" --ignore-unfixed --exit-code 1)
status=0
trivy fs "${options[@]}" --include-dev-deps . || status=1
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
for platform in linux/amd64 linux/arm64; do
    echo "Scanning $platform"
    docker image save --platform "$platform" -o "$archive" kasabuena:smoke
    trivy image "${options[@]}" --input "$archive" || status=1
done
exit "$status"
