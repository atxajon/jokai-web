@echo off
cd /d "%~dp0"
echo Jokai web -^> http://localhost:8000  (Ctrl+C para parar)
python serve.py
pause
