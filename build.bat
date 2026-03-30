@echo off
REM ============================================================
REM  NYC Showroom — Build .exe with PyInstaller
REM  Run this from the nyc_showroom_app\ folder
REM  Requires: Python 3.11+, pip install -r requirements.txt
REM ============================================================

echo.
echo  Building NYC Showroom .exe...
echo.

REM Make sure .env exists
IF NOT EXIST .env (
    echo  ERROR: .env file not found.
    echo  Copy .env.example to .env and fill in your DATABASE_URL.
    pause
    exit /b 1
)

REM Run PyInstaller
pyinstaller ^
    --name "NYC_Showroom_Tracker" ^
    --onefile ^
    --windowed ^
    --add-data ".env;." ^
    --add-data "database/schema.sql;database" ^
    --hidden-import customtkinter ^
    --hidden-import psycopg2 ^
    --hidden-import bcrypt ^
    --hidden-import dotenv ^
    --collect-all customtkinter ^
    main.py

echo.
echo  ============================================================
echo  Done!  Your .exe is at:  dist\NYC_Showroom_Tracker.exe
echo  ============================================================
echo.
echo  IMPORTANT: Copy your .env file next to the .exe before
echo  distributing to other machines.
echo.
pause
