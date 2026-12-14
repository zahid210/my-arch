# Tema Qt6 / Dolphin (`MochaGray`)

Paleta Negro mate / Carbón (`#121214` / `#0c0c0e` / `#1f1f23`) con acento gris neutro (`#a1a1aa` / `#d4d4d8`).

## Archivos que deben mantenerse sincronizados
Si cambias colores en el futuro, actualiza estos archivos juntos:
1. `colors/mocha-gray.conf` — paleta `QPalette` de `qt6ct`.
2. `qss/mocha-gray.qss` — hoja de estilos QSS de `qt6ct`.
3. `kdeglobals` — enlazado desde `~/.config/kdeglobals` para `KColorScheme` de KF6.
4. `MochaGray.colors` — copia limpia (solo `[General]` + `[Colors:*]`) que debe instalarse en `~/.local/share/color-schemes/MochaGray.colors` para `KColorSchemeManager` de Dolphin:
   ```bash
   mkdir -p ~/.local/share/color-schemes
   cp ~/.config/qt6ct/MochaGray.colors ~/.local/share/color-schemes/MochaGray.colors
   ```
