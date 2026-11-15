@echo off
chcp 65001 >nul
title Melodex yayin hatti
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0baslat.ps1" %*
echo.
if exist "%~dp0DURUM.txt" (
  echo Son durum:
  type "%~dp0DURUM.txt"
  echo.
)
pause
