# Contributing to KlikConvert

Thanks for wanting to improve KlikConvert!

## Local Development Setup

```bash
git clone https://github.com/dwinarwastu/klikconvert.git
cd klikconvert
python3 -m unittest discover -s tests -v
```

### Linux System Dependencies (v0.1.0)
- Python 3.10+
- `Pillow`
- `poppler-utils` (`pdftoppm`, `pdfinfo`, `pdfsig`, `pdfunite`)
- Optional: `nautilus-python` (GNOME top-level right-click menu), `libnotify` (`notify-send`)

## Code Conventions

- Keep OS-specific UI code inside `adapters/<os>/` and core logic inside `klikconvert/core/`.
- Never use `shell=True` in `subprocess` calls.
- Never overwrite user input files by default.
- Add automated `unittest` cases in `tests/` for every new converter action or edge case.

## Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):
- `feat:` new conversion/adapter capability
- `fix:` bug fix
- `docs:` documentation updates
- `test:` test additions or fixes
- `refactor:` internal restructuring with no behavior change
