# Windows installation

1. Download the develop branch ZIP from GitHub and extract it, or clone with Git.
2. Double-click setup.bat. It detects Python 3.12 and Tesseract, installs missing prerequisites through winget, creates the virtual environment and config.json, and installs Python dependencies. Internet and installation permission are required. If winget is unavailable, install the missing prerequisite manually.
3. Open config.json. Set paths.root to a test directory first, e.g. F:/pbo-test. Double-click start.bat.
4. Copy a test PDF into incoming after directories appear. Verify all pages, metadata, original retention and review handling.
5. Stop with Ctrl+C, set paths.root to the intended archive root, and restart start.bat. Run only one instance.

## Configuration

All local settings live in config.json, created from config.example.json. Existing config is preserved on setup and updates. Restart after edits. Use forward slashes or escaped backslashes in JSON.

- paths.root: base directory.
- paths.incoming, processing, repository, review, duplicates, originals, logs: relative to root or absolute paths. Keep all on the same local NTFS filesystem, with no overlap. review/batches and review/conflicts are derived automatically. An absolute override remains absolute when changing root; for testing, check every override.
- ocr.executable: blank for automatic discovery, or absolute Tesseract executable path.
- ocr.language: installed Tesseract language code.
- ocr.dpi: render resolution (72–600).
- processing.poll_seconds and stability_seconds: file polling and quiet period.
- recognition.qr_pattern and small_width_points/small_height_points: routing slip candidate settings.

The repository organization remains YYYY/type/MM and filename YYYY-MM-DD_TYPE_CONTROL.pdf. Rename only verified single-document PDFs in review; unresolved batches and conflicts require manual resolution.

## Optional commands

From PowerShell: .\start.bat --inspect "F:\pbo-test\sample.pdf" performs read-only recognition. --root and --tesseract override config for that run.

## Scanner and security

Duplex PDF, retain all sides, auto paper size, front first, A6 routing slip before each set. Set scanner SMB destination to incoming. Restrict shares to LAN and authorized users; never expose archives or logs publicly.

## Updating and troubleshooting

Stop the worker and back up data first. For a Git checkout run update.bat (Git required). For a ZIP installation extract the new version separately and copy your local config.json, then run setup.bat. If setup cannot find an installed prerequisite, reopen it or configure Tesseract's executable manually. Inspect logs/organizer.log for processing errors. Do not delete interrupted jobs; recover manually.

## Limits

Pilot only: OCR is not database validated and missed slips can merge sets. No automatic Windows startup, recovery or backup yet. Keep independent backups and physical originals as required. Windows installation has not been verified on the target server.
