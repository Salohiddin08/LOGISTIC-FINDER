@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Logistic Finder PRO 5.0 - Source test
if exist ".build_venv\Scripts\python.exe" (
 ".build_venv\Scripts\python.exe" -u app\bootstrap.py
) else (
 py -3.13 -m pip install --disable-pip-version-check --timeout 20 --retries 1 -r app\requirements.txt
 if errorlevel 1 goto fail
 py -3.13 -u app\bootstrap.py
)
if errorlevel 1 goto fail
exit /b 0
:fail
echo Manba test xatosi. Yuqoridagi logni tekshiring.
pause
exit /b 1
