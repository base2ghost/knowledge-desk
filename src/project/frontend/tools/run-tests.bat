@echo off
setlocal
@REM cd /d "%~dp0"
cd /d ".."

echo.
echo ========================================
echo       KNOWLEDGE DESK - FRONTEND TESTS
echo ========================================
echo.

where node >nul 2>nul
if errorlevel 1 (
    echo ERROR: Node.js was not found.
    echo Install the current Node.js LTS version, then run this file again.
    echo https://nodejs.org/
    echo.
    pause
    exit /b 1
)

echo [1/3] Checking app.mjs syntax...
node --check js\app.mjs
if errorlevel 1 goto failed

echo.
echo [2/3] Checking notes.mjs syntax...
node --check js\notes.mjs
if errorlevel 1 goto failed

echo.
echo [3/3] Running notes tests...
node --test tests\notes.test.mjs
if errorlevel 1 goto failed

echo.
echo ========================================
echo              ALL CHECKS PASSED
echo ========================================
goto finished

:failed
echo.
echo ========================================
echo                TESTS FAILED
echo    Read the error message above this line.
echo ========================================

:finished
echo.
pause
endlocal
