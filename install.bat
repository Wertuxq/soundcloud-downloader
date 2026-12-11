@echo off
title SoundCloud Downloader Setup
cd /d "%~dp0"
py -3.15 -m pip install --upgrade yt-dlp
if errorlevel 1 (
    echo.
    echo Installation failed. Check Python 3.15 and your internet connection.
    pause
    exit /b 1
)
echo.
echo Setup complete. Run start.bat.
pause
