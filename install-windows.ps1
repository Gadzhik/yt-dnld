# yt-dnld for Windows: Python environment + Start menu and desktop shortcuts with the app icon.
#   powershell -ExecutionPolicy Bypass -File install-windows.ps1
$ErrorActionPreference = 'Stop'
$dir = $PSScriptRoot
Set-Location $dir

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host 'Python 3.11+ is required: winget install Python.Python.3.13' -ForegroundColor Red; exit 1
}
foreach ($pkg in @(@('yt-dlp', 'yt-dlp.yt-dlp'), @('ffmpeg', 'yt-dlp.FFmpeg'))) {
    if (-not (Get-Command $pkg[0] -ErrorAction SilentlyContinue)) {
        Write-Host "Installing $($pkg[0])..."
        winget install --id $pkg[1] --silent --accept-source-agreements --accept-package-agreements
    }
}
if (-not (Test-Path '.venv\Scripts\pythonw.exe')) {
    Write-Host 'Creating the Python environment...'
    python -m venv .venv
}
& .venv\Scripts\python.exe -m pip install -q -r requirements.txt

$shell = New-Object -ComObject WScript.Shell
$targets = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'yt-dnld.lnk'),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'yt-dnld.lnk')
)
foreach ($lnk in $targets) {
    $s = $shell.CreateShortcut($lnk)
    $s.TargetPath = Join-Path $dir '.venv\Scripts\pythonw.exe'
    $s.Arguments = '-m ytdnld'
    $s.WorkingDirectory = $dir
    $s.IconLocation = Join-Path $dir 'ytdnld\resources\icon.ico'
    $s.Description = 'Download channels and playlists and keep them up to date'
    $s.Save()
    Write-Host "Shortcut: $lnk"
}
Write-Host 'Done. Start yt-dnld from the Start menu or the desktop.' -ForegroundColor Green
