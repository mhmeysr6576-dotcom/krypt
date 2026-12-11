@echo off
REM KRYPT v6 - Windows derleme (Asama 1: hizli, orta koruma)
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name Krypt main.py
echo.
echo Derleme tamamlandi: dist\Krypt.exe
