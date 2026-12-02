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

echo "Starting Track C in REAL mode..."
if ! docker compose -f compose.yaml -f compose.real.yaml up --build -d --wait --wait-timeout 120; then
    echo "ERROR: Startup failed. Check the messages above and whether the web port is busy." >&2
    docker compose -f compose.yaml -f compose.real.yaml logs --tail 30 proxy >&2 || true
    exit 1
fi

TRACKC_ADDRESS=$(docker compose -f compose.yaml -f compose.real.yaml port proxy 8090)
TRACKC_PORT=${TRACKC_ADDRESS##*:}
TRACKC_URL="http://localhost:$TRACKC_PORT"
printf '\nDashboard: %s\n' "$TRACKC_URL"
echo "Use sh stop_docker.sh to stop this project's container."
if [ -z "${TRACKC_NO_BROWSER:-}" ]; then
    case "$(uname -s)" in
        Darwin) open "$TRACKC_URL" || echo "Open $TRACKC_URL in your browser." ;;
        Linux)
            if command -v xdg-open >/dev/null 2>&1; then
                xdg-open "$TRACKC_URL" >/dev/null 2>&1 &
            fi
            ;;
    esac
fi
