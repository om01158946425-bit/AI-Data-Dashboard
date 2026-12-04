@echo off
setlocal
cd /d "%~dp0"
echo ==== DataVision ====
rem Local testing: give every account the Business plan. Delete the next line to test the Free plan limits.
set DEFAULT_PLAN=business

if not exist "frontend\node_modules" (
  echo Installing frontend packages, first run only. This can take a few minutes...
  pushd frontend
  call npm install
  popd
)

echo Checking backend packages...
pushd backend
python -m pip install -r requirements.txt --quiet
popd

start "DataVision Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --reload"
start "DataVision Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
start "" http://localhost:5173

echo.
echo Two windows were opened (backend and frontend). Close them to stop the servers.
echo If the page does not load at first, wait a few seconds and refresh it.
pause
