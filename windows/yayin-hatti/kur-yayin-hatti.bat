@echo off
chcp 65001 >nul
title Melodex yayin hatti kurulumu
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kur-yayin-hatti.ps1"
echo.
pause
