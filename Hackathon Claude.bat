@echo off
rem Hackathon 2026: opens Claude Code in this folder with permission prompts skipped.
rem The folder's CLAUDE.md, the skills in .claude\skills and the hackstage-brain vault load from here.
cd /d "%~dp0"
setlocal
title Hackathon 2026 - Claude Code

where claude >nul 2>nul || (
  echo Claude Code was not found. Check that "claude" runs in a new terminal window.
  pause
  exit /b 1
)

echo.
echo   Hackathon 2026 - Claude Code   [permission prompts OFF]
echo   %CD%
echo.

rem Claude Code stores each folder's chats in .claude\projects, in a folder named after
rem the folder path with every character other than letters and digits turned into a dash.
set "key=%CD%"
set "key=%key::=-%"
set "key=%key:\=-%"
set "key=%key: =-%"
set "key=%key:.=-%"
set "key=%key:_=-%"
set "cfg=%USERPROFILE%\.claude"
if defined CLAUDE_CONFIG_DIR set "cfg=%CLAUDE_CONFIG_DIR%"

rem First run starts a new chat. Later runs: Enter continues the last chat,
rem N starts a new one and R lists older chats to pick from.
set "ans=new"
if exist "%cfg%\projects\%key%\*.jsonl" set "ans=c"
if "%ans%"=="c" set /p "ans=  Enter = continue last chat   N = new chat   R = pick a chat: "
set "mode="
if /i "%ans%"=="c" set "mode=--continue"
if /i "%ans%"=="r" set "mode=--resume"

call claude --dangerously-skip-permissions %mode%
if errorlevel 1 pause
