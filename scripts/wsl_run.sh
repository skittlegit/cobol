#!/usr/bin/env bash
# Run a Python module inside WSL, where GnuCOBOL 3.2.0 lives. The repository
# on the Windows side is used in place.
#
#   wsl -d Ubuntu -- bash scripts/wsl_run.sh pytest -q
#   wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.cobc data/programs/seed
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${HOME}/.cache/cobol-archaeologist/main-venv"
UV="${HOME}/.local/bin/uv"
STAMP="${VENV}/.installed-from"

if [ ! -x "${VENV}/bin/python" ]; then
    "${UV}" venv --python 3.12 --seed "${VENV}"
fi
WANT="$(sha256sum "${REPO}/pyproject.toml" | cut -d' ' -f1)"
if [ "$(cat "${STAMP}" 2>/dev/null || true)" != "${WANT}" ]; then
    "${UV}" pip install --python "${VENV}/bin/python" -e "${REPO}[dev]"
    echo "${WANT}" > "${STAMP}"
fi

cd "${REPO}"
exec "${VENV}/bin/python" -m "$@"
