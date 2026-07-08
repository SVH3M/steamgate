@echo off
REM Steam Gate installer — installs the dependency, adds the app to Windows
REM startup, and launches it now. Run from the SteamGate folder.

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install it from https://python.org
    echo and check "Add python.exe to PATH" during setup, then re-run this.
    pause
    exit /b 1
)

echo Installing pywebview...
python -m pip install --quiet pywebview
if errorlevel 1 (
    echo pip install failed. Try: python -m pip install pywebview
    pause
    exit /b 1
)

powershell -NoProfile -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $s = $ws.CreateShortcut([Environment]::GetFolderPath('Startup') + '\SteamGate.lnk'); ^
   $s.TargetPath = 'pythonw.exe'; ^
   $s.Arguments = '\"%~dp0main.py\"'; ^
   $s.WorkingDirectory = '%~dp0'; ^
   $s.Save()"

start "" pythonw.exe "%~dp0main.py"
echo.
echo Steam Gate is installed and running. It starts automatically at login.
echo Open Steam to test the gate.
pause
