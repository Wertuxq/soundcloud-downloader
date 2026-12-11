@echo off
title SoundCloud Downloader
cd /d "%~dp0"
py -3.15 soundcloud_downloader.py
if errorlevel 1 (
    echo.
    echo The application exited with an error.
    pause
)
