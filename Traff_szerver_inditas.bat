@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Traff szerver indul... A jatek cime: http://127.0.0.1:8000/index.html
python traff_server.py
pause
