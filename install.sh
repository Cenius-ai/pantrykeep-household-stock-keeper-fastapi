#!/usr/bin/env bash
# Pantrykeep installer: dependencies -> schema -> demo data. It never starts a
# server, so it is safe to run in CI and in the install phase of a deployment.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "==> Upgrading pip, setuptools and wheel"
"${PYTHON_BIN}" -m pip install --upgrade pip setuptools wheel

echo "==> Installing Python dependencies from requirements.txt"
"${PYTHON_BIN}" -m pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "==> Writing .env with a freshly generated session secret"
  "${PYTHON_BIN}" - <<'PYTHON'
import pathlib
import secrets

values = {
    "PANTRYKEEP_SECRET_KEY": secrets.token_hex(32),
    "PANTRYKEEP_DB_PATH": "./pantrykeep.db",
    "PORT": "8000",
}
pathlib.Path(".env").write_text(
    "\n".join(f"{key}={value}" for key, value in values.items()) + "\n",
    encoding="utf-8",
)
PYTHON
fi

echo "==> Creating the SQLite schema and seeding the demo household"
"${PYTHON_BIN}" -m seed

echo "==> Import self-check"
"${PYTHON_BIN}" -c "import main; print('Pantrykeep application imports cleanly')"

echo
echo "Setup complete. Start the app with:"
echo "  uvicorn main:app --host 0.0.0.0 --port \"\${PORT:-8000}\""
echo "Demo sign-in: cenius@cenius.ai (the password is shown on the sign-in page)"
