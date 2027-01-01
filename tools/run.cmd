@echo off
setlocal EnableDelayedExpansion
set "ROOT=%~dp0..\"
set "VENV=%ROOT%.venv\Scripts\python.exe"

if exist "%VENV%" goto packages
call :find_python
if defined FOUND goto create

echo Python 3.10 or newer (64-bit) was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
echo Then run this file again.
goto failed

:create
echo First run: preparing a private Python environment...
!FOUND! -m venv "%ROOT%.venv"
if errorlevel 1 goto failed

:packages
"%VENV%" -c "import numpy, scipy, PIL, deflate, zopfli.zlib" >nul 2>nul
if not errorlevel 1 goto ask
echo Downloading the required Python packages...
"%VENV%" -m pip install --disable-pip-version-check --quiet -r "%ROOT%requirements.txt"
if errorlevel 1 (
    echo The packages could not be installed. Check your internet connection and try again.
    goto failed
)

:ask
echo.
echo Paste the folder that contains packs.rpf and press Enter.
set "GAME="
set /p "GAME=Game folder: "
if defined GAME set GAME=!GAME:"=!
echo.
"%VENV%" "%ROOT%install.py" %1 --game "!GAME!"
echo.
pause
exit /b

:failed
echo.
pause
exit /b 1

:find_python
set "FOUND="
set "CHECK=import struct, sys; assert sys.version_info >= (3, 10) and struct.calcsize('P') == 8"
py -3 -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
    set "FOUND=py -3"
    exit /b
)
python -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
    set "FOUND=python"
    exit /b
)
for %%V in (314 313 312 311 310) do (
    for %%D in ("%LOCALAPPDATA%\Programs\Python\Python%%V" "%ProgramFiles%\Python%%V") do (
        if not defined FOUND if exist "%%~D\python.exe" set FOUND="%%~D\python.exe"
    )
)
exit /b
