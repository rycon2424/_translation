@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
rem ---- the most you allow this run to spend, in US dollars
set "BUDGET=20"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python was not found. It is the same Python the bot uses.
    goto :end
)
if exist api_key.txt goto :havekey
if defined ANTHROPIC_API_KEY goto :havekey
echo Paste your Anthropic API key ^(it starts with sk-ant-^) and press Enter.
echo It is saved in api_key.txt in this folder, so you only paste it once.
echo Right-click pastes in this window.
set "KEY="
set /p "KEY=API key: "
if not defined KEY goto :end
>api_key.txt echo %KEY%
:havekey
echo.
echo Translating the game data with Claude Sonnet 5.5, budget %BUDGET% dollars.
echo You can close this window at any time; run this file again to continue.
echo.
%PY% translate_ai.py run --budget %BUDGET%
:end
echo.
pause
