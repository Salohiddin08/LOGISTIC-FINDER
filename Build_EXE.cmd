@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Logistic Finder PRO 5.0 - Windows EXE Build
cd /d "%~dp0"
echo === Logistic Finder PRO 5.0 ===
echo Build talab qilinadigan yagona Windows kompyuter.
set "PYEXE="
for %%V in (3.13 3.12 3.14 3.11) do if not defined PYEXE (
  for /f "delims=" %%P in ('py -%%V -c "import sys,tkinter,struct; assert struct.calcsize('p') == 8; print(sys.executable)" 2^>nul') do if not defined PYEXE set "PYEXE=%%P"
)
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE for /f "delims=" %%P in ('python -c "import sys,tkinter,struct; assert sys.version_info[:2] in ((3,11),(3,12),(3,13),(3,14)) and struct.calcsize('p') == 8; print(sys.executable)" 2^>nul') do set "PYEXE=%%P"
if not defined PYEXE (
  echo Windows 64-bit Python 3.13 kerak. Faqat build kompyuterida o'rnating.
  echo https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
echo Python: %PYEXE%
if not exist ".build_venv\Scripts\python.exe" (
  "%PYEXE%" -m venv ".build_venv"
  if errorlevel 1 goto fail
)
set "PY=%~dp0.build_venv\Scripts\python.exe"
echo [1/7] Kutubxonalar...
"%PY%" -c "import json; from urllib.parse import urlsplit; u=urlsplit(json.load(open('app/license_endpoint.json',encoding='utf-8-sig'))['url']); assert u.scheme=='https' and u.hostname and not u.username and not u.password and not u.query and not u.fragment"
if errorlevel 1 (
  echo app\license_endpoint.json ichiga HTTPS obuna server URL manzilini yozing.
  goto fail
)
"%PY%" -c "import telethon,PyInstaller; from packaging.specifiers import SpecifierSet; from importlib.metadata import version; assert version('Telethon') in SpecifierSet('>=1.40,<2') and version('PyInstaller') in SpecifierSet('>=6.16,<7')" >nul 2>&1
if errorlevel 1 goto install_deps
"%PY%" -m pip check >nul 2>&1
if errorlevel 1 goto install_deps
echo Mavjud kutubxonalar mos. Yuklash shart emas.
goto deps_ok
:install_deps
"%PY%" -m pip install --disable-pip-version-check --prefer-binary --timeout 90 --retries 3 -r requirements-build.txt
if errorlevel 1 goto fail
:deps_ok
echo [2/7] Parser testlari...
"%PY%" app\tests.py
if errorlevel 1 goto fail
echo [3/7] ATI tests...
"%PY%" app\tests_ati.py
if errorlevel 1 goto fail
echo [4/7] Startup testlari...
"%PY%" app\tests_startup.py
if errorlevel 1 goto fail
echo [5/7] Obuna testlari...
"%PY%" -m server.tests_subscriptions
if errorlevel 1 goto fail
echo [6/7] Bitta mustaqil Windows EXE yig'ilmoqda...
"%PY%" -m PyInstaller --noconfirm --clean --onefile --noconsole --noupx --name Logistic_Finder_PRO_5_0 --add-data "app\ui.html;." --add-data "app\license_endpoint.json;." --collect-submodules telethon --collect-data telethon --hidden-import login_window --hidden-import app app\bootstrap.py
if errorlevel 1 goto fail
if not exist "dist\Logistic_Finder_PRO_5_0.exe" goto fail
echo [7/7] Haqiqiy yig'ilgan EXE self-test...
start "" /wait "dist\Logistic_Finder_PRO_5_0.exe" --self-test
if errorlevel 1 goto fail
echo.
echo TAYYOR: %~dp0dist\Logistic_Finder_PRO_5_0.exe
echo Faqat shu EXE faylni qolgan kompyuterlarga nusxalang.
echo Avval toza Windows kompyuterda sinab ko'ring.
pause
exit /b 0
:fail
echo Build muvaffaqiyatsiz. Yuqoridagi xatoni tekshiring.
pause
exit /b 1
