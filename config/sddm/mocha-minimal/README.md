# Tema SDDM: `mocha-minimal` (Qt6 nativo)

Tema QML propio, minimalista y ligero (sin blur pesado en Xorg), versionado en `~/.config/sddm/`.

## Cambiar el fondo de pantalla
El usuario `sddm` no tiene permisos para leer `/home/mato5`, así que la imagen debe vivir **dentro** de la carpeta del tema:
1. Copia tu nueva imagen a `~/.config/sddm/mocha-minimal/<nombre>.jpg`.
2. Actualiza `background=<nombre>.jpg` en `~/.config/sddm/mocha-minimal/theme.conf`.
3. Vuelve a instalar el tema en `/usr/share/sddm/themes/mocha-minimal/` con permisos legibles por `sddm`:
   ```bash
   sudo cp -r ~/.config/sddm/mocha-minimal /usr/share/sddm/themes/
   sudo chmod -R a+rX /usr/share/sddm/themes/mocha-minimal
   ```

## Cambiar el acento (gris neutro <-> mauve)
Edita `accent` y `accent2` en `theme.conf` (`#a1a1aa` / `#d4d4d8` para gris neutro, o `#cba6f7` / `#b4befe` para mauve) y vuelve a copiar el tema a `/usr/share/sddm/themes/mocha-minimal/`.

## Previsualizar (solo aspecto; NO valida login real)
```bash
sddm-greeter-qt6 --test-mode --theme ~/.config/sddm/mocha-minimal
```

## Recuperación de emergencia desde TTY (`Ctrl+Alt+F3`)
Si el tema fallara al iniciar sesión, entra a TTY (`Ctrl+Alt+F3`), inicia sesión con `mato5` y vuelve al tema por defecto de SDDM:
```bash
sudo rm -f /etc/sddm.conf.d/10-theme.conf
```
Luego reinicia SDDM o el equipo (`sudo systemctl reboot`).
