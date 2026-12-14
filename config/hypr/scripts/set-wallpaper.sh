#!/usr/bin/env bash
# Establece una imagen como fondo de pantalla para Escritorio (hyprpaper)
# y, si el helper está instalado, Login (SDDM vía pkexec). Hyprlock usa screenshot.
set -euo pipefail

IMG="${1:-}"
if [ -z "$IMG" ] || [ ! -f "$IMG" ]; then
    notify-send -u low "Fondo de pantalla" "Archivo no válido." 2>/dev/null || true
    exit 1
fi

EXT="${IMG##*.}"
EXT="${EXT,,}"
case "$EXT" in
    jpg|jpeg|png|webp) ;;
    *)
        notify-send -u low "Fondo de pantalla" "Formato no soportado (usa jpg, png o webp)." 2>/dev/null || true
        exit 1
        ;;
esac

WALL_DIR="$HOME/.config/hypr/wallpapers"
TARGET="$WALL_DIR/current.$EXT"
mkdir -p "$WALL_DIR"

# Evitar copiar un archivo sobre sí mismo y limpiar extensiones previas de current.*
SRC_REAL="$(realpath "$IMG")"
DST_REAL="$(realpath -m "$TARGET")"
if [ "$SRC_REAL" != "$DST_REAL" ]; then
    rm -f "$WALL_DIR"/current.jpg "$WALL_DIR"/current.jpeg "$WALL_DIR"/current.png "$WALL_DIR"/current.webp
    cp -- "$SRC_REAL" "$TARGET"
fi

# 1) Actualizar hyprpaper.conf y recargar hyprpaper
HYPRPAPER_CONF="$HOME/.config/hypr/hyprpaper.conf"
if [ -f "$HYPRPAPER_CONF" ]; then
    sed -i "s|^[[:space:]]*path[[:space:]]*=.*|    path = $TARGET|" "$HYPRPAPER_CONF"
fi
pkill -x hyprpaper 2>/dev/null || true
sleep 0.1
setsid -f hyprpaper >/dev/null 2>&1

# 2) Actualizar SDDM vía pkexec (diálogo nativo de hyprpolkitagent) si el helper existe
SDDM_OK=0
if [ -x /usr/local/bin/sddm-set-wallpaper ]; then
    if pkexec /usr/local/bin/sddm-set-wallpaper "$TARGET"; then
        SDDM_OK=1
    fi
fi

if [ "$SDDM_OK" -eq 1 ]; then
    notify-send "Fondo actualizado" "Escritorio y SDDM" 2>/dev/null || true
else
    notify-send "Fondo actualizado" "Escritorio" 2>/dev/null || true
fi
