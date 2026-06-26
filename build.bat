@echo off
setlocal

cd /d "%~dp0"

echo Installing build dependencies...
python -m pip install --upgrade pip pyinstaller PyQt5

echo.
echo Building desktop pet...
python -m PyInstaller build.spec --noconfirm --clean

if errorlevel 1 (
    echo Build failed.
    exit /b 1
)

echo.
echo Done: dist\乘黄桌面宠物.exe
endlocal
