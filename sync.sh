#!/usr/bin/env bash
# Sincroniza las configuraciones actuales del sistema hacia este repositorio de respaldo.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

python3 - "$REPO_DIR" <<'PY'
import fnmatch, os, shutil, sys

repo_dir = sys.argv[1]
home = os.path.expanduser("~")

IGNORE_NAMES = {".git", "__pycache__"}
IGNORE_PATTERNS = ("*.pyc", "*.bak", "current.*")

def sync_dir(src, dst):
    if not os.path.isdir(src):
        return
    if os.path.exists(dst):
        shutil.rmtree(dst)

    def ignore(_dirpath, names):
        out = set()
        for n in names:
            if n in IGNORE_NAMES or any(fnmatch.fnmatch(n, p) for p in IGNORE_PATTERNS):
                out.add(n)
        return out

    shutil.copytree(src, dst, symlinks=True, ignore=ignore)

config_dirs = [
    "hypr", "waybar", "rofi", "mako", "gtk-3.0", "gtk-4.0", "qt6ct",
    "kitty", "sddm", "fastfetch", "neofetch", "fontconfig", "xdg-desktop-portal",
]
for d in config_dirs:
    sync_dir(os.path.join(home, ".config", d), os.path.join(repo_dir, "config", d))

sync_dir(os.path.join(home, ".local/share/icons/adwaita-gray"), os.path.join(repo_dir, "local/share/icons/adwaita-gray"))
sync_dir(os.path.join(home, ".local/share/dbus-1/services"), os.path.join(repo_dir, "local/share/dbus-1/services"))

sys_files = [
    ("/etc/sddm.conf.d/10-theme.conf", "system/etc/sddm.conf.d/10-theme.conf"),
    ("/usr/local/bin/sddm-set-wallpaper", "system/usr/local/bin/sddm-set-wallpaper"),
    ("/usr/share/xdg-desktop-portal/portals/hyprwallpaper.portal", "system/usr/share/xdg-desktop-portal/portals/hyprwallpaper.portal"),
]
for src, rel in sys_files:
    if os.path.isfile(src):
        dst = os.path.join(repo_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
PY

mkdir -p "$REPO_DIR/packages"
pacman -Qqen | sort > "$REPO_DIR/packages/pkglist-official.txt"
pacman -Qqem | sort > "$REPO_DIR/packages/pkglist-aur.txt"

echo "Sincronización completada en $REPO_DIR"
