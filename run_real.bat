@echo off
setlocal
title Track C - Docker REAL
pushd "%~dp0"
if errorlevel 1 goto folder_error

where docker >nul 2>&1
if errorlevel 1 goto no_docker
docker compose version >nul 2>&1
if errorlevel 1 goto no_compose
docker info >nul 2>&1
if errorlevel 1 goto no_engine

echo Starting Track C in REAL mode...
docker compose -f compose.yaml -f compose.real.yaml up --build -d --wait --wait-timeout 120
if errorlevel 1 goto start_error

set "TRACKC_PORT=8090"
for /f "tokens=2 delims=:" %%P in ('docker compose -f compose.yaml -f compose.real.yaml port proxy 8090') do set "TRACKC_PORT=%%P"
echo.
echo Dashboard: http://localhost:%TRACKC_PORT%
echo Use stop_docker.bat to stop this project's container.
if not defined TRACKC_NO_BROWSER start "" "http://localhost:%TRACKC_PORT%"
popd
if not defined TRACKC_NONINTERACTIVE pause
exit /b 0

:no_docker
echo ERROR: Docker was not found. Install and start Docker Desktop first.
goto failed
:no_compose
echo ERROR: Docker Compose is missing. Install Docker Desktop with Compose.
goto failed
:no_engine
echo ERROR: Docker Engine is not ready. Start Docker Desktop and try again.
goto failed
:start_error
echo ERROR: Startup failed. Check the messages above and whether the web port is busy.
docker compose -f compose.yaml -f compose.real.yaml logs --tail 30 proxy
goto failed
:failed
popd
if not defined TRACKC_NONINTERACTIVE pause
exit /b 1
:folder_error
echo ERROR: Cannot open the project folder.
if not defined TRACKC_NONINTERACTIVE pause
exit /b 1
