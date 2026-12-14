#!/usr/bin/env bash
# Bloqueo seguro: evita duplicados, verifica ABI de hyprlock-custom y cae al /usr/bin/hyprlock oficial si hiciera falta.
if pgrep -x hyprlock-custom >/dev/null || pgrep -x hyprlock >/dev/null; then
    exit 0
fi

CUSTOM="$HOME/.local/bin/hyprlock-custom"
if [[ -x "$CUSTOM" ]]; then
    if "$CUSTOM" --version >/dev/null 2>&1; then
        exec "$CUSTOM" "$@"
    fi
    command -v notify-send >/dev/null 2>&1 && \
        notify-send "Hyprlock" "Usando binario oficial por cambio de ABI. Ejecuta ~/.local/src/hyprlock-custom/rebuild.sh" || true
fi

exec /usr/bin/hyprlock "$@"
