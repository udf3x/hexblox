@echo off
rem HexBlox: start every service on this machine. Run setup.bat once first.
rem All services listen on localhost only; see SETUP-HEXBLOX.md before exposing anything.
cd /d "%~dp0"

taskkill /f /im RCCService.exe >nul 2>&1

start "redis" /b redis-server.exe redis.conf
start "frontend" /b cmd /c "cd /d 2016-roblox-main && call run.bat"
start "rcc" /b cmd /c "cd /d RCCService && call run.bat"
timeout /t 2 >nul
start "renderer" /b cmd /c "cd /d renderer && call run.bat"
start "asset-validation" /b cmd /c "cd /d AssetValidationServiceV2 && call run.bat"
start "website" cmd /c "cd /d Roblox\Roblox.Website && call run.bat"
