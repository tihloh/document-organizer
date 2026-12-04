# Installation and operation (Windows)

## 1. Prerequisites

Install Git, Python 3.12 and Tesseract OCR with English language data. Skip installed components.

```powershell
winget install -e --id Git.Git
winget install -e --id Python.Python.3.12
winget install -e --id UB-Mannheim.TesseractOCR
```

Reopen PowerShell after installation. Check `git --version` and `py -3.12 --version`.

## 2. Download the project

```powershell
cd E:\Projects
git clone -b develop https://github.com/tihloh/document-organizer.git
cd document-organizer
```

Use an existing directory instead of E:\Projects if necessary. For an existing checkout:

```powershell
git checkout develop
git pull --ff-only origin develop
```

## 3. Install dependencies

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

The script creates .venv and installs requirements.txt. If Tesseract is installed in a nonstandard location, supply --tesseract with the full executable path when running the organizer.

## 4. Test before deployment

Configure the scanner for duplex PDF, automatic paper size, front first, blank-page removal disabled, one routing slip at the start of each set. Direct SMB scanning is supported by the scanner independently of this application.

```powershell
.\.venv\Scripts\python.exe organizer.py --root "F:\pbo-test"
```

The application creates the test directories. Copy a sample batch into F:\pbo-test\incoming. Wait for processing, inspect repository, review and originals, and check logs\organizer.log. Confirm page counts, boundaries, dates, control numbers and duplicate handling. Rename a verified individual PDF in review to YYYY-MM-DD_OBR_12345.pdf (or PR/OTHER) and confirm it moves automatically. Never simply rename an unresolved multi-document batch.

For read-only recognition inspection, stop the worker or use a separate copy:

```powershell
.\.venv\Scripts\python.exe organizer.py --inspect "F:\pbo-test\sample.pdf"
```

## 5. Production operation

After successful validation, stop the test worker with Ctrl+C. Run:

```powershell
.\.venv\Scripts\python.exe organizer.py
```

Default root: F:\pbo-documents. Override with --root if needed. Configure the scanner to send PDFs to the incoming directory via a restricted LAN share. Give the worker filesystem access to the root; keep the root and archive private. Use a single local NTFS volume and only one worker instance.

Recognized files go to repository\YYYY\type\MM; unrecognized individual sets go to review. Uncertain batches go to review\batches and conflicting files to review\conflicts; these subdirectories require manual resolution. Identical outputs may go to duplicates. Original successfully split batches are retained in originals.

## 6. Updates and troubleshooting

Stop the worker, back up repository and pending files, pull the develop branch using the commands above, rerun setup.ps1 and repeat the isolated test before restarting. Do not delete unfinished processing directories; inspect and recover them manually.

If OCR fails, confirm Tesseract is installed with English data. If no files appear, check scanner share permissions and the incoming path. If processing fails, inspect logs locally; do not commit or publish sensitive logs or scans.

## Current limitations

This is a pilot, not a validated production service. OCR is not database validated; missed routing slips or unexpected paper dimensions may cause incorrect grouping. Verify all outputs during the pilot. Automatic Windows startup, interrupted-job recovery and backup are not implemented. Keep independent backups and retain physical originals according to applicable retention requirements.
