@echo off
cd /d "%~dp0backend"
rem remove stale compiled files so the newest code is always the one tested
python -c "import pathlib,shutil;[shutil.rmtree(p,ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
python -m unittest discover -s tests -v
echo.
pause
