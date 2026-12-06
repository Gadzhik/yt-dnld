@echo off
rem yt-dnld launcher for Windows. ASCII only: cmd.exe misparses UTF-8 Cyrillic in batch files.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo First run: creating Python environment and installing PySide6...
    python -m venv .venv
    if errorlevel 1 (
        echo Python 3.11+ is required: winget install Python.Python.3.13
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
where yt-dlp >nul 2>nul || echo yt-dlp not found: winget install yt-dlp.yt-dlp
where ffmpeg >nul 2>nul || echo ffmpeg not found: winget install yt-dlp.FFmpeg
start "" ".venv\Scripts\pythonw.exe" -m ytdnld
