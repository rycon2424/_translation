@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python was not found. It is the same Python the bot uses.
    goto :end
)
echo Collecting all Russian text from the game files into the strings folder.
echo The item files take a minute or two.
echo.
%PY% extract.py
:end
echo.
pause
