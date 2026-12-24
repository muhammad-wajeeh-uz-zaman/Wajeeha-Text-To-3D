@echo off
title Wajeeha Text-to-3D - installer
cd /d "%~dp0"

echo.
echo  ==========================================================
echo    Wajeeha Text-to-3D  -  installer
echo  ==========================================================
echo.

set "PY313="
set "PYGUI="

rem ---- 1. look for Python 3.13 (needed by bpy and Sand3D) ----------------------------
py -3.13 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY313=py -3.13"
if defined PY313 goto :have313

python -c "import sys; raise SystemExit(0 if sys.version_info[:2]==(3,13) else 1)" >nul 2>&1
if not errorlevel 1 set "PY313=python"
if defined PY313 goto :have313

echo  Python 3.13 was not found in PATH or via the py launcher.
echo  If it is installed somewhere else, type the full path to python.exe
echo  or just press ENTER to skip.
set "CUSTOM="
set /p "CUSTOM=  Path to python.exe: "
if not defined CUSTOM goto :no313
set "CUSTOM=%CUSTOM:"=%"
if exist "%CUSTOM%\python.exe" set "CUSTOM=%CUSTOM%\python.exe"
"%CUSTOM%" -c "import sys; raise SystemExit(0 if sys.version_info[:2]==(3,13) else 1)" >nul 2>&1
if errorlevel 1 goto :no313
set PY313="%CUSTOM%"
goto :have313

:no313
python -c "import sys; raise SystemExit(0 if sys.version_info[:2]>=(3,9) else 1)" >nul 2>&1
if not errorlevel 1 set "PYGUI=python"
if not defined PYGUI goto :nopython
echo.
echo  [WARN] Python 3.13 not found. The app itself can run, but building 3D models
echo         needs Python 3.13. Get it from https://www.python.org/downloads/
echo         and tick "Add python.exe to PATH", then run install.bat again.
goto :venv

:nopython
echo.
echo  [ERROR] No usable Python found. Install Python 3.13 from
echo          https://www.python.org/downloads/  and tick "Add python.exe to PATH",
echo          then run this installer again.
echo.
pause
exit /b 1

:have313
set PYGUI=%PY313%
echo  [OK] Python 3.13 found: %PY313%

rem ---- 2. virtual environment for the app itself -------------------------------------
:venv
echo.
echo  [1/2] Installing the app requirements ...
if exist ".venv\Scripts\python.exe" goto :venvok
%PYGUI% -m venv .venv
if errorlevel 1 goto :fail
:venvok
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -c "import tkinter, customtkinter" >nul 2>&1
if errorlevel 1 goto :notk
echo  [OK] App requirements installed.

rem ---- 3. optional: the 3D runtime (bpy + Sand3D) ------------------------------------
echo.
if not defined PY313 goto :done
echo  [2/2] 3D runtime: Blender's bpy plus Sand3D, about 300-400 MB download.
echo        This is what actually turns the generated code into a 3D model.
choice /C YN /M "  Install the 3D runtime now"
if errorlevel 2 goto :done

set "RT=%APPDATA%\Wajeeha3D\runtime\venv"
if not exist "%APPDATA%\Wajeeha3D\runtime" mkdir "%APPDATA%\Wajeeha3D\runtime"
if exist "%RT%\Scripts\python.exe" goto :rtpip
%PY313% -m venv "%RT%"
if errorlevel 1 goto :rtfail
:rtpip
"%RT%\Scripts\python.exe" -m pip install --upgrade pip
"%RT%\Scripts\python.exe" -m pip install bpy==5.2.5 "sand3d @ https://github.com/Sandflow-ai/sand3d/archive/refs/tags/v1.7.0.zip"
if errorlevel 1 goto :rtfail
echo  [OK] 3D runtime installed.
goto :done

:rtfail
echo.
echo  [WARN] The 3D runtime could not be installed. You can retry from inside the app:
echo         Settings, then "Python and 3D runtime", then "Install / repair".

:done
echo.
echo  ==========================================================
echo    Done.  Start the app with  run.bat
echo    Build a standalone .exe with  build.bat
echo  ==========================================================
echo.
pause
exit /b 0

:notk
echo.
echo  ==========================================================
echo   [ERROR] This Python was installed WITHOUT tkinter (tcl/tk).
echo   The app's window toolkit needs it.
echo.
echo   Fix: Windows Settings, Apps, Python 3.13, Modify, Modify,
echo        tick "tcl/tk and IDLE", Next, Install.
echo        Then run install.bat again.
echo  ==========================================================
rmdir /s /q ".venv" >nul 2>&1
echo.
pause
exit /b 1

:fail
echo.
echo  [ERROR] Something went wrong - see the messages above.
echo.
pause
exit /b 1
