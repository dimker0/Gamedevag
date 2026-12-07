@echo off
rem Запуск game-agent на Windows: двойной клик или start.bat --cli
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python не найден. Установите его с python.org и отметьте "Add python.exe to PATH".
  pause
  exit /b 1
)
python start.py %*
if errorlevel 1 pause
