# Build the Windows app: dist\yt-dnld-<version>-windows-x64.zip (folder with yt-dnld.exe).
#   powershell -ExecutionPolicy Bypass -File tools\build_windows.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { python -m venv .venv }
& $py -m pip install -q -r requirements.txt pyinstaller
& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
$version = & $py -c "import ytdnld; print(ytdnld.__version__)"
Remove-Item -Recurse -Force build\work, build\dist -ErrorAction SilentlyContinue
& $py -m PyInstaller --noconfirm --log-level WARN --distpath build\dist --workpath build\work packaging\yt-dnld.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
New-Item -ItemType Directory -Force dist | Out-Null
$zip = "dist\yt-dnld-$version-windows-x64.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path build\dist\yt-dnld -DestinationPath $zip -CompressionLevel Optimal
Write-Host "Built $zip ($([math]::Round((Get-Item $zip).Length / 1MB)) MB)" -ForegroundColor Green
