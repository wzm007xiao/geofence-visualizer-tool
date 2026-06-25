@echo off
setlocal
title Geofence Visualizer
cd /d "%~dp0"

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3"

if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
  echo Python was not found.
  echo Please install Python 3.9 or later:
  echo https://www.python.org/downloads/
  echo When installing, select "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

echo Python command: %PYTHON_CMD%
call %PYTHON_CMD% start-geofence-visualizer.py
set "EXIT_CODE=%errorlevel%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo Tool failed to start. Exit code: %EXIT_CODE%
) else (
  echo Tool stopped.
)
echo Keep this window open to view logs.
pause
