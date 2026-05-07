@echo off
echo Installing dependencies...
python -m pip install pyinstaller pystray Pillow

echo.
echo Building ZenSort EXE...
:: --noconfirm: Overwrite output directory without asking
:: --onefile: Create a single executable file
:: --windowed: Run without a console window (useful for GUI/Web Apps)
:: --add-data: Bundle the templates and static files required by Flask
:: --hidden-import: Ensure pystray backend is included for system tray icon
python -m PyInstaller --noconfirm --name "ZenSort" --onefile --windowed --add-data "templates;templates" --add-data "static;static" --hidden-import pystray --hidden-import pystray._win32 web_app.py

echo.
echo ========================================================
echo Build Complete!
echo You can find your final executable in the "dist" folder:
echo dist\ZenSort.exe
echo ========================================================
pause
