# Document Organizer

Local pilot for scanned PDF separation, OCR recognition and archive organization.

## Fast setup (PowerShell)

With Git installed, copy and paste this block into PowerShell:

```powershell
New-Item -ItemType Directory -Force E:\Projects | Out-Null
Set-Location E:\Projects
git clone -b develop https://github.com/tihloh/document-organizer.git
if ($LASTEXITCODE -ne 0) { throw 'Clone failed; use the existing-checkout instructions if already cloned.' }
Set-Location document-organizer
powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
if ($LASTEXITCODE -ne 0) { throw 'Setup failed.' }
```

Start an isolated test (fresh default configuration):

```powershell
.\start.bat --root "F:\pbo-test"
```

After verifying the test results, press Ctrl+C and start with your configured storage root (default `F:\pbo-documents`):

```powershell
notepad config.json
.\start.bat
```

For an existing Git checkout, stop the worker and back up your data first:

```powershell
Set-Location E:\Projects\document-organizer
git checkout develop
if ($LASTEXITCODE -ne 0) { throw 'Checkout failed.' }
git pull --ff-only origin develop
if ($LASTEXITCODE -ne 0) { throw 'Update failed.' }
powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
if ($LASTEXITCODE -ne 0) { throw 'Setup failed.' }
```

Then repeat the isolated test before running normally. If your configuration contains absolute directory overrides, change those to isolated test paths as well; `--root` alone does not override them. If Git is missing, install it with `winget install -e --id Git.Git` and reopen PowerShell. Internet access and installation permissions are needed for missing prerequisites.

## Quick start (Windows)

Download or clone the develop branch, double-click `setup.bat`, edit `config.json` if needed, then double-click `start.bat`. See [INSTALL.md](INSTALL.md) for testing and configuration. Use `update.bat` for Git checkouts after stopping the worker.

The pilot requires duplex scans with all sides retained and automatic paper sizing. Verify every output before production use. Never commit actual scans or logs.
