@echo off
REM .krypt uzantisini Krypt uygulamasina baglar (yonetici olarak calistirin)
set EXE=%~dp0dist\Krypt.exe
assoc .krypt=KryptFile
ftype KryptFile="%EXE%" "%%1"
echo Tamamlandi: .krypt dosyalari artik Krypt ile acilir.
pause
