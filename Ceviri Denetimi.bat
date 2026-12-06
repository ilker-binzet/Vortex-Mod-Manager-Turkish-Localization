@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 tools\ceviri_arayuzu.py
) else (
  python tools\ceviri_arayuzu.py
)
if errorlevel 1 (
  echo.
  echo Arac baslatilamadi. Python 3 ve Tkinter gereklidir.
  pause
)
