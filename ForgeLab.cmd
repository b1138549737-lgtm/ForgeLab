@echo off
setlocal
set FL46=1
set FL47=1
set FL48=1
set FL49=1
set FL50=1
set FL51=1
set FL52=1
set FL53=1
set FL54=1
set FL55=1
set FL56=1
cd /d "%~dp0"
if exist "D:\lceda-pro\lceda-pro.exe" set "PATH=D:\lceda-pro;%PATH%"
set FORGELAB_OFFICIAL_ONLY=1
set PYDANTIC_AI_NO_BANNER=1
set PYDANTIC_AI_NO_VERSION_CHECK=1
set "FL_PY=.venv\Scripts\python.exe"
if not exist "%FL_PY%" set "FL_PY=.forgelab-build\agent020\Scripts\python.exe"
if not exist "%FL_PY%" (
  echo Python environment missing. See README.md
  pause
  exit /b 1
)
"%FL_PY%" -B -X utf8 -c "from pathlib import Path; from src.ui import project_space,workshop; project_space.local_path=lambda:Path('dist/Workspace/projects.db').resolve(); workshop.launch()"
if errorlevel 1 pause
