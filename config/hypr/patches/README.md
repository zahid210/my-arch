# Parche custom para hyprlock v0.9.8

Añade a `hyprlock v0.9.8` sin tocar PAM ni seguridad:
- `onclick = reveal_input` en `label` (`mato5`): clic o tecleo despliega la píldora en el mismo centro haciendo desaparecer `mato5` con crossfade sincronizado + expansión suave de ancho (estilo Dynamic Island).
- Repliegue suave tras `fade_timeout` de inactividad o al pulsar `Esc` con el campo vacío.
- Animación horizontal `shake` (7 pasos, 279 ms, igual a SDDM `mocha-minimal`) al fallar la contraseña.
- Shader OpenGL ES3 **Liquid Glass adaptativo** en `CPasswordInputField` (`LIQUIDGLASSFRAGSRC`): SDF de cápsula, muestreo directo de `CBackground::getBackdropTex()` con transformación UV verificada, refracción sutil en los bordes, blur local acotado de 9 taps + vibrancy y luminosidad adaptativa (oscuro/claro), sin borde ni contorno perimetral.

## Recompilar tras actualización de ABI (`hyprutils` / `hyprgraphics` / `hyprlang`)
```bash
~/.local/src/hyprlock-custom/rebuild.sh
```

## Reconstruir desde cero si se borró `~/.local/src/hyprlock-custom`
```bash
git clone --depth 1 --branch v0.9.8 https://github.com/hyprwm/hyprlock.git ~/.local/src/hyprlock-custom
git -C ~/.local/src/hyprlock-custom apply ~/.config/hypr/patches/hyprlock-0.9.8-reveal-morph-shake.patch
cmake -S ~/.local/src/hyprlock-custom -B ~/.local/src/hyprlock-custom/build -DCMAKE_BUILD_TYPE=Release
cmake --build ~/.local/src/hyprlock-custom/build -j "$(nproc)"
install -m 755 ~/.local/src/hyprlock-custom/build/hyprlock ~/.local/bin/hyprlock-custom
```
