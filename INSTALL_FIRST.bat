@echo off
chcp 65001 > nul
echo ===============================================
echo  AI Safety Monitor - INSTALL
echo ===============================================
echo.
echo Dang kiem tra Python...
python --version
if errorlevel 1 (
    echo.
    echo Loi: May chua cai Python hoac Python chua duoc Add to PATH.
    echo Hay cai Python tu https://www.python.org/downloads/ va chon Add Python to PATH.
    pause
    exit /b
)
echo.
echo Dang nang cap pip...
python -m pip install --upgrade pip
echo.
echo Dang cai thu vien can thiet...
python -m pip install -r requirements.txt
python -m pip install --upgrade yt-dlp
echo.
echo Hoan tat cai dat. Neu khong co loi, hay bam RUN_APP.bat de chay phan mem.
pause
