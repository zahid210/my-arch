# my-arch

Respaldo completo de mi entorno **Arch Linux + Hyprland** con estética minimalista Liquid Glass / macOS y tipografía global `Inter`.

## Contenido

- `config/hypr/`: configuración modular Lua de Hyprland (`hyprland.lua`, `lua/*`), `hyprlock.conf`, `scripts/lock.sh`, portal de fondos de Nautilus y parche C++ de `hyprlock` (`patches/hyprlock-0.9.8-reveal-morph-shake.patch`).
- `config/waybar/`: barra superior continua estilo macOS (`28px`), módulo nativo de plan de energía (`custom/powerprofile`), dots redondos de workspaces, `dynamic-island.py` (waveform centrado de audio) y popups GTK3 de Wi-Fi y Bluetooth.
- `config/rofi/`: lanzador Liquid Glass sin bordes con lupa blanca vectorial (`icons/search.svg`).
- `config/mako/`: notificaciones Liquid Glass sin bordes (`border-radius=0`).
- `config/sddm/mocha-minimal/`: tema SDDM Qt6 gemelo de Hyprlock (con shader compilado `liquidglass.frag.qsb` y fuente `liquidglass.frag`).
- `config/{gtk-3.0,gtk-4.0,qt6ct,kitty,fontconfig,fastfetch,neofetch,xdg-desktop-portal}/`: tema oscuro grafito/plata, fuente `Inter` y `JetBrainsMono Nerd Font` en terminal.
- `local/share/`: tema de iconos grises `adwaita-gray` y servicio D-Bus del portal de fondos para Nautilus.
- `system/`: copias de referencia de `/etc/sddm.conf.d/10-theme.conf`, `/usr/local/bin/sddm-set-wallpaper` y `/usr/share/xdg-desktop-portal/portals/hyprwallpaper.portal`.
- `packages/`: listas de paquetes explícitos oficiales (`pkglist-official.txt`) y AUR/locales (`pkglist-aur.txt`).

## Actualizar este respaldo

```bash
~/Dev/my-arch/sync.sh
cd ~/Dev/my-arch
git status
git add -A && git commit -m "Actualizar respaldo dotfiles" && git push
```

## Restauración básica en un Arch nuevo

1. **Instalar paquetes oficiales:**
   ```bash
   sudo pacman -S --needed - < packages/pkglist-official.txt
   ```
2. **Copiar configuraciones de usuario:**
   ```bash
   cp -a config/* ~/.config/
   mkdir -p ~/.local/share/icons ~/.local/share/dbus-1/services
   cp -a local/share/icons/adwaita-gray ~/.local/share/icons/
   cp -a local/share/dbus-1/services/* ~/.local/share/dbus-1/services/
   gsettings set org.gnome.desktop.interface font-name 'Inter 11'
   gsettings set org.gnome.desktop.interface document-font-name 'Inter 12'
   gsettings set org.gnome.desktop.interface icon-theme 'adwaita-gray'
   gsettings set org.gnome.desktop.interface cursor-theme 'capitaine-cursors'
   gsettings set org.gnome.desktop.interface cursor-size 24
   gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
   ```
3. **Compilar `hyprlock-custom` con el parche Liquid Glass + morphing + shake:**
   Ver instrucciones exactas en `config/hypr/patches/README.md`.
4. **Instalar tema SDDM `mocha-minimal` y archivos de sistema:**
   ```bash
   sudo mkdir -p /usr/share/sddm/themes/mocha-minimal /etc/sddm.conf.d
   sudo cp -a config/sddm/mocha-minimal/* /usr/share/sddm/themes/mocha-minimal/
   sudo chown -R root:root /usr/share/sddm/themes/mocha-minimal
   sudo chmod 755 /usr/share/sddm/themes/mocha-minimal
   sudo chmod 644 /usr/share/sddm/themes/mocha-minimal/*
   sudo install -o root -g root -m 644 system/etc/sddm.conf.d/10-theme.conf /etc/sddm.conf.d/10-theme.conf
   sudo install -o root -g root -m 755 system/usr/local/bin/sddm-set-wallpaper /usr/local/bin/sddm-set-wallpaper
   sudo install -o root -g root -m 644 system/usr/share/xdg-desktop-portal/portals/hyprwallpaper.portal /usr/share/xdg-desktop-portal/portals/hyprwallpaper.portal
   ```
