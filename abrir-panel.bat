@echo off
rem Abre el panel local de YouTube Automation Studio en el navegador (solo accesible desde este PC).
cd /d "%~dp0"
".venv\Scripts\python.exe" dashboard\server.py
pause
