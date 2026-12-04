#version 140
// Das Einhorn: Wolkenbühne (uSceneTex) mit EINEM Einhorn in 32 Gesten (uHeadTex 8x4 à 256x288, gleiche Lage in jeder
// Zelle) bei uFrame (x, y, Breite); Geste uHeadA -> uHeadB mit uHeadMix, Hüpfer uHeadPop. Feste Figur (kein Hologramm):
// der Hals löst sich unten in Wolkenflausch auf, die bunten Pixel (Mähne) drehen den Farbton mit uHue, Weiß bleibt weiß,
// das Horn (uHorn, Kopf-Einheiten) bleibt golden und glitzert mit den Höhen. Kostüm uMaskTex (8x2 à 256) auf dem Kopf
// (uMaskP = Index, Einblendung, Alter; uMaskFit = dx, dy, Größe in Kopf-Einheiten; statt Kostüm auch ein Gesicht der
// Crew aus uCrewTex, siehe uCrewP/uCrewQ/uCrewFit), Wackeln/Nicken uWobble (Kostüm,
// Beat-Nicken, Puls). Acht Luftballons (uBalloons: x erster, x letzter, y, Radius) in Regenbogenfarben = Spektrum
// (uBands0/1: Größe und Höhe), platzen und wachsen nach (uPopT). Scheinwerfer der Bühne und die Lichterkette
// (uGarland = y, Durchhang; 0 = aus) springen je Beat (uStep, uStepPhase). Regenbogenrülpser: sieben Bänder als Bogen aus dem Maul uMouth solange uBurpT >= 0 (Seite uBurpDir),
// Süßigkeiten uGarb0..15 (x, y in Kopf-Einheiten, Zelle aus uGarbTex 8x2 à 128, Drehung; Hüllrechteck uGarbBox).
// Singen uSingT (Noten steigen auf), Küsschen uKissT (Herzen), Konfetti uBurstT, Stille = Schlaf (uAwake: Bühne dunkel).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uHeadTex, uMaskTex, uGarbTex, uCrewTex;
uniform vec2 uSceneSize, uHeadSize, uMaskSize, uGarbSize, uCrewSize, uMouth, uHorn, uGarland;
uniform vec3 uFrame, uMaskFit, uWobble, uCrewFit;
uniform vec4 uMaskP, uBalloons, uBands0, uBands1, uGarbBox, uCrewP, uCrewQ;
uniform vec4 uGarb0, uGarb1, uGarb2, uGarb3, uGarb4, uGarb5, uGarb6, uGarb7, uGarb8, uGarb9, uGarb10, uGarb11, uGarb12, uGarb13, uGarb14, uGarb15;
uniform float uSeed, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uStep, uStepPhase, uFlash, uBurstT, uPopT, uAwake;
uniform float uHeadA, uHeadB, uHeadMix, uHeadPop, uHue, uSingT, uKissT, uFast, uZoom, uBurpT, uBurpDir, uNGarb;
const float PI = 3.14159265;
const vec2 HCELL = vec2(256.0, 288.0);   // Gesten-Zelle

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec3 hueShift(vec3 c, float a) { const vec3 k = vec3(0.57735); float cs = cos(a), sn = sin(a); return c * cs + cross(k, c) * sn + k * dot(k, c) * (1.0 - cs); }
vec3 hsv(float h, float s, float v) { vec3 k = clamp(abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, 0.0, 1.0); return v * mix(vec3(1.0), k, s); }
vec3 rainbow7(float i) { return hsv(i / 7.0 * 0.82, 0.85, 1.0); }      // 0 Rot .. 6 Violett
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
vec3 scene(vec2 uv) { return bilin(uSceneTex, clamp(uv, 0.0, 1.0) * uSceneSize, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb; }
// Gesten-Zelle: d in -1..1 über die Zelle (256x288), 8x4 (Bild steht im Speicher auf dem Kopf)
vec4 headCell(float idx, vec2 d) {
    float rows = max(1.0, floor(uHeadSize.y / HCELL.y + 0.5));
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * HCELL.x, (rows - 1.0 - ri) * HCELL.y);
    return bilin(uHeadTex, lo + (d * 0.5 + 0.5) * HCELL, uHeadSize, lo, lo + HCELL - 1.0);
}
vec4 headPair(vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    if (uHeadMix >= 0.999 || uHeadA == uHeadB) return headCell(uHeadB, d);
    return mix(headCell(uHeadA, d), headCell(uHeadB, d), uHeadMix);
}
vec4 maskCell(float idx, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 256.0, (1.0 - ri) * 256.0);
    return bilin(uMaskTex, lo + (d * 0.5 + 0.5) * 256.0, uMaskSize, lo, lo + 255.0);
}
// Crew-Gesicht (crew_heads.png: 4 Spalten = Ausdruck, uCrewQ.x Reihen = Mitglied; Zelle = Spalte + 4 * Reihe)
vec4 crewCell(float idx, vec2 d) {
    float rows = max(1.0, uCrewQ.x);
    vec2 cs = uCrewSize / vec2(4.0, rows);
    float ci = mod(idx, 4.0), ri = floor(idx / 4.0);
    vec2 lo = vec2(ci * cs.x, (rows - 1.0 - ri) * cs.y);
    return bilin(uCrewTex, lo + (d * 0.5 + 0.5) * cs, uCrewSize, lo, lo + cs - 1.0);
}
vec4 garbCell(float idx, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 128.0, (1.0 - ri) * 128.0);
    return bilin(uGarbTex, lo + (d * 0.5 + 0.5) * 128.0, uGarbSize, lo, lo + 127.0);
}
vec4 garbAt(int i) {
    if (i == 0) return uGarb0; if (i == 1) return uGarb1; if (i == 2) return uGarb2; if (i == 3) return uGarb3;
    if (i == 4) return uGarb4; if (i == 5) return uGarb5; if (i == 6) return uGarb6; if (i == 7) return uGarb7;
    if (i == 8) return uGarb8; if (i == 9) return uGarb9; if (i == 10) return uGarb10; if (i == 11) return uGarb11;
    if (i == 12) return uGarb12; if (i == 13) return uGarb13; if (i == 14) return uGarb14; return uGarb15;
}
float bandAt(int i) { return i < 4 ? uBands0[i] : uBands1[i - 4]; }
// Herz: q um die Mitte, etwa -1..1; > 0 innen
float heart(vec2 q) {
    q.y += 0.25;
    float a = atan(q.x, q.y) / PI, r = length(q), h = abs(a);
    float d = (13.0 * h - 22.0 * h * h + 10.0 * h * h * h) / (6.0 - 5.0 * h);
    return smoothstep(-0.06, 0.06, d - r);
}
float segDist(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)); }
// Note (Achtel): q etwa -1..1; Kopf unten links, Hals, Fähnchen
float note(vec2 q) {
    vec2 hq = rot(0.45) * (q - vec2(-0.12, -0.55));
    float head = smoothstep(1.0, 0.8, length(hq / vec2(0.36, 0.25)));
    float stem = smoothstep(0.07, 0.04, segDist(q, vec2(0.18, -0.5), vec2(0.18, 0.75)));
    float flag = smoothstep(0.09, 0.05, segDist(q, vec2(0.18, 0.75), vec2(0.55, 0.35)));
    return max(head, max(stem, flag));
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    vec2 fr = uFrame.xy;
    vec2 uv = mix(vUv, fr + vec2(0.0, 0.03) + (vUv - fr - vec2(0.0, 0.03)) / 1.9, uZoom);
    uv += vec2(0.0012 * sin(t * 0.27), 0.0008 * cos(t * 0.19));
    vec2 pa = uv * vec2(aspect, 1.0);                                   // Bildpunkt in Höhen-Einheiten
    vec3 col = scene(uv);
    vec3 plate = col;
    float lum = max(plate.r, max(plate.g, plate.b));
    float sat = lum - min(plate.r, min(plate.g, plate.b));
    float night = 1.0 - uAwake;                                         // Schlaf: Bühne dunkel und bläulich
    col *= mix(vec3(1.0), vec3(0.22, 0.26, 0.5), night * 0.85);
    // ---- Lichterkette über der Bühne (im Shader: fünf Bögen à sechs Birnen bei uGarland = y, Durchhang): Lauflicht mit dem Beat
    if (uGarland.x > 0.0 && abs(uv.y - uGarland.x + uGarland.y * 0.5) < uGarland.y * 0.5 + 0.045) {
        float gx = uv.x * 5.0;
        float sw = floor(gx), gu = fract(gx);
        float wy = uGarland.x - uGarland.y * 4.0 * gu * (1.0 - gu);
        col = mix(col, vec3(0.25, 0.15, 0.3), smoothstep(0.003, 0.001, abs(uv.y - wy)) * 0.6);      // Kabel
        float bi = floor(gu * 6.0);
        float bu = (bi + 0.5) / 6.0;
        vec2 bp = vec2((sw + bu) / 5.0, uGarland.x - uGarland.y * 4.0 * bu * (1.0 - bu) - 0.012);
        float bd = length((uv - bp) * vec2(aspect, 1.0));
        float gi = sw * 6.0 + bi;
        float on = (mod(gi + uStep, 4.0) < 1.0 ? 1.0 - 0.5 * uStepPhase : 0.0);
        float lvl = (0.25 + 0.75 * on + 0.5 * uFlash + 0.2 * uBassS) * (0.25 + 0.75 * live) * (1.0 - 0.6 * night);
        vec3 bc = hsv(gi / 7.0 + uHue * 0.16, 0.75, 1.0);
        col = mix(col, bc * (0.45 + 0.75 * lvl) + vec3(0.5) * smoothstep(0.006, 0.0, length((uv - bp - vec2(-0.002, 0.004)) * vec2(aspect, 1.0))),
                  smoothstep(0.011, 0.009, bd));
        col += bc * smoothstep(0.05, 0.0, bd) * lvl * 0.55;
    }
    // ---- Scheinwerfer: vier Kegel von oben auf das Einhorn, der Kegel des Beat-Schritts leuchtet auf
    for (int j = 0; j < 4; j++) {
        float fj = float(j);
        vec2 src = vec2((0.14 + 0.24 * fj) * aspect, 1.1);
        float swing = sin(t * (0.6 + 1.4 * uFast) + fj * 1.7 + uSeed) * (0.1 + 0.25 * uEnergy);
        vec2 tgt = vec2((fr.x + swing) * aspect, fr.y - 0.1 + 0.08 * cos(t * 0.5 + fj));
        vec2 dir = normalize(tgt - src);
        vec2 rel = pa - src;
        float along = dot(rel, dir);
        float perp = abs(rel.x * dir.y - rel.y * dir.x);
        float wid = 0.03 + 0.2 * along;
        float cone = smoothstep(wid, wid * 0.2, perp) * smoothstep(0.0, 0.2, along) * exp(max(-along * 1.1, -60.0));
        float on = (fj == mod(uStep, 4.0) ? 1.0 - 0.7 * uStepPhase : 0.0);
        vec3 sc = hsv(fj * 0.25 + uHue * 0.16 + 0.05, 0.55, 1.0);
        col += sc * cone * (0.07 + 0.1 * uBassS + 0.3 * on + 0.15 * uFast * uBeatPulse) * live * uAwake;
    }
    col += vec3(0.5, 0.6, 1.0) * smoothstep(0.6, 0.0, length((uv - fr) * vec2(aspect, 1.0))) * 0.12 * night;   // Mondlicht im Schlaf

    // ---- Kopf-Raum: d = -1..1 über die Zelle; atmen (Bass), nicken (Beat), Hüpfer beim Gestenwechsel, Kostüm-Wackeln
    float breathe = 1.0 + 0.04 * uBassS * live + 0.02 * uBeatPulse + 0.07 * uHeadPop;
    float w = uFrame.z * aspect * 0.5 * breathe;
    vec2 wh = vec2(w, w * HCELL.y / HCELL.x);
    vec2 d = (uv - fr) * vec2(aspect, 1.0) / wh;
    d.y -= 0.05 * (breathe - 1.0) * 10.0 * 0.2;                         // wächst nach oben, die Füße bleiben
    d.y += 0.012 * sin(t * 1.1) + 0.05 * uWobble.y * uAwake - 0.06 * uHeadPop;
    d = rot(0.035 * sin(t * 0.9 + uSeed) * (0.3 + uMidS) * uAwake) * d;  // Mitten: Kopf wiegt sich
    float wob = uWobble.x;
    if (wob > 0.001) {
        d += vec2(0.035 * sin(t * 31.0), 0.02 * cos(t * 23.0)) * wob;
        d = rot(0.1 * wob * sin(t * 19.0)) * d;
    }
    vec2 dHead = d;
    // ---- Lichtschein hinter dem Einhorn in der Mähnenfarbe (Bass)
    {
        float r = length(d * vec2(1.0, 0.9) - vec2(0.0, 0.05));
        vec3 hc = hsv(uHue * 0.16 + 0.9, 0.5, 1.0);
        col += hc * smoothstep(1.5, 0.2, r) * (0.1 + 0.3 * uBassS + 0.25 * uFlash) * uAwake * live;
        float rays = 0.5 + 0.5 * sin(atan(d.y, d.x) * 12.0 + t * 0.6);
        col += hc * rays * smoothstep(1.7, 0.4, r) * smoothstep(0.3, 0.9, r) * 0.08 * (0.3 + uEnergy) * uAwake * live;
    }
    // ---- Das Einhorn: feste Figur. Bunte Pixel (Mähne) drehen den Farbton, Weiß bleibt, das Horn bleibt golden
    if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
        vec2 ds = d;
        ds.x += 0.018 * sin(d.y * 9.0 + t * 3.0) * smoothstep(0.3, 0.9, abs(d.x)) * (0.3 + uMidS) * uAwake;   // Mähne weht am Rand
        vec4 hm = headPair(ds);
        if (hm.a > 0.003) {
            float hl = max(hm.r, max(hm.g, hm.b));
            float hs = hl - min(hm.r, min(hm.g, hm.b));
            float hornK = smoothstep(1.0, 0.6, length((d - uHorn + vec2(0.0, 0.25)) / vec2(0.2, 0.42)));
            float colored = smoothstep(0.22, 0.48, hs) * (1.0 - hornK);
            hm.rgb = mix(hm.rgb, hueShift(hm.rgb, 0.3 * sin(uHue)), colored);   // nur ein Schimmer: Wangen bleiben rosa, das Horn gold
            hm.rgb *= 1.0 + colored * (0.15 * uBeatPulse + 0.25 * uFlash);                // Mähne leuchtet im Takt
            hm.rgb = mix(hm.rgb, hm.rgb * vec3(0.35, 0.4, 0.7), night * 0.8);             // Schlaf: im Dunkeln
            hm.rgb += hm.rgb * 0.25 * uFlash;
            float fade = smoothstep(-0.95, -0.5, d.y + 0.06 * noise(vec2(d.x * 6.0, t * 0.4)));   // Hals läuft unten aus
            col = mix(col, hm.rgb, hm.a * fade);
        }
    }
    // ---- Kostüm: sitzt auf dem Kopf, fällt von oben auf, wackelt je Beat
    if (uMaskP.y > 0.01) {
        float k = uMaskP.y;
        vec2 md = (d - uMaskFit.xy - vec2(0.0, (1.0 - k) * 0.9)) / uMaskFit.z;
        md = rot(0.12 * uWobble.z * sin(uMaskP.x * 3.0 + floor(t * 2.0))) * md;          // schief je Beat
        md.y -= 0.06 * uWobble.z;
        vec4 mk = maskCell(uMaskP.x, md);
        float settle = exp(max(-uMaskP.z * 2.5, -60.0));                                 // beim Aufsetzen aufblitzen
        mk.rgb *= 1.0 + 0.7 * settle + 0.15 * uBeatPulse;
        mk.rgb = mix(mk.rgb, mk.rgb * vec3(0.35, 0.4, 0.7), night * 0.8);
        col = mix(col, mk.rgb, mk.a * smoothstep(0.0, 0.6, k));
    }
    // ---- Crew: das Einhorn trägt das Gesicht eines Kumpels als Maske (uCrewP = Zelle A, Zelle B, Mischung, Einblendung;
    //      uCrewQ = Reihen, Alter seit dem Wechsel, Reihe, Alter seit dem Aufsetzen; uCrewFit = dx, dy, halbe Breite).
    //      Fällt von oben auf, wackelt je Beat, Pop und Lichtring bei jedem Wechsel; Horn und Mähne bleiben frei.
    if (uCrewP.w > 0.01) {
        float k = uCrewP.w;
        float popc = exp(max(-uCrewQ.y * 6.0, -60.0));
        vec2 md = d - uCrewFit.xy - vec2(0.0, (1.0 - k) * 0.9);
        md.y *= HCELL.y / HCELL.x;                                                       // Zelle ist quadratisch
        md /= uCrewFit.z * (1.0 + 0.16 * popc + 0.03 * uBeatPulse);
        md = rot(0.1 * uWobble.z * sin(uCrewQ.z * 3.0 + floor(t * 2.0))) * md;           // schief je Beat
        md.y -= 0.05 * uWobble.z;
        if (abs(md.x) < 1.0 && abs(md.y) < 1.0) {
            vec4 mk = crewCell(uCrewP.y, md);
            if (uCrewP.z < 0.999 && uCrewP.x != uCrewP.y) mk = mix(crewCell(uCrewP.x, md), mk, uCrewP.z);
            if (mk.a > 0.003) {
                mk.rgb *= 1.0 + 0.4 * popc + 0.1 * uBeatPulse + 0.2 * uFlash;
                mk.rgb = mix(mk.rgb, mk.rgb * vec3(0.35, 0.4, 0.7), night * 0.8);
                col = mix(col, mk.rgb, smoothstep(0.05, 0.75, mk.a) * smoothstep(0.0, 0.6, k));
            }
        }
        float rr = length(md);
        if (popc > 0.02 && rr < 2.2) {                                                   // Lichtring beim Wechsel
            float ring = smoothstep(0.22, 0.0, abs(rr - (0.7 + 1.2 * (1.0 - popc))));
            col += hsv(uCrewQ.z * 0.21 + 0.9, 0.45, 1.0) * ring * popc * 0.55 * k;
        }
    }
    // ---- Wolkenflausch vor dem Halsansatz (der Hals verschwindet in der Wolke)
    {
        float bump = 0.1 * abs(sin(d.x * 3.3 + 0.6)) + 0.07 * abs(sin(d.x * 7.1 + 2.0 + 0.3 * sin(t * 0.4))) + 0.06 * noise(vec2(d.x * 4.0 + t * 0.15, 1.7));
        float top = -0.84 + bump - 0.12 * sq(d.x);
        float fl = smoothstep(top + 0.05, top - 0.04, d.y) * smoothstep(1.45, 0.8, abs(d.x)) * smoothstep(-1.75, -1.15, d.y);
        vec3 fc = mix(vec3(0.93, 0.9, 0.98), vec3(1.0), smoothstep(top - 0.25, top, d.y));
        fc += hsv(uHue * 0.16 + 0.9, 0.4, 1.0) * 0.08 * uBassS;
        fc *= mix(vec3(1.0), vec3(0.3, 0.35, 0.62), night * 0.85);
        col = mix(col, fc, fl * 0.92);
    }
    // ---- Acht Luftballons = Spektrum: Größe und Höhe mit dem Band, schaukeln, hüpfen auf den Beat, platzen beim Drop
    if (uv.y < uBalloons.z + 0.45) {
        for (int i = 0; i < 8; i++) {
            float fi = float(i);
            float band = bandAt(i);
            float grow = 1.0, popK = 0.0, ti = -1.0;
            if (uPopT >= 0.0) {
                ti = uPopT - 0.07 * fi;
                if (ti >= 0.0) { grow = smoothstep(0.9, 2.6, ti); popK = 1.0; }
            }
            float bx = mix(uBalloons.x, uBalloons.y, fi / 7.0);
            float arc = abs(fi - 3.5) / 3.5;                                              // außen höher, in der Mitte tiefer
            float sway = sin(t * 1.3 + fi * 1.9) * (0.006 + 0.01 * band);
            float hop = uBeatPulse * (mod(fi + uStep, 2.0) < 1.0 ? 0.02 : 0.008);
            vec2 c = vec2(bx + sway, uBalloons.z + 0.1 * arc + 0.13 * band + hop + 0.008 * sin(t * 0.9 + fi));
            float R = uBalloons.w * (0.8 + 0.85 * band) * (0.3 + 0.7 * grow);
            vec3 bc = hsv(fi / 8.0 + 0.0, 0.85, 1.0);
            bc *= mix(vec3(1.0), vec3(0.3, 0.35, 0.6), night * 0.8);
            vec2 q = (uv - c) * vec2(aspect, 1.0);
            // Schnur vom Knoten zum Boden
            vec2 knot = c - vec2(0.0, R * 1.18);
            if (uv.y < knot.y && uv.y > 0.0 && grow > 0.02) {
                float k = uv.y / max(knot.y, 0.001);
                float sx = mix(bx, knot.x, k * k) + 0.004 * sin(uv.y * 38.0 + t * 2.0 + fi) * (1.0 - k);
                float line = smoothstep(0.0022, 0.0006, abs(uv.x - sx) * aspect);
                col = mix(col, vec3(0.95, 0.93, 1.0) * (1.0 - 0.6 * night), line * 0.75);
            }
            if (abs(q.x) < R * 1.6 && abs(q.y) < R * 1.8 && grow > 0.02) {
                vec2 e = q / vec2(R, R * 1.14);
                e.x *= 1.0 + 0.22 * smoothstep(0.2, -1.0, e.y);                           // unten schmaler (Tropfenform)
                float r = length(e);
                float body = smoothstep(1.0, 0.94, r);
                vec2 kq = (q - vec2(0.0, -R * 1.16)) / (R * 0.14);
                float knotM = smoothstep(1.0, 0.6, abs(kq.x) + max(-kq.y, kq.y * 0.6));  // Knoten
                vec3 shade = bc * (0.55 + 0.45 * smoothstep(1.0, 0.0, r)) ;
                shade = mix(shade, bc * 0.45, smoothstep(0.55, 1.0, r) * 0.6);            // Rand dunkler
                float hi = smoothstep(0.34, 0.0, length(e - vec2(-0.36, 0.42)));          // Glanzlicht oben links
                float hi2 = smoothstep(0.16, 0.0, length(e - vec2(0.42, -0.5))) * 0.35;   // Reflex unten rechts
                shade += vec3(1.0) * (hi * 0.85 + hi2) * (1.0 - 0.6 * night);
                shade *= 1.0 + 0.5 * band * uBeatPulse + 0.3 * uFlash;
                col = mix(col, bc * 0.5, knotM * 0.95);
                col = mix(col, shade, body * 0.93);
            }
            if (popK > 0.0 && ti < 0.7) {                                                 // Platzen: Blitz und Fetzen
                float pr = length(q);
                float flashK = exp(max(-ti * 14.0, -60.0));
                col += bc * smoothstep(uBalloons.w * 2.2, 0.0, pr) * flashK * 1.6;
                float ang = atan(q.y, q.x);
                float shred = step(0.72, fract(ang * 1.9 + fi)) * smoothstep(0.012, 0.0, abs(pr - (0.02 + ti * 0.22)));
                col = mix(col, bc, shred * (1.0 - ti / 0.7));
            }
        }
    }
    // ---- Horn glitzert (Höhen): Sternfunken um die Hornspitze, Glitzerstaub über der Figur
    {
        vec2 hp = dHead - uHorn;
        if (abs(hp.x) < 0.75 && abs(hp.y) < 0.75) {
            for (int k = 0; k < 10; k++) {
                float fk = float(k);
                float h1 = hash12(vec2(fk, 61.0)), h2 = hash12(vec2(fk, 67.0)), h3 = hash12(vec2(fk, 71.0));
                float ph = fract(t * (0.5 + h3) + h1);
                vec2 sp = vec2(cos(h1 * 6.28 + t * 0.3), sin(h1 * 6.28 + t * 0.3)) * (0.08 + 0.45 * h2 * (0.4 + 0.6 * ph));
                vec2 q = (hp - sp) / (0.05 + 0.07 * h3);
                float star = smoothstep(1.0, 0.0, length(q)) * max(0.0, 1.0 - 9.0 * abs(q.x * q.y)) + smoothstep(0.35, 0.0, length(q));
                float tw = sin(ph * PI) * step(0.6 - 0.75 * uHighS, h3);
                col += mix(vec3(1.0, 0.95, 0.7), hsv(h1 + uHue * 0.16, 0.5, 1.0), 0.4) * star * tw * (0.25 + 1.6 * uHighS) * uAwake * live;
            }
        }
        vec2 dg = uv * vec2(110.0, 62.0);                                                 // Glitzerstaub: weiche Punkte, funkeln
        vec2 dc = floor(dg);
        float dh = hash12(dc + floor(t * 5.0 + hash12(dc) * 7.0));
        float dust = step(0.975 - 0.03 * uHighS, dh) * smoothstep(0.45, 0.05, length(fract(dg) - 0.5));
        col += vec3(1.0, 0.92, 1.0) * dust * (0.15 + 1.1 * uHighS) * smoothstep(1.5, 0.4, length(dHead)) * live * uAwake;
    }
    // ---- Regenbogenrülpser: sieben Farbbänder im Bogen aus dem Maul, vorne eine Glitzerwolke
    if (uBurpT >= 0.0) {
        vec2 rel = dHead - uMouth;
        if (rel.y < 0.75 && rel.x * uBurpDir > -0.6 && rel.x * uBurpDir < 2.3) {
            float len = min(1.7, uBurpT * 1.9);
            float s0 = max(0.0, (uBurpT - 2.6) * 2.4);                                    // am Ende löst er sich vom Maul
            if (s0 < len) {
                float best = 9.0, bs = 0.0;
                vec2 bp = uMouth;
                for (int i = 0; i <= 27; i++) {
                    float ss = mix(s0, len, float(i) / 27.0);
                    vec2 p = uMouth + vec2(uBurpDir * 0.95 * ss, 0.8 * ss - 1.3 * ss * ss);
                    float dd = length(dHead - p);
                    if (dd < best) { best = dd; bs = ss; bp = p; }
                }
                vec2 tg = normalize(vec2(uBurpDir * 0.95, 0.8 - 2.6 * bs));
                vec2 nrm = vec2(-tg.y, tg.x) * uBurpDir;                                  // zeigt zur Außenseite des Bogens
                vec2 dl = dHead - bp;
                float sd = dot(dl, nrm), al = dot(dl, tg);
                float thick = (0.085 + 0.2 * bs) * (1.0 + 0.07 * sin(bs * 14.0 - t * 16.0));
                float capK = (bs <= s0 + 0.001 || bs >= len - 0.001) ? length(vec2(sd, al * 1.0)) : abs(sd);
                float inside = smoothstep(thick, thick * 0.88, capK);
                float bf = clamp(0.5 - sd / thick * 0.5, 0.0, 0.999) * 7.0;               // 0 = außen (Rot) .. 7 innen (Violett)
                vec3 rc = rainbow7(floor(bf));
                rc *= 0.82 + 0.25 * sin(fract(bf) * PI);                                  // Wulst je Band
                rc += vec3(1.0) * step(0.965, hash12(floor(dHead * 70.0) + floor(t * 12.0))) * 0.6;   // Glitzer
                col = mix(col, rc, inside * 0.96);
                col += rc * smoothstep(thick * 2.2, thick, capK) * 0.18 * (1.0 - inside);
                vec2 tip = uMouth + vec2(uBurpDir * 0.95 * len, 0.8 * len - 1.3 * len * len);   // Glitzerwolke an der Spitze
                float puff = smoothstep(0.4, 0.0, length(dHead - tip)) * step(uBurpT, 1.0);
                col += vec3(1.0, 0.95, 0.8) * puff * (0.3 + 0.7 * step(0.8, hash12(floor(dHead * 40.0) + floor(t * 20.0))));
            }
        }
    }
    // ---- Süßigkeiten aus dem Maul (Teilchen mit Schwerkraft, nur im Hüllrechteck)
    if (uNGarb > 0.5 && dHead.x > uGarbBox.x && dHead.x < uGarbBox.z && dHead.y > uGarbBox.y && dHead.y < uGarbBox.w) {
        for (int i = 0; i < 16; i++) {
            if (float(i) >= uNGarb) break;
            vec4 g = garbAt(i);
            vec2 gd = dHead - g.xy;
            if (g.y < -50.0 || abs(gd.x) > 0.24 || abs(gd.y) > 0.24) continue;
            vec4 gc = garbCell(g.z, rot(-g.w) * gd / 0.16);
            col = mix(col, gc.rgb * (1.05 + 0.25 * uBeatPulse), gc.a * 0.97);
        }
    }
    // ---- Singen: Noten steigen vom Maul auf
    if (uSingT >= 0.0) {
        float fadeAll = min(1.0, uSingT * 2.0) * smoothstep(6.0, 5.0, uSingT);
        for (int k = 0; k < 8; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 81.0)), h2 = hash12(vec2(fk, 83.0));
            float life = fract(uSingT * (0.32 + 0.12 * h2) + fk / 8.0);
            float side = (mod(fk, 2.0) < 1.0 ? -1.0 : 1.0);
            vec2 p = uMouth + vec2(side * (0.25 + 0.75 * h1) * life + 0.12 * sin(life * 7.0 + fk), 0.1 + 1.75 * life);
            float sz = 0.11 + 0.08 * h2 + 0.05 * uBeatPulse;
            vec2 q = rot(0.3 * sin(life * 9.0 + fk)) * (dHead - p) / sz;
            if (abs(q.x) > 1.2 || abs(q.y) > 1.2) continue;
            float a = sin(life * PI) * fadeAll;
            float halo = note(q * 0.86);
            float nt = note(q);
            col = mix(col, vec3(1.0), halo * a * 0.9);                                    // weißer Rand, damit die Note steht
            col = mix(col, hsv(fk / 8.0 + uHue * 0.16, 0.85, 0.95), nt * a);
        }
    }
    // ---- Küsschen: Herzen fliegen vom Maul auf den Betrachter zu
    if (uKissT >= 0.0) {
        for (int k = 0; k < 6; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 91.0)), h2 = hash12(vec2(fk, 93.0));
            float life = (uKissT - 0.12 * fk) / 1.5;
            if (life < 0.0 || life > 1.0) continue;
            vec2 p = uMouth + vec2((h1 - 0.5) * 2.2 * life, (0.2 + 1.2 * h2) * life + 0.15 * sin(life * 5.0 + fk));
            float sz = 0.06 + 0.3 * life * (0.6 + 0.6 * h2);
            vec2 q = rot(0.4 * (h1 - 0.5)) * (dHead - p) / sz;
            if (abs(q.x) > 1.3 || abs(q.y) > 1.3) continue;
            float a = smoothstep(1.0, 0.6, life) * smoothstep(0.0, 0.1, life);
            float hk = heart(q);
            vec3 hc = mix(vec3(1.0, 0.25, 0.5), vec3(1.0, 0.55, 0.75), h2);
            hc += vec3(1.0) * smoothstep(0.3, 0.0, length(q - vec2(-0.3, 0.3))) * 0.6;
            col = mix(col, vec3(1.0), heart(q * 0.88) * a * 0.8);
            col = mix(col, hc, hk * a);
        }
    }
    // ---- Konfettiknall: zwei Kanonen an den Bühnenecken, bunte Schnipsel mit Schwerkraft
    if (uBurstT >= 0.0) {
        float bt = uBurstT;
        for (int k = 0; k < 44; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 11.0)), h2 = hash12(vec2(fk, 13.0)), h3 = hash12(vec2(fk, 17.0));
            float side = (mod(fk, 2.0) < 1.0 ? 0.0 : 1.0);
            vec2 v = vec2((side < 0.5 ? 1.0 : -1.0) * (0.25 + 0.75 * h1), 0.9 + 1.0 * h2);
            vec2 p = vec2(mix(0.1, 0.9, side) * aspect, 0.06) + v * bt * 0.85 - vec2(0.0, 0.62 * bt * bt);
            p.x += 0.03 * sin(bt * 5.0 + fk);                                             // flattern
            vec2 q = rot(bt * (4.0 + 6.0 * h3) + fk) * (pa - p);
            float flip = abs(cos(bt * (5.0 + 5.0 * h1) + fk));
            float piece = step(abs(q.x), 0.011) * step(abs(q.y), 0.004 + 0.008 * flip);
            col = mix(col, hsv(h3 + fk * 0.13, 0.8, 1.0) * (0.7 + 0.3 * flip), piece * smoothstep(3.5, 2.6, bt));
        }
    }
    col += vec3(1.0, 0.85, 0.95) * uFlash * 0.18;
    col *= 0.78 + 0.22 * max(live, 0.4);
    col *= 1.0 - 0.28 * pow(length(vUv - 0.5) * 1.3, 2.5);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
