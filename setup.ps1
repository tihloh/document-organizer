param([string]$Root)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Install-Package([string]$Id) {
    $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $winget) { throw "Windows App Installer (winget) is required to install $Id. Install or repair App Installer and rerun setup." }
    Write-Host "Installing $Id..."
    & $winget.Source install --id $Id --exact --source winget --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) { throw "Installation failed for $Id (exit $LASTEXITCODE)." }
}
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ';' + $env:Path
}
function Find-Python {
    $candidates = @()
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $p = & $launcher.Source -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { $candidates += $p }
    }
    $candidates += @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe","$env:ProgramFiles\Python312\python.exe")
    foreach ($p in $candidates) {
        if ($p -and (Test-Path -LiteralPath $p -PathType Leaf)) { return $p }
    }
}
function Find-Tesseract {
    $cmd = Get-Command tesseract.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($p in @("$env:ProgramFiles\Tesseract-OCR\tesseract.exe","$env:LOCALAPPDATA\Programs\Tesseract-OCR\tesseract.exe")) {
        if (Test-Path -LiteralPath $p -PathType Leaf) { return $p }
    }
}
try {
    Write-Host '[1/5] Preparing configuration'
    if (-not (Test-Path config.json)) { Copy-Item config.example.json config.json }
    $cfg = Get-Content config.json -Raw | ConvertFrom-Json
    $defaults = Get-Content config.example.json -Raw | ConvertFrom-Json
    function Add-Missing($target,$source) {
        foreach ($prop in $source.PSObject.Properties) {
            $existing = $target.PSObject.Properties[$prop.Name]
            if (-not $existing) { $target | Add-Member -NotePropertyName $prop.Name -NotePropertyValue $prop.Value }
            elseif ($prop.Value -is [pscustomobject]) {
                if ($existing.Value -isnot [pscustomobject]) { throw "Invalid config section: $($prop.Name)" }
                Add-Missing $existing.Value $prop.Value
            }
        }
    }
    Add-Missing $cfg $defaults
    if ($Root) { $cfg.paths.root = $Root }
    Write-Host '[2/5] Checking Python and OCR'
    $python = Find-Python
    if (-not $python) { Install-Package 'Python.Python.3.12'; Refresh-Path; $python = Find-Python }
    if (-not $python) { throw 'Python 3.12 not detected. Reopen setup and retry.' }
    $tesseract = $cfg.ocr.executable
    if ($tesseract) {
        if (-not (Test-Path -LiteralPath $tesseract -PathType Leaf)) { throw 'Configured OCR executable not found. Correct ocr.executable or clear it for automatic detection.' }
    } else {
        $tesseract = Find-Tesseract
        if (-not $tesseract) { Install-Package 'UB-Mannheim.TesseractOCR'; Refresh-Path; $tesseract = Find-Tesseract }
        if (-not $tesseract) { throw 'Tesseract not detected after installation.' }
        $cfg.ocr.executable = $tesseract
    }
    & $tesseract --version
    if ($LASTEXITCODE -ne 0) { throw 'OCR executable check failed.' }
    $languages = & $tesseract --list-langs
    if ($LASTEXITCODE -ne 0) { throw 'OCR language check failed.' }
    foreach ($lang in ($cfg.ocr.language -split '\+')) {
        if ($languages -notcontains $lang) { throw "OCR language $lang is not installed. Install its trusted Tesseract language data and rerun setup." }
    }
    Write-Host '[3/5] Installing Python dependencies'
    & $python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment setup failed.' }
    $venv = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $venv -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $venv -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency compatibility check failed.' }
    Write-Host '[4/5] Validating configuration and preparing storage'
    $candidate = Join-Path $PSScriptRoot ('config.setup.' + [guid]::NewGuid().ToString('N') + '.json')
    try {
        [IO.File]::WriteAllText($candidate, ($cfg | ConvertTo-Json -Depth 20), [Text.UTF8Encoding]::new($false))
        & $venv organizer.py --config $candidate --setup-check
        if ($LASTEXITCODE -ne 0) { throw 'Configuration or storage check failed.' }
        [IO.File]::Replace($candidate, (Join-Path $PSScriptRoot 'config.json'), $null)
    } finally {
        if (Test-Path -LiteralPath $candidate) { Remove-Item -LiteralPath $candidate }
    }
    Write-Host '[5/5] Setup complete. Run start.bat to launch the organizer.' -ForegroundColor Green
    exit 0
} catch {
    Write-Host "Setup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
