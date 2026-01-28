#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
plugin_dir="${XDG_DATA_HOME:-$HOME/.local/share}/krunner/dbusplugins"
service_dir="${XDG_DATA_HOME:-$HOME/.local/share}/dbus-1/services"
config_dir="${XDG_CONFIG_HOME:-$HOME/.config}"

exec_path=""
if command -v python3 >/dev/null 2>&1; then
  exec_path="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
  exec_path="$(command -v python)"
fi

if [ -z "${exec_path:-}" ]; then
  echo "python3 is required to run this runner." >&2
  exit 1
fi

if ! missing_modules="$("$exec_path" - <<'PY'
import importlib
import sys

if sys.version_info[0] < 3:
    print("python3")
    sys.exit(1)

missing = []
try:
    importlib.import_module("dbus")
except Exception:
    missing.append("dbus")

gi_ok = False
for candidate in ("gi", "gobject"):
    try:
        importlib.import_module(candidate)
        gi_ok = True
        break
    except Exception:
        pass

if not gi_ok:
    missing.append("gi or gobject")

if missing:
    print(" ".join(missing))
    sys.exit(1)
PY
)"; then
  if [ "${missing_modules:-}" = "python3" ]; then
    echo "Python 3 is required to run this runner." >&2
    exit 1
  fi
  if [ -z "${missing_modules:-}" ]; then
    missing_modules="dbus gi"
  fi
  echo "Missing Python modules: $missing_modules" >&2
  echo "Install Python D-Bus + GObject packages (often python3-dbus and python3-gi/pygobject)." >&2
  exit 1
fi

script_path="$("$exec_path" -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' \
  "$here/clipboard_runner.py")"

mkdir -p "$plugin_dir" "$service_dir" "$config_dir"

cp -f "$here/clipboard.desktop" "$plugin_dir/clipboard.desktop"

exec_line="\"$exec_path\" \"$script_path\""
SERVICE_IN="$here/org.kde.krunner.clipboard.service.in" \
SERVICE_OUT="$service_dir/org.kde.krunner.clipboard.service" \
EXEC_LINE="$exec_line" \
  "$exec_path" - <<'PY'
import os
from pathlib import Path

template = Path(os.environ["SERVICE_IN"]).read_text()
exec_line = os.environ["EXEC_LINE"]
Path(os.environ["SERVICE_OUT"]).write_text(template.replace("@EXEC@", exec_line))
PY

chmod +x "$script_path"

if [ ! -f "$config_dir/krunner-clipboard.ini" ]; then
  cp "$here/krunner-clipboard.ini.example" "$config_dir/krunner-clipboard.ini"
fi

restart_cmd="kquitapp6 krunner && krunner"
if ! command -v kquitapp6 >/dev/null 2>&1; then
  if command -v kquitapp5 >/dev/null 2>&1; then
    restart_cmd="kquitapp5 krunner && krunner"
  elif command -v kquitapp >/dev/null 2>&1; then
    restart_cmd="kquitapp krunner && krunner"
  else
    restart_cmd="log out/in or restart plasma-krunner"
  fi
fi

echo "Installed. Restart KRunner with: $restart_cmd"

if [ -x "$here/kcm/install.sh" ]; then
  if ! "$here/kcm/install.sh"; then
    echo "KCM build failed (optional). Trigger words can still be set manually."
  fi
fi
