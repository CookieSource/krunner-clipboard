#!/usr/bin/env bash
set -euo pipefail

plugin_dir="${XDG_DATA_HOME:-$HOME/.local/share}/krunner/dbusplugins"
service_dir="${XDG_DATA_HOME:-$HOME/.local/share}/dbus-1/services"

rm -f "$plugin_dir/clipboard.desktop"
rm -f "$service_dir/org.kde.krunner.clipboard.service"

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

echo "Uninstalled. Restart KRunner with: $restart_cmd"
