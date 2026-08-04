@echo off
title Orta Assistant
cd /d "%~dp0"

echo ============================================
echo   Orta Assistant - starting...
echo ============================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python nahi mila. Pehle Python install karo:
    echo https://www.python.org/downloads/
    echo Install karte waqt "Add python.exe to PATH" zaroor tick karna.
    echo.
    pause
    exit /b 1
)

if not exist ".deps_installed" (
    echo Pehli baar chal raha hai - zaroori packages install ho rahe hain...
    echo Ismein 2-5 minute lag sakte hain, please wait...
    echo.
    python -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo.
        echo [ERROR] Packages install nahi ho paye. Upar wala error message dekho.
        pause
        exit /b 1
    )
    echo installed> ".deps_installed"
)

echo.
echo Orta server shuru ho raha hai... browser khud khul jayega.
echo Yeh black window band MAT karna - jab tak yeh khuli hai, Orta chalta rahega.
echo Band karne ke liye is window mein Ctrl+C dabao, ya seedha window close karo.
echo.

python orta_server.py

pause
