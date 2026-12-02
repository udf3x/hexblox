@echo off
rem HexBlox one-time setup: folders, config files, Node builds. Safe to re-run.
cd /d "%~dp0"
setlocal

echo [1/4] Creating storage folders...
for %%D in (api\storage api\storage\asset api\storage\economy-chat api\public\images\thumbnails api\public\images\groups) do (
    if not exist "%%D" mkdir "%%D"
)

echo [2/4] Copying example configs (existing files are kept)...
if not exist "Roblox\Roblox.Website\appsettings.json"  copy "Roblox\Roblox.Website\appsettings.example.json"  "Roblox\Roblox.Website\appsettings.json"  >nul
if not exist "Roblox\Roblox.Website\game-servers.json" copy "Roblox\Roblox.Website\game-servers.example.json" "Roblox\Roblox.Website\game-servers.json" >nul
if not exist "renderer\config.json"                    copy "renderer\config.example.json"                    "renderer\config.json"                    >nul
if not exist "2016-roblox-main\config.json"            copy "2016-roblox-main\config.example.json"            "2016-roblox-main\config.json"            >nul

echo [3/4] Building renderer...
pushd renderer
call npm install || goto :fail
call npm run build || goto :fail
popd

echo [4/4] Building frontend...
pushd 2016-roblox-main
call npm install || goto :fail
call npm run build || goto :fail
popd

echo.
echo Done. Now:
echo   - Fill in every CHANGE_ME value in Roblox\Roblox.Website\appsettings.json and renderer\config.json
echo     (the website refuses to start while any secret is missing or a placeholder).
echo   - Create the Postgres database and load api\sql\schema.sql
echo   - Run tools\set_domain.py for your domain (see SETUP-HEXBLOX.md)
echo   - Then start everything with runall.bat
exit /b 0

:fail
echo Setup failed, see the error above.
exit /b 1
