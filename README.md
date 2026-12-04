# Document Organizer

Local pilot for duplex scanned batches. Detects A6 routing-slip fronts, reads QR and OCR metadata, splits PDFs, preserves originals and organizes files by date/type/control number. Uncertain boundaries go to review/batches; unidentified individual sets go to review. Rename an individual review PDF to YYYY-MM-DD_OBR_12345.pdf (or PR/OTHER) to archive automatically.

## Installation

See the [complete Windows installation and operation guide](INSTALL.md) for prerequisites, cloning, setup, testing, deployment, updating and troubleshooting.

Quick start: Install Python 3.12 and Tesseract OCR (English). Run:

    powershell -ExecutionPolicy Bypass -File setup.ps1
    .\.venv\Scripts\python.exe organizer.py --root "F:\pbo-test"

Default root: F:\pbo-documents. Use --inspect PATH for read-only inspection; --tesseract PATH for a custom executable.

Scanner: duplex, retain all sides, auto paper size, front first, A6 slip before each set. Run one instance; use a single local NTFS volume. Pilot on copies and verify every output. OCR is not database validated; missing slips or unusual sizes can escape detection. Interrupted jobs need manual recovery. No automatic backup or Windows service yet. Never commit real scans or logs.
