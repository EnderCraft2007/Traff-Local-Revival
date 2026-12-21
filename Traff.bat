@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Traff indito

rem ------------------------------------------------------------------
rem  Traff inditasa Ruffle-lel: elinditja a helyi szervert (ha meg nem
rem  fut), aztan sajat ablakban megnyitja a jatekot.
rem  A szerver egy kis, lekicsinyitett ablakban fut ("Traff szerver").
rem  Ha vegeztel, azt az ablakot is zard be.
rem ------------------------------------------------------------------

set "URL=http://127.0.0.1:8000/ruffle.html"

rem Fut mar a szerver?
curl -s -o nul --max-time 2 http://127.0.0.1:8000/tuning/jel/poll
if %errorlevel%==0 (
    echo A Traff szerver mar fut.
) else (
    echo Traff szerver indul...
    start "Traff szerver" /min cmd /k python traff_server.py
    rem varunk, amig valaszol (legfeljebb kb. 20 mp)
    for /l %%i in (1,1,40) do (
        curl -s -o nul --max-time 1 http://127.0.0.1:8000/tuning/jel/poll && goto :fut
        ping -n 1 -w 500 127.0.0.1 >nul
    )
    echo.
    echo HIBA: a szerver nem indult el. Nezd meg a "Traff szerver" ablakot.
    pause
    exit /b 1
)
:fut

rem Sajat ablak, kulon profillal (igy a hang is azonnal megy)
set "PROFIL=%LOCALAPPDATA%\TraffRuffle"
set "OPCIOK=--app=%URL% --user-data-dir="%PROFIL%" --window-size=1000,620 --autoplay-policy=no-user-gesture-required --no-first-run"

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

rem Ha egyik sincs: az alapertelmezett bongeszo
start "" "%URL%"

:vege
echo A jatek megnyilt. Ezt az ablakot bezarhatod.
timeout /t 3 >nul
