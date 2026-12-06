@echo off
cd /d "%~dp0"
py -3 -m pip install --upgrade pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name "Aqu Store" aqu_store.py
copy /Y aqu_store_config.json "dist\aqu_store_config.json"
copy /Y README.txt "dist\README.txt"
echo.
echo Build finished. See the dist folder.
pause
