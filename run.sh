#!/usr/bin/env bash
# Arranque rápido en Linux (usa el venv local del proyecto)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

notify() {
  local msg="$1"
  echo "$msg" >&2
  if command -v zenity >/dev/null 2>&1; then
    zenity --error --text="$msg" --title="Android Control Center" 2>/dev/null || true
  elif command -v kdialog >/dev/null 2>&1; then
    kdialog --error "$msg" 2>/dev/null || true
  fi
}

ensure_display() {
  if [[ -n "${WAYLAND_DISPLAY:-}" ]]; then
    return 0
  fi
  if [[ -n "${DISPLAY:-}" ]]; then
    return 0
  fi
  local d sock
  for d in :0 :1 :2; do
    sock="/tmp/.X11-unix/X${d#:}"
    if [[ -S "$sock" ]]; then
      export DISPLAY="$d"
      return 0
    fi
  done
  d="$(loginctl show-user "$(id -u)" -p Display --value 2>/dev/null || true)"
  if [[ "$d" =~ ^:[0-9]+$ ]]; then
    export DISPLAY="$d"
    return 0
  fi
  notify "No hay pantalla gráfica (DISPLAY vacío).\nAbrí una terminal en tu sesión y ejecutá:\n  $ROOT/run.sh"
  return 1
}

PYTHON=""
if [[ -x "$ROOT/.venv_linux/bin/python" ]]; then
  PYTHON="$ROOT/.venv_linux/bin/python"
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
fi

if [[ -z "$PYTHON" ]]; then
  notify "No hay entorno virtual.\nEn una terminal:\n  cd \"$ROOT\"\n  uv venv .venv_linux\n  uv pip install -r requirements.txt --python .venv_linux/bin/python"
  read -r -p "Pulsa Enter para cerrar..." || true
  exit 1
fi

ensure_display || exit 1

if [[ -x "$ROOT/vendor/platform-tools/adb" ]]; then
  export PATH="$ROOT/vendor/platform-tools:$PATH"
fi
if [[ -x "$ROOT/vendor/scrcpy/scrcpy" ]]; then
  export PATH="$ROOT/vendor/scrcpy:$PATH"
fi

status=0
"$PYTHON" main.py || status=$?
if [[ "$status" -ne 0 ]]; then
  notify "La aplicación terminó con error (código $status).\nProbá desde terminal:\n  cd \"$ROOT\" && ./run.sh"
  read -r -p "Pulsa Enter para cerrar..." || true
  exit "$status"
fi
