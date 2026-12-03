@echo off
echo Stopping SmartPantry local servers...

taskkill /FI "WINDOWTITLE eq SmartPantry Backend*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq SmartPantry Frontend*" /T /F >nul 2>nul

for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
  taskkill /PID %%a /F >nul 2>nul
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173 " ^| findstr "LISTENING"') do (
  taskkill /PID %%a /F >nul 2>nul
)

echo SmartPantry servers stopped.
