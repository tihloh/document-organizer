$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Install-Package($id) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "Install App Installer (winget) or install $id manually." }
    & winget install --id $id -e --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Installation failed: $id" }
}
function Find-Python {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        $p = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0) { return $p }
    }
    foreach ($p in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")) {
        if (Test-Path $p) { return $p }
    }
}
$python = Find-Python
if (-not $python) { Install-Package 'Python.Python.3.12'; $python = Find-Python }
if (-not $python) { throw 'Python installed but not detected. Reopen setup.bat.' }
if (-not (Test-Path config.json)) { Copy-Item config.example.json config.json }
$config = Get-Content config.json -Raw | ConvertFrom-Json
$tesseract = $config.ocr.executable
if (-not $tesseract) {
    $cmd = Get-Command tesseract -ErrorAction SilentlyContinue
    if ($cmd) { $tesseract = $cmd.Source }
    else { $tesseract = "$env:ProgramFiles\Tesseract-OCR\tesseract.exe" }
    if (-not (Test-Path $tesseract)) { Install-Package 'UB-Mannheim.TesseractOCR' }
}
& $tesseract --version
if ($LASTEXITCODE -ne 0) { throw 'Tesseract verification failed. Set ocr.executable in config.json.' }
& $python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& .\.venv\Scripts\python.exe -c "import fitz, cv2, numpy, pytesseract"
if ($LASTEXITCODE -ne 0) { throw 'Dependency verification failed' }
Write-Host 'Setup complete. Edit config.json if needed, then use start.bat.'
