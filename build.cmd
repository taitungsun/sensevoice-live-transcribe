@echo off
rem Builds the portable folder dist\sensevoice-live-transcribe
cd /d "%~dp0"
.venv\Scripts\python -m PyInstaller --noconfirm --log-level ERROR --windowed --name sensevoice-live-transcribe --contents-directory app --icon "%~dp0icon.ico" --add-data "%~dp0icon.ico;." --add-data "%~dp0models;models" --collect-data opencc --collect-data pypinyin --collect-binaries sherpa_onnx --exclude-module PIL --workpath "%TEMP%\slc-build" --specpath "%TEMP%\slc-build" --distpath dist app.py
