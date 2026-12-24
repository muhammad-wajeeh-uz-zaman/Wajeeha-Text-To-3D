@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto :check
echo.
echo  Please run install.bat first.
echo.
pause
exit /b 1

:check
".venv\Scripts\python.exe" -c "import tkinter, customtkinter, PIL, requests" 2>"%TEMP%\wajeeha_check.txt"
if not errorlevel 1 goto :go
echo.
echo  Wajeeha cannot start - a required module is missing:
echo.
type "%TEMP%\wajeeha_check.txt"
echo.
echo  If it says "No module named tkinter": your Python was installed without tcl/tk.
echo  Windows Settings, Apps, Python 3.13, Modify, Modify, tick "tcl/tk and IDLE",
echo  then delete the .venv folder here and run install.bat again.
echo  For any other missing module just run install.bat again.
echo.
pause
exit /b 1

:go
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b 0
