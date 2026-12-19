@echo off
setlocal
pushd "%~dp0" || exit /b 1
set PYTHONUTF8=1
"%SystemRoot%\System32\where.exe" py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -B -m src.ui.preview
goto result
:python
"%SystemRoot%\System32\where.exe" python.exe >nul 2>nul
if errorlevel 1 goto missing
python -B -m src.ui.preview
goto result
:missing
echo Python 3 with Tk is needed. No software was installed by ForgeLab.
pause
popd
exit /b 2
:result
set RESULT=%ERRORLEVEL%
if not "%RESULT%"=="0" pause
popd
exit /b %RESULT%
