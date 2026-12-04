# Development rules

- Develop on `develop`; keep `main` stable.
- Never commit scanned records, real routing slips, credentials, production configuration or sensitive logs.
- Use synthetic fixtures only.
- Keep scanner ingestion, document separation, recognition and archive organization independent.
- Incoming files are expected to be individual document sets when scanner-side separation is available. Do not silently merge or archive uncertain boundaries.
- Preserve originals, prevent overwrites, and route uncertain metadata to review.
- Validate manual filenames and dates before moving files.
- Run tests before commits. Keep configuration portable and processing local by default.
