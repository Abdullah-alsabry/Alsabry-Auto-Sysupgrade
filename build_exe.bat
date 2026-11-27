@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ================================================
echo   Alsabry Auto Sysupgrade - Windows EXE Builder
echo ================================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found.
    echo Install Python 3.12 or newer from https://www.python.org/downloads/windows/
    echo Make sure the Python Launcher is installed, then run this file again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto :error
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

python -m PyInstaller --noconfirm --clean --onefile --windowed --name "Alsabry_Auto_Sysupgrade" --collect-all requests Alsabry_Auto_Sysupgrade.py
if errorlevel 1 goto :error

echo.
echo [SUCCESS] EXE created at:
echo %CD%\dist\Alsabry_Auto_Sysupgrade.exe
echo.
explorer "%CD%\dist"
pause
exit /b 0

:error
echo.
echo [ERROR] Build failed. Check the messages above.
pause
exit /b 1
