@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
title Traff indito

rem A Traff jatekot inditja helyi szerveren keresztul.
set "URL=http://127.0.0.1:8000/ruffle.html"

curl -s -o nul --max-time 2 http://127.0.0.1:8000/tuning/jel/poll
if !errorlevel! EQU 0 (
    echo A Traff szerver mar fut.
) else (
    echo A Traff szerver indul...
    start "Traff szerver" /min cmd /k "cd /d ""%~dp0"" && python traff_server.py"

    for /L %%I in (1,1,40) do (
        curl -s -o nul --max-time 1 http://127.0.0.1:8000/tuning/jel/poll
        if !errorlevel! EQU 0 goto :fut
        ping -n 1 -w 500 127.0.0.1 >nul
    )

    echo.
    echo HIBA: a szerver nem indult el. Nezd meg a "Traff szerver" ablakot.
    pause
    exit /b 1
)

:fut
set "PROFIL=%LOCALAPPDATA%\TraffRuffle"
set "OPCIOK=--app=%URL% --user-data-dir=""%PROFIL%"" --window-size=1000,620 --autoplay-policy=no-user-gesture-required --no-first-run"

set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (
    start "" "%CHROME%" %OPCIOK%
    goto :vege
)

set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%EDGE%" (
    start "" "%EDGE%" %OPCIOK%
    goto :vege
)

start "" "%URL%"

:vege
echo A jatek megnyilt. Ez az ablak bezarhato.
ping -n 3 127.0.0.1 >nul
endlocal
