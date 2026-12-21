@echo off
powershell.exe -NoProfile -File "%~dp0autostart.ps1" Disable
if errorlevel 1 pause
