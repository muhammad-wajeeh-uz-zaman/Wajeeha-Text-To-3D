@echo off
title Wajeeha Text-to-3D - build exe
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto :ok
echo.
echo  Please run install.bat first.
echo.
pause
exit /b 1

:ok
".venv\Scripts\python.exe" -c "import tkinter, customtkinter" >nul 2>&1
if errorlevel 1 goto :notk

echo.
echo  Installing / updating PyInstaller ...
".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller
if errorlevel 1 goto :fail

set "MODE=--onedir"
if /I "%~1"=="onefile" set "MODE=--onefile"

echo.
echo  Building Wajeeha3D.exe  [%MODE%] ...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed %MODE% ^
    --name Wajeeha3D ^
    --icon "assets\icon.ico" ^
    --collect-all customtkinter ^
    --hidden-import PIL._tkinter_finder ^
    --add-data "assets;assets" ^
    --add-data "wajeeha\runner.py;wajeeha" ^
    main.py
if errorlevel 1 goto :fail

if /I "%~1"=="onefile" goto :onefile
copy /Y README.md "dist\Wajeeha3D\README.md" >nul
set "OUT=dist\Wajeeha3D\Wajeeha3D.exe"
goto :finished

:onefile
copy /Y README.md "dist\README.md" >nul
set "OUT=dist\Wajeeha3D.exe"

:finished
echo.
echo  ==========================================================
echo    Build finished:  %OUT%
echo.
echo    The exe still needs Python 3.13 installed on the PC to build
echo    3D models. The app detects it automatically (PATH, py launcher,
echo    standard folders) or you can set a custom path in Settings, and
echo    it can install bpy and Sand3D for you.
echo  ==========================================================
echo.
pause
exit /b 0

:notk
echo.
echo  [ERROR] tkinter is missing in .venv - the exe would crash on start.
echo  Your Python was installed without tcl/tk. Windows Settings, Apps, Python 3.13,
echo  Modify, Modify, tick "tcl/tk and IDLE", then delete the .venv folder and run
echo  install.bat and build.bat again.
echo.
pause
exit /b 1

:fail
echo.
echo  [ERROR] Build failed - see the messages above.
echo.
pause
exit /b 1
