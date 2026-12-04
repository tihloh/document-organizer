# Windows installation

1. Download the develop branch ZIP from GitHub and extract it, or clone with Git.
2. Double-click setup.bat. It detects Python 3.12 and Tesseract, installs missing prerequisites through winget, creates the virtual environment and config.json, and installs Python dependencies. Internet and installation permission are required. If winget is unavailable, install the missing prerequisite manually.
3. Open config.json. Set paths.root to a test directory first, e.g. F:/pbo-test. Double-click start.bat.
4. Copy a test PDF into incoming after directories appear. Verify all pages, metadata, original retention and review handling.
5. Stop with Ctrl+C, set paths.root to the intended archive root, and restart start.bat. Run only one instance.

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


## All-in-one setup

Run `powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1` from the project folder, or double-click `setup.bat`. Both use the same installer. It detects and installs missing Python 3.12 and Tesseract via WinGet, prepares the virtual environment, installs/checks packages, fills missing configuration defaults without resetting existing values, detects the OCR executable, creates storage directories, and checks OCR languages, imports, write permissions and hard-link support. Rerun after stopping the worker to repair/update dependencies. Optional `-Root "F:\pbo-test"` changes the configured root persistently; absolute directory overrides remain unchanged. Setup does not start processing automatically. Windows App Installer/WinGet, internet and sufficient permissions are required for missing packages; custom OCR languages, scanner SMB credentials, backups and Windows startup remain separate administrative tasks. Do not run two instances or run setup while the worker is active.

## Configuration

All local settings live in config.json, created from config.example.json. Existing config is preserved on setup and updates. Restart after edits. Use forward slashes or escaped backslashes in JSON.

- paths.root: base directory.
- paths.incoming, processing, repository, review, duplicates, originals, logs: relative to root or absolute paths. Keep all on the same local NTFS filesystem, with no overlap. review/batches and review/conflicts are derived automatically. An absolute override remains absolute when changing root; for testing, check every override.
- ocr.executable: blank for automatic discovery, or absolute Tesseract executable path.
- ocr.language: installed Tesseract language code.
- ocr.dpi: render resolution (72–600).
- processing.poll_seconds and stability_seconds: file polling and quiet period.
- recognition.qr_pattern and small_width_points/small_height_points: routing slip candidate settings.

The repository organization is type/YYYY/MM/DD with metadata-rich filenames. Rename only verified single-document PDFs in review; unresolved batches and conflicts require manual resolution.

## Optional commands

From PowerShell: .\start.bat --inspect "F:\pbo-test\sample.pdf" performs read-only recognition. --root and --tesseract override config for that run.

## Scanner and security

Duplex PDF, retain all sides, auto paper size, front first, A6 routing slip before each set. Set scanner SMB destination to incoming. Restrict shares to LAN and authorized users; never expose archives or logs publicly.

## Updating and troubleshooting

Stop the worker and back up data first. For a Git checkout run update.bat (Git required). For a ZIP installation extract the new version separately and copy your local config.json, then run setup.bat. If setup cannot find an installed prerequisite, reopen it or configure Tesseract's executable manually. Inspect logs/organizer.log for processing errors. Do not delete interrupted jobs; recover manually.

## Limits

Pilot only: OCR is not database validated and missed slips can merge sets. No automatic Windows startup, recovery or backup yet. Keep independent backups and physical originals as required. Windows installation has not been verified on the target server.

## Batch detection and archive layout

Each duplex batch contains multiple document sets; retain all scanned sides. All sheet fronts are checked for routing-slip text or a matching QR. A6 dimensions are supporting evidence; an unconfirmed A6 page sends the batch to review/batches rather than guessing. Complete metadata is required for automatic full filenames: `OBR - 12345 - 2026-01-31 - Sample Vendor - Supplies - Sample Office - 1234.50.pdf`. Names are sanitized for common Windows/macOS/Linux filename restrictions and capped by UTF-8 byte length (recognition.filename_max_bytes, default 160); long text fields are shortened. The destination is `repository/OBR/2026/01/31/` (type/year/month/day). PR, OR and OTHER are also valid manual types. A verified individual review file can use the full naming format or the legacy short `2026-01-31_OBR_12345.pdf`. Existing archived files are not migrated. OCR is not database validated; verify pilot output. Full-page recognition is slower than size-only filtering. Do not expose metadata-rich filenames or logs publicly. Run naming tests with `.\.venv\Scripts\python.exe -m unittest discover -s tests`.
