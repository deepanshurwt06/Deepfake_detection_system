@echo off
REM =====================================================================
REM Single-Command Full-Stack Runner (Windows)
REM Starts both the DeepShield FastAPI Backend and VERITAS Next.js Frontend
REM Usage:
REM   run.bat
REM   run.bat --download-models
REM =====================================================================
setlocal

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"

echo =====================================================================
echo   VERITAS + DeepShield — Full-Stack Deepfake Detection System
echo =====================================================================

REM 1. Setup Backend Python Environment
cd /d "%BACKEND_DIR%"
if not exist ".env" (
  if exist ".env.example" copy /Y ".env.example" ".env" >nul
)

if not exist ".venv" (
  echo [1/4] Creating Python virtual environment in backend\.venv ...
  python -m venv .venv
)

call .venv\Scripts\activate.bat
echo [2/4] Installing Python backend dependencies ...
pip install --upgrade pip -q
pip install -r requirements.txt -q

if "%~1"=="--download-models" (
  echo [Models] Installing PyTorch + Hugging Face Transformers and downloading weights ...
  pip install torch transformers -q
  python run.py --download-models
)

REM 2. Setup Frontend Node Environment
cd /d "%FRONTEND_DIR%"
if not exist ".env.local" (
  if exist ".env.example" copy /Y ".env.example" ".env.local" >nul
)

if not exist "node_modules" (
  echo [3/4] Installing Next.js frontend dependencies (npm install) ...
  call npm install
) else (
  echo [3/4] Frontend node_modules already present.
)

REM 3. Start Backend & Frontend
echo [4/4] Launching FastAPI Backend (port 8000) and Next.js Frontend (port 3000) ...
start "DeepShield FastAPI Backend" cmd /k "cd /d "%BACKEND_DIR%" && call .venv\Scripts\activate.bat && python run.py"
start "VERITAS Next.js Frontend" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo =====================================================================
echo   Frontend UI : http://localhost:3000
echo   Backend API : http://localhost:8000
echo   Swagger Docs: http://localhost:8000/docs
echo =====================================================================
endlocal
