@echo off
setlocal
title Track C - Stop Docker project
pushd "%~dp0"
if errorlevel 1 goto folder_error

where docker >nul 2>&1
if errorlevel 1 goto no_docker
docker compose version >nul 2>&1
if errorlevel 1 goto no_compose
docker info >nul 2>&1
if errorlevel 1 goto no_engine

echo Stopping Track C containers and its Compose network...
docker compose down --timeout 10
if errorlevel 1 goto stop_error
echo.
echo Track C stopped. You can close this window.
popd
if not defined TRACKC_NONINTERACTIVE pause
exit /b 0

:no_docker
echo ERROR: Docker was not found.
goto failed
:no_compose
echo ERROR: Docker Compose is missing.
goto failed
:no_engine
echo ERROR: Docker Engine is not ready. Start Docker Desktop and try again.
goto failed
:stop_error
echo ERROR: Could not stop Track C. Check the messages above.
goto failed
:failed
popd
if not defined TRACKC_NONINTERACTIVE pause
exit /b 1
:folder_error
echo ERROR: Cannot open the project folder.
if not defined TRACKC_NONINTERACTIVE pause
exit /b 1
