# Security Policy

## Privacy Guarantee

KlikConvert is **100% local-first and offline**.

- Documents are **never** uploaded to external servers.
- There is no telemetry, analytics, or account system.
- Intermediate conversion files are created inside OS temporary directories and deleted automatically when the command exits.

## Built-in Safety Controls

- **Digital Signature / e-Meterai Guard**: `clean` and `compress` inspect PDFs with `pdfsig` and abort by default if a digital signature is detected, preventing accidental invalidation of e-Meterai or certified PDFs.
- **Non-Destructive Writes**: Input files are never overwritten by default.
- **No Shell Interpolation**: External commands are executed strictly with argument lists (`shell=False`) to prevent command injection from crafted filenames.
- **Magic-Byte Validation**: File types are verified by file headers before processing rather than trusting extensions alone.

## Reporting a Vulnerability

If you discover a security issue (e.g., path traversal, command injection, or unintended data exposure), please open a private security advisory on GitHub or contact the maintainer directly before disclosing publicly.
