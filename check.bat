@echo off
cd /d "%~dp0backend"
echo ===== Python =====
python --version
echo.
echo ===== Which code is being imported =====
python -c "import inspect,app,app.analytics.profile as p;print(app.__file__);print(p.__file__);print(inspect.signature(p.profile_dataframe))"
echo.
echo ===== Files in app\api =====
dir /b app\api
echo.
echo ===== Router lines in app\main.py =====
findstr /n "include_router" app\main.py
echo.
echo ===== profile.py date and size =====
dir app\analytics\profile.py
echo.
pause
