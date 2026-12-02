#!/bin/sh
# macOS / Linux: run with sh, or directly after chmod +x.
set -eu
SCRIPT_DIR=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
cd "$SCRIPT_DIR"

if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: Docker was not found. Install Docker Desktop (Mac) or Docker Engine (Linux)." >&2
    exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
    echo "ERROR: Docker Compose is missing. Install Docker Desktop or the Compose plugin." >&2
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker Engine is not ready. Start Docker Desktop or Docker Engine and try again." >&2
    exit 1
fi

echo "Stopping Track C containers and its Compose network..."
docker compose down --timeout 10
echo "Track C stopped."
