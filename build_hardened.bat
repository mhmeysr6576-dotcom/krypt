@echo off
REM KRYPT v6 - Windows derleme (Asama 2: iyi koruma - bytecode sifrireleme)
python -m pip install -r requirements.txt pyinstaller pyarmor
pyarmor gen --pack main.py -o dist_hardened || (
  echo PyArmor kurulamadi, standart derlemeye dusuluyor...
  python -m PyInstaller --noconfirm --onefile --windowed --name Krypt main.py
)
echo.
echo Cikti: dist_hardened veya dist klasoru
