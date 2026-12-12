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
echo Putting the English translation into the game files...
echo.
%PY% translate_patch.py apply
if not errorlevel 1 (
    echo.
    echo Battle screen pictures:
    %PY% battle_screen.py english
)

:end
echo.
pause
