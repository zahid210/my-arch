#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4  qt_Matrix;
    float qt_Opacity;
    vec2  pillSize;
    vec4  pillRect;
    vec2  rootSize;
    vec4  tintColor;
};

layout(binding = 1) uniform sampler2D bgSource;

vec2 pxToBgUV(vec2 px) {
    vec2 uv = px / max(rootSize, vec2(1.0));
    return clamp(uv, vec2(0.001), vec2(0.999));
}

float sdRoundedBox(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + vec2(r);
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void main() {
    vec2 halfSize = pillSize * 0.5;
    vec2 localPx  = qt_TexCoord0 * pillSize;
    vec2 p        = localPx - halfSize;
    float r       = min(halfSize.x, halfSize.y);

    float sdf       = sdRoundedBox(p, halfSize, r);
    float shapeMask = 1.0 - smoothstep(-0.75, 0.75, sdf);
    if (shapeMask <= 0.001)
        discard;

    // Normal analítica del contorno de la cápsula
    vec2 q    = abs(p) - (halfSize - vec2(r));
    vec2 sgn  = vec2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0);
    vec2 nRaw = (q.x > 0.0 && q.y > 0.0) ? (q * sgn)
              : (q.x > q.y ? vec2(sgn.x, 0.0) : vec2(0.0, sgn.y));
    vec2 normal = normalize(nRaw + vec2(1e-5, 0.0));

    // Coordenada real en pantalla (sigue en vivo la expansión de ancho y el shake)
    vec2 screenPx = pillRect.xy + localPx;
    vec2 centerPx = pillRect.xy + halfSize;

    // Refracción óptica sutil solo cerca del perímetro de la cápsula
    float edgeBand        = 1.0 - smoothstep(0.0, 11.0, -sdf);
    float refractStrength = edgeBand * edgeBand * 6.5;
    vec2  samplePx        = screenPx - normal * refractStrength;

    // Desenfoque local compacto (9 muestras solo dentro de la píldora)
    const float blurR = 4.5;
    vec3 bg = texture(bgSource, pxToBgUV(samplePx)).rgb * 0.24;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2( blurR,  0.0))).rgb * 0.11;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2(-blurR,  0.0))).rgb * 0.11;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2( 0.0,  blurR))).rgb * 0.11;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2( 0.0, -blurR))).rgb * 0.11;
    float diag = blurR * 0.7071;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2( diag,  diag))).rgb * 0.08;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2(-diag,  diag))).rgb * 0.08;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2( diag, -diag))).rgb * 0.08;
    bg += texture(bgSource, pxToBgUV(samplePx + vec2(-diag, -diag))).rgb * 0.08;

    // Luminancia local + referencia suave del centro
    vec3 centerSample = texture(bgSource, pxToBgUV(centerPx)).rgb;
    float localLum    = dot(bg, vec3(0.299, 0.587, 0.114));
    float centerLum   = dot(centerSample, vec3(0.299, 0.587, 0.114));
    float avgLum      = mix(localLum, centerLum, 0.45);

    // Vibrancy / saturación local (1.55x)
    vec3 glass = mix(vec3(localLum), bg, 1.55);
    glass      = clamp(glass, 0.0, 1.0);

    // Material adaptativo sin borde (idéntico a hyprlock-custom)
    float darkness   = 1.0 - smoothstep(0.08, 0.52, avgLum);
    float brightness = smoothstep(0.42, 0.86, avgLum);

    float tintAlpha = mix(tintColor.a * 0.55, min(0.58, tintColor.a + 0.20), brightness);
    glass           = mix(glass, tintColor.rgb, tintAlpha);
    glass          += vec3(0.10, 0.105, 0.115) * darkness * 0.52;

    vec3 finalCol = clamp(glass, 0.0, 1.0);
    float outA    = shapeMask * qt_Opacity;

    fragColor = vec4(finalCol * outA, outA);
}
