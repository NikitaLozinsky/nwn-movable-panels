@echo off
powershell.exe -NoProfile -File "%~dp0autostart.ps1" Enable
if errorlevel 1 pause
