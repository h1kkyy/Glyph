@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --windowed --noupx --name Glyph --icon src/glyph.ico ^
 --add-data "src/Glyph.qml;." --add-data "src/GlyphButton.qml;." --add-data "src/glyph.ico;." --add-data "src/glyph-mark.png;." ^
 --copy-metadata PySide6-Essentials --copy-metadata shiboken6 --copy-metadata pillow --copy-metadata pystray --copy-metadata six ^
 --exclude-module PyQt5 --exclude-module PyQt6 src/glyph.py
exit /b %errorlevel%
