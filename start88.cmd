@echo off
cd /d "%~dp0"
if not exist data mkdir data
echo http://127.0.0.1:8080/
build\rest_server.exe
pause
