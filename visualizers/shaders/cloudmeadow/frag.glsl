#version 140
// Wolkenwiese (Regenbogenland, Taste 6): dieselbe Picknickwiese in vier Tageszeiten (uDay0Tex Morgen, uDay1Tex Tag,
// uDay2Tex Abend, uDay3Tex Nacht), gezeigt wird uDayA, weich überblendet nach uDayB (uDayMix). uMaskTex (320x180):
// R = Himmel (dort leben Regenbogen, Wolken, Sterne, Himmelsgäste), G = Grün unter dem Horizont (wippt auf den Beat).
// Regenbogen uBow = (Stärke, Breite) um uBowGeo = (x, y, Radius), zweiter Regenbogen uBow2 = (Wuchs 0..1, Deckkraft,
// Alter), Wolken treiben mit uCloudT (Farbe uCloudCol), Sonnenstrahlen aus uSun, Mondschein um uMoon, Sterne funkeln mit
// uHighS, Glühwürmchen nachts, Sternschnuppe uShoot = (x, y, Alter, Seed). Figuren aus uThingTex (8x3 à 192):
// uS0..20 = (x, y, Zelle, halbe Höhe), uSP0..20 = (Drehung, Spiegel, Deckkraft, 1 = hinter Baum und Wegweiser),
// nur im Hüllrechteck uSprBox. Einhorn uUni = (x, y, Galoppbild, halbe Höhe) aus uHeroTex (8x1 à 256) mit
// Regenbogenschweif entlang seiner Bahn uUniP = (y0, Bogenhöhe, Alter, Dauer). uLook = Blick in den Himmel.
// Crew (uCrewTex, 4 Spalten x uCrewRows Reihen, Zelle 2:3, Fußpunkt unten): uC0..3 = (x, Fuß y, Zelle, Zellenhöhe in
// Bildhöhen), uCP0..3 = (Neigung um den Fuß, Spiegel, Deckkraft, Hüpfhöhe), nur im Hüllrechteck uCrewBox, weicher
// Bodenschatten am Fußpunkt; nachts warmer Laternenschein um uCrewLamp = (x, y, Stärke).
// Alles weich: keine Blitze, kein Flackern.
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uDay0Tex, uDay1Tex, uDay2Tex, uDay3Tex, uThingTex, uHeroTex, uMaskTex;
uniform vec2 uDay0Size, uDay1Size, uDay2Size, uDay3Size, uThingSize, uHeroSize, uMaskSize, uBow, uSun, uMoon;
uniform vec3 uBlanket, uAmb, uCloudCol, uBowGeo;
uniform vec4 uBow2, uShoot, uUni, uUniP, uSprBox;
uniform float uSeed, uHorizon, uDayA, uDayB, uDayMix, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uWind, uCloudT, uSwayT, uLook, uGlow;
uniform vec4 uS0, uS1, uS2, uS3, uS4, uS5, uS6, uS7, uS8, uS9, uS10, uS11, uS12, uS13, uS14, uS15, uS16, uS17, uS18, uS19, uS20;
uniform sampler2D uCrewTex;
uniform vec2 uCrewSize;
uniform float uCrewRows;
uniform vec3 uCrewLamp;
uniform vec4 uCrewBox, uC0, uC1, uC2, uC3, uCP0, uCP1, uCP2, uCP3;
uniform vec4 uSP0, uSP1, uSP2, uSP3, uSP4, uSP5, uSP6, uSP7, uSP8, uSP9, uSP10, uSP11, uSP12, uSP13, uSP14, uSP15, uSP16, uSP17, uSP18, uSP19, uSP20;
const float PI = 3.14159265;

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; } return v; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
vec3 dayTex(int e, vec2 uv) {
    uv = clamp(uv, 0.0, 1.0);
    if (e == 0) return bilin(uDay0Tex, uv * uDay0Size, uDay0Size, vec2(0.0), uDay0Size - 1.0).rgb;
    if (e == 1) return bilin(uDay1Tex, uv * uDay1Size, uDay1Size, vec2(0.0), uDay1Size - 1.0).rgb;
    if (e == 2) return bilin(uDay2Tex, uv * uDay2Size, uDay2Size, vec2(0.0), uDay2Size - 1.0).rgb;
    return bilin(uDay3Tex, uv * uDay3Size, uDay3Size, vec2(0.0), uDay3Size - 1.0).rgb;
}
vec3 scene(vec2 uv) {
    vec3 a = dayTex(int(uDayA + 0.5), uv);
    if (uDayMix <= 0.001) return a;
    return mix(a, dayTex(int(uDayB + 0.5), uv), uDayMix);
}
// Gewicht der Tageszeit s (0 Morgen, 1 Tag, 2 Abend, 3 Nacht)
float dayW(float s) { return mix(step(abs(uDayA - s), 0.5), step(abs(uDayB - s), 0.5), uDayMix); }
vec4 thing(float idx, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 192.0, (2.0 - ri) * 192.0);
    return bilin(uThingTex, lo + (d * 0.5 + 0.5) * 192.0, uThingSize, lo, lo + 191.0);
}
// sieben weiche Bänder: k = 0 außen (Rot) .. 1 innen (Violett)
vec3 bowCol(float k) {
    const vec3 B[7] = vec3[7](vec3(1.0, 0.22, 0.25), vec3(1.0, 0.55, 0.15), vec3(1.0, 0.9, 0.2), vec3(0.3, 0.9, 0.35),
                              vec3(0.2, 0.75, 1.0), vec3(0.3, 0.4, 1.0), vec3(0.7, 0.35, 1.0));
    float x = clamp(k, 0.0, 0.999) * 7.0;
    int i = int(floor(x));
    int j = i < 6 ? i + 1 : 6;
    return mix(B[i], B[j], smoothstep(0.55, 1.0, fract(x)));
}
// Regenbogen um c mit Außenradius rad und Breite w: (Farbe, Deckkraft); ang = Winkel 0 (rechts) .. PI (links)
vec4 bow(vec2 p, float rad, float w, out float ang) {
    float r = length(p);
    ang = atan(p.y, p.x);
    float k = (rad - r) / w;
    if (k <= 0.0 || k >= 1.0) return vec4(0.0);
    float a = smoothstep(0.0, 0.12, k) * smoothstep(1.0, 0.86, k);
    return vec4(bowCol(k), a);
}
void spr(inout vec3 col, vec4 s, vec4 p, vec2 uv, float aspect, float skyM) {
    if (s.w <= 0.0 || p.z <= 0.0) return;
    vec2 d = (uv - s.xy) * vec2(aspect, 1.0) / s.w;
    if (abs(d.x) >= 1.45 || abs(d.y) >= 1.45) return;
    d = rot(p.x) * d;
    d.x *= p.y;
    vec4 c = thing(s.z, d);
    float a = c.a * p.z * mix(1.0, skyM, p.w);
    col = mix(col, c.rgb * uAmb, a);
}
// Crew-Figur: s = (x, Fuß y, Zelle, Zellenhöhe), p = (Neigung, Spiegel, Deckkraft, Hüpfhöhe)
void crewSpr(inout vec3 col, vec4 s, vec4 p, vec2 uv, float aspect, vec3 light) {
    if (s.w <= 0.0 || p.z <= 0.0) return;
    vec2 g = (uv - s.xy) * vec2(aspect, 1.0) / s.w;                         // Fuß am Boden = Ursprung, Zellenhöhe = 1
    if (abs(g.x) >= 0.8 || g.y <= -0.14 || g.y >= 1.2 + p.w / s.w) return;
    // weicher Bodenschatten (schrumpft, wenn die Figur hüpft)
    float lift = clamp(p.w / s.w * 4.0, 0.0, 0.6);
    float sh = exp(max(-(g.x * g.x / 0.075 + g.y * g.y / 0.0032) * (1.0 + 2.0 * lift), -60.0));
    col *= 1.0 - 0.36 * sh * p.z * (1.0 - lift);
    vec2 d = rot(p.x) * (g - vec2(0.0, p.w / s.w));
    d.x *= p.y;
    vec2 c = vec2(d.x * 1.5 + 0.5, d.y);                                    // Zelle 2:3
    if (c.x <= 0.0 || c.x >= 1.0 || c.y <= 0.0 || c.y >= 1.0) return;
    vec2 cell = uCrewSize / vec2(4.0, max(1.0, uCrewRows));
    float ci = mod(s.z, 4.0), ri = floor(s.z / 4.0);
    vec2 lo = vec2(ci, uCrewRows - 1.0 - ri) * cell;
    vec4 t = bilin(uCrewTex, lo + c * cell, uCrewSize, lo, lo + cell - 1.0);
    col = mix(col, t.rgb * light, t.a * p.z);
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    float wDawn = dayW(0.0), wDay = dayW(1.0), wSun = dayW(2.0), wNight = dayW(3.0);
    // ---- Kamera: Blick in den Himmel (oberer Bildteil rückt heran), sonst ein kaum merkliches Treiben
    vec2 top = vec2(0.5, 1.0);
    vec2 uv = mix(vUv, top + (vUv - top) / 1.5, uLook);
    uv += vec2(0.0012 * sin(t * 0.21), 0.0010 * cos(t * 0.17));
    vec4 m = bilin(uMaskTex, clamp(uv, 0.0, 1.0) * uMaskSize, uMaskSize, vec2(0.0), uMaskSize - 1.0);
    float skyM = m.r, grassM = m.g;
    // ---- Gras und Blumen wippen: sanfte Verzerrung nur im Grün, vorne stärker, Beat und Wind geben den Schubs
    float near = 1.0 - smoothstep(0.0, uHorizon, uv.y);
    float sway = sin(uv.y * 46.0 + uSwayT + uv.x * 11.0) + 0.5 * sin(uv.y * 83.0 - uSwayT * 1.3 + uv.x * 23.0);
    vec2 suv = uv + vec2(sway * 0.0014 * grassM * (0.35 + 0.65 * near) * (0.5 + 1.3 * uBeatPulse * live + 1.6 * abs(uWind)) + 0.004 * uWind * grassM * near, 0.0);
    vec3 plate = scene(suv);
    vec3 col = plate;
    vec2 q = vec2(uv.x * aspect, uv.y);
    float lum = dot(plate, vec3(0.3, 0.59, 0.11));

    if (skyM > 0.01) {
        // ---- Sterne funkeln mit den Höhen (Nacht), Mondschein atmet
        if (wNight > 0.02) {
            vec2 g = q * 46.0;
            vec2 id = floor(g);
            float h = hash12(id + uSeed);
            if (h > 0.9) {
                vec2 o = (hash22(id) - 0.5) * 0.7;
                float d = length(fract(g) - 0.5 - o);
                float tw = 0.5 + 0.5 * sin(t * (1.5 + h * 4.0) + h * 60.0);
                col += vec3(0.9, 0.95, 1.0) * smoothstep(0.09, 0.0, d) * (0.25 + 0.5 * tw + 1.6 * uHighS * tw) * wNight * skyM * (1.0 - 0.7 * lum);
            }
            float md = length((uv - uMoon) * vec2(aspect, 1.0));
            col += vec3(0.55, 0.65, 1.0) * exp(max(-md * md * 14.0, -60.0)) * (0.16 + 0.14 * uBassS + 0.05 * sin(t * 0.6)) * wNight * skyM;
        }
        // ---- Sonnenstrahlen (Morgen, Tag, Abend): breite, langsam wandernde Fächer
        float sunW = 0.75 * wDawn + 0.45 * wDay + 0.8 * wSun;
        if (sunW > 0.02) {
            vec2 sp = (uv - uSun) * vec2(aspect, 1.0);
            float a = atan(sp.y, sp.x);
            float rays = noise(vec2(a * 7.0 + t * 0.025, 3.0 + uSeed)) * noise(vec2(a * 17.0 - t * 0.04, 9.0));
            rays = smoothstep(0.12, 0.75, rays);
            vec3 sunCol = vec3(1.0, 0.93, 0.75) * wDay + vec3(1.0, 0.75, 0.6) * wDawn + vec3(1.0, 0.6, 0.35) * wSun;
            col += sunCol * rays * exp(max(-length(sp) * 1.3, -60.0)) * sunW * (0.17 + 0.2 * uEnergy) * (0.3 + 0.7 * skyM);
        }
    }
    // ---- Regenbogen über dem Horizont: sieben weiche Bänder, heller und breiter mit der Energie
    vec2 bp = (uv - uBowGeo.xy) * vec2(aspect, 1.0);
    float ang;
    float fadeH = smoothstep(uHorizon - 0.03, uHorizon + 0.16, uv.y);
    float bowLight = 1.0 - 0.55 * wNight;
    if (skyM > 0.01 && uBow.x > 0.01) {
        vec4 b = bow(bp, uBowGeo.z, uBow.y, ang);
        if (b.a > 0.0) {
            float shimmer = 1.0 + 0.12 * sin(ang * 40.0 - t * 0.8) * uHighS + 0.1 * uBeatPulse * live;
            float a = b.a * uBow.x * fadeH * skyM * shimmer;
            col = mix(col, b.rgb * bowLight, clamp(a * 0.55, 0.0, 0.8)) + b.rgb * a * 0.22 * bowLight;
        }
    }
    // ---- zweiter Regenbogen (ENTER): größer, wächst von links nach rechts, an der Spitze Glitzer
    if (skyM > 0.01 && uBow2.y > 0.0) {
        vec2 bp2 = (uv - vec2(uBowGeo.x + 0.03, uBowGeo.y - 0.05)) * vec2(aspect, 1.0);
        float ang2;
        vec4 b = bow(bp2, uBowGeo.z * 1.34, 0.06, ang2);
        float head = PI * (1.0 - uBow2.x);                                   // Winkel der wachsenden Spitze
        float grown = smoothstep(head - 0.02, head + 0.12, ang2);
        if (b.a > 0.0) {
            float a = b.a * grown * uBow2.y * fadeH * skyM;
            col = mix(col, b.rgb * bowLight, a * 0.45) + b.rgb * a * 0.2 * bowLight;
        }
        if (uBow2.x < 0.999) {                                               // Glitzerkopf
            vec2 hp = vec2(cos(head), sin(head)) * (uBowGeo.z * 1.34 - 0.03);
            float hd = length(bp2 - hp);
            float spark = hash12(floor(gl_FragCoord.xy) + floor(t * 9.0) * 7.0);
            col += vec3(1.0, 0.95, 0.8) * (exp(max(-hd * hd * 700.0, -60.0)) * 0.6 + smoothstep(0.93, 1.0, spark) * exp(max(-hd * hd * 220.0, -60.0)) * 0.9) * skyM * uBow2.y;
        }
    }
    // ---- treibende Wolken: weich, Tempo mit den Mitten und dem Wind, von oben beleuchtet
    if (skyM > 0.01) {
        vec2 cq = vec2(q.x * 1.25 - uCloudT, (uv.y - uHorizon) * 3.4 + uSeed);
        float n = fbm(cq);
        float band = smoothstep(uHorizon + 0.02, uHorizon + 0.2, uv.y);
        float dens = smoothstep(0.52, 0.78, n + 0.04 * uEnergy) * band;
        if (dens > 0.004) {
            float n2 = noise(cq * 2.0 + vec2(0.0, 0.35)) * 0.5 + noise(cq * 4.1 + vec2(3.0, 0.6)) * 0.25;
            float lit = clamp(0.62 + (n * 0.9 - n2) * 1.6, 0.0, 1.0);
            vec3 cc = uCloudCol * (0.72 + 0.34 * lit);
            cc += vec3(0.25, 0.3, 0.45) * wNight * exp(max(-sq(length((uv - uMoon) * vec2(aspect, 1.0))) * 6.0, -60.0));   // Mondrand
            col = mix(col, cc, dens * 0.62 * skyM);
        }
    }
    // ---- Regenbogenschweif des Einhorns entlang seiner Bahn (hinter den Figuren)
    if (uUniP.z >= 0.0 && skyM > 0.01) {
        float px = (uv.x + 0.18) / 1.36;                                     // Bahnparameter dieses x
        float behind = (uUni.x - uv.x) * aspect;
        if (px > 0.0 && px < 1.0 && behind > 0.0 && behind < 0.75) {
            float py = uUniP.x + uUniP.y * sin(PI * px);
            float k = (uv.y - py) / 0.045 * 0.5 + 0.5;
            if (k > 0.0 && k < 1.0) {
                float fade = (1.0 - behind / 0.75);
                float wob = 1.0 + 0.3 * sin(behind * 40.0 - t * 6.0);
                float a = smoothstep(0.0, 0.2, k) * smoothstep(1.0, 0.8, k) * fade * fade * skyM * smoothstep(0.0, 0.04, behind);
                col += bowCol(1.0 - k) * a * 0.55 * wob;
                col += vec3(1.0, 0.97, 0.9) * smoothstep(0.94, 1.0, hash12(floor(gl_FragCoord.xy) + floor(t * 9.0) * 7.0)) * a * 0.9;
            }
        }
    }
    // ---- Sternschnuppe (Nacht): kurzer weicher Strich
    if (uShoot.z >= 0.0 && skyM > 0.01) {
        vec2 dir = normalize(vec2(-0.8 + 0.5 * (hash12(vec2(uShoot.w, 1.0)) - 0.5), -0.45));
        float k = uShoot.z / 1.3;
        vec2 hpos = vec2(uShoot.x * aspect, uShoot.y) + dir * k * 0.55;
        vec2 rel = q - hpos;
        float along = dot(rel, -dir);
        float side = length(rel + dir * along);
        if (along > -0.01 && along < 0.22) {
            float trail = smoothstep(0.22, 0.0, along) * exp(max(-side * side * 60000.0, -60.0));
            col += vec3(0.9, 0.95, 1.0) * trail * sin(PI * k) * 1.3 * skyM;
        }
    }
    // ---- Figuren: Himmelsgäste, Vögel, Drachen, Ballons, Schmetterlinge, Schaf
    if (uv.x > uSprBox.x && uv.x < uSprBox.z && uv.y > uSprBox.y && uv.y < uSprBox.w) {
        spr(col, uS0, uSP0, uv, aspect, skyM);   spr(col, uS1, uSP1, uv, aspect, skyM);   spr(col, uS2, uSP2, uv, aspect, skyM);
        spr(col, uS3, uSP3, uv, aspect, skyM);   spr(col, uS4, uSP4, uv, aspect, skyM);   spr(col, uS5, uSP5, uv, aspect, skyM);
        spr(col, uS6, uSP6, uv, aspect, skyM);   spr(col, uS7, uSP7, uv, aspect, skyM);   spr(col, uS8, uSP8, uv, aspect, skyM);
        spr(col, uS9, uSP9, uv, aspect, skyM);   spr(col, uS10, uSP10, uv, aspect, skyM); spr(col, uS11, uSP11, uv, aspect, skyM);
        spr(col, uS12, uSP12, uv, aspect, skyM); spr(col, uS13, uSP13, uv, aspect, skyM); spr(col, uS14, uSP14, uv, aspect, skyM);
        spr(col, uS15, uSP15, uv, aspect, skyM); spr(col, uS16, uSP16, uv, aspect, skyM); spr(col, uS17, uSP17, uv, aspect, skyM);
        spr(col, uS18, uSP18, uv, aspect, skyM); spr(col, uS19, uSP19, uv, aspect, skyM); spr(col, uS20, uSP20, uv, aspect, skyM);
    }
    // ---- das Einhorn galoppiert über den Himmel
    if (uUni.w > 0.0) {
        vec2 d = (uv - uUni.xy) * vec2(aspect, 1.0) / uUni.w;
        if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
            vec2 lo = vec2(uUni.z * 256.0, 0.0);
            vec4 c = bilin(uHeroTex, lo + (d * 0.5 + 0.5) * 256.0, uHeroSize, lo, lo + 255.0);
            col = mix(col, c.rgb * mix(uAmb, vec3(1.0), 0.6), c.a * skyM);
        }
    }
    // ---- die Crew: Reiter am Horizont, Gäste auf der Decke; Licht der Tageszeit, nachts warmer Laternenschein
    float lampK = 0.0, flick = 1.0;
    if (uCrewLamp.z * wNight > 0.01) {
        vec2 ld = (uv - uCrewLamp.xy) * vec2(aspect, 1.0);
        lampK = uCrewLamp.z * wNight * exp(max(-dot(ld, ld) * 7.0, -60.0));
        flick = 0.93 + 0.07 * sin(t * 7.3) * sin(t * 3.1 + 1.0);
        col += vec3(0.16, 0.085, 0.03) * lampK * flick * smoothstep(uHorizon, uHorizon - 0.12, uv.y);   // Schein auf der Decke
    }
    if (uv.x > uCrewBox.x && uv.x < uCrewBox.z && uv.y > uCrewBox.y && uv.y < uCrewBox.w) {
        vec3 light = mix(uAmb, vec3(1.0, 0.74, 0.46) * flick, 0.62 * lampK);
        crewSpr(col, uC0, uCP0, uv, aspect, light); crewSpr(col, uC1, uCP1, uv, aspect, light);
        crewSpr(col, uC2, uCP2, uv, aspect, light); crewSpr(col, uC3, uCP3, uv, aspect, light);
    }
    // ---- Glühwürmchen (Nacht): weiche Punkte über der Wiese, mehr mit den Höhen, die Decke bleibt frei
    if (wNight > 0.05 && uv.y < uHorizon + 0.1) {
        float glowSum = 0.0;
        float count = 6.0 + 10.0 * clamp(uHighS * 1.6, 0.0, 1.0);
        for (int i = 0; i < 16; i++) {
            float fi = float(i);
            if (fi >= count) break;
            vec2 h = hash22(vec2(fi * 7.3 + uSeed, fi * 3.1));
            vec2 c = vec2(h.x, 0.04 + h.y * (uHorizon - 0.02));
            c += vec2(0.035 * sin(t * (0.23 + h.y * 0.2) + fi * 2.0), 0.025 * sin(t * (0.31 + h.x * 0.2) + fi));
            vec2 bd = (c - uBlanket.xy) / vec2(uBlanket.z * 0.62, uBlanket.z * 0.5);
            if (dot(bd, bd) < 1.0) continue;
            float d = length((uv - c) * vec2(aspect, 1.0));
            float blink = 0.5 + 0.5 * sin(t * (0.9 + h.x) + fi * 1.7);
            glowSum += exp(max(-d * d * 9000.0, -60.0)) * blink * blink + exp(max(-d * d * 600.0, -60.0)) * 0.12 * blink;
        }
        col += vec3(0.75, 1.0, 0.35) * glowSum * wNight;
    }
    // ---- der Drop lässt alles einen Moment wärmer leuchten (weich, kein Blitz)
    col *= 1.0 + 0.1 * uGlow;
    col += vec3(0.02, 0.012, 0.02) * uBassS * live * (1.0 - wNight);
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
