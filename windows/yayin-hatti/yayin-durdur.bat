@echo off
chcp 65001 >nul
schtasks /Delete /TN "Melodex Yayin Hatti" /F
echo.
echo Zamanlanmis kontrol kapatildi. Elle yayinlamak icin yayinla.bat kullanilabilir.
echo Tekrar acmak icin kur-yayin-hatti.bat calistirilir.
pause
