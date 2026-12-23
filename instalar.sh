#!/usr/bin/env bash
# Instalación de POS Modular en el PC servidor (Linux, macOS o WSL).
# Uso: ./instalar.sh            instalación limpia, pide el primer administrador
#      ./instalar.sh --demo     con datos de demostración
set -euo pipefail
cd "$(dirname "$0")"

aviso() { printf '\n\033[1m%s\033[0m\n' "$1"; }
falla() { printf '\n\033[31mError:\033[0m %s\n' "$1" >&2; exit 1; }

PY=${PYTHON:-python3}
command -v "$PY" >/dev/null || falla "No se encontró Python 3.10 o superior ($PY)."
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || falla "Se necesita Python 3.10 o superior."

aviso "1/3 · Interfaz"
if [ -f dist/index.html ] && ! command -v npm >/dev/null; then
  echo "Se usa la interfaz ya compilada (dist/)."
else
  command -v npm >/dev/null || falla "Se necesita Node.js 18 o superior para compilar la interfaz."
  npm ci --no-audit --no-fund
  npm run build
fi

aviso "2/3 · Servidor (Python)"
cd backend
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt

aviso "3/3 · Base de datos y administrador"
.venv/bin/python -m app init "$@"

aviso "Listo."
cat <<TXT
Revise backend/.env (datos del emisor e integraciones; sin URLs quedan en modo simulado).
Para iniciar el servidor:
  cd backend && .venv/bin/python -m app
TXT
