#version 140
// Zuckerwattestrudel: Bonbonfabrik (uSceneTex) mit leerer Schüssel in der Mitte (uCenter, uRadius = waagerechter Radius
// in Bildhöhen, uSquash = Stauchung der Ellipse, weil man schräg von oben schaut). In der Schüssel dreht sich die
// Zuckerwatte (drei Lagen feiner Fäden auf Spiralen, Bausche, flauschiger Rand mit abstehenden Fäden; uFill = Füllstand,
// uSpinT = Drehung, Bass = Aufplustern). uVariant = (Variante, vorige, Mix): 0 Watte, 1 Regenbogenspirale, 2 Bonbonwirbel
// (harte Pfefferminz-Streifen). Farbe uHue (Schritt alle 8 Beats, Sprung beim Drop), uHallT = Halle nach dem Drop umgefärbt.
// Geworfene Objekte (uThrowN: Fortschritt, Zelle 6x4 à 192, Seite, Seed; uThrowParN: Drehsinn, rückwärts, Starthöhe)
// fliegen ein, kreisen und werden auf ihrer Bahn zu Zuckerfäden gezogen: das Bild wird entlang der Spirale gestreckt, in
// Strähnen zerlegt und als farbiges Band aufgewickelt. Beat = Zuckerring (uRing0-5, rot-weiß gedreht) durch die Halle,
// Bass-Schlag = Puffwelle (uShock0-2), Lampen-Lauflicht uStep/uStepPhase/uPattern. uSwarmT = Konfettikanone (Papier
// aus zwei Kanonen unten + Süßigkeiten aus uBitsTex 8x2 à 128 als Perlenkette in den Strudel), uEjectT = Umkehrung
// (Anschwellen, Knall, Fontäne, Bonbonregen), uBeamT = Regenbogenstrahl aus der Mitte, uZoom = Nahaufnahme.
// Crew (uCrewTex = crew_heads.png, 4 Spalten x uCrewRows Reihen à 256: lächelt, lacht, erschrocken, zwinkert): eine
// Wurfzelle >= 100 ist ein Crew-Kopf (Zelle - 100 = Spalte + 4 * Reihe) und läuft sonst wie jedes Objekt. Karussell
// uCrewRide = (Alter oder -1, Anzahl, Dauer, Startwinkel), Reihen der Köpfe in uCrewRowsA/B (-1 = leer).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uObjTex, uBitsTex, uCrewTex;
uniform vec2 uSceneSize, uObjSize, uBitsSize, uCenter, uCrewSize;
uniform float uCrewRows;
uniform vec4 uCrewRide, uCrewRowsA, uCrewRowsB;
uniform float uSeed, uRadius, uSquash, uFill, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uBeatStep;
uniform float uStep, uStepPhase, uPattern, uFlash, uHallT, uHue, uSpinT, uZoom;
uniform float uSwarmT, uEjectT, uBeamT, uRing0, uRing1, uRing2, uRing3, uRing4, uRing5, uShock0, uShock1, uShock2;
uniform vec3 uVariant;
uniform vec4 uThrow0, uThrow1, uThrow2, uThrowPar0, uThrowPar1, uThrowPar2;
const float PI = 3.14159265;
const float TAU = 6.2831853;
const float RING_V = 0.38;      // Geschwindigkeit der Zuckerringe (Bildhöhen pro Sekunde)
const float OBJ = 0.125;        // halbe Größe eines geworfenen Objekts (Bildhöhen)
const float ORBIT0 = 0.56;      // Bahnradius beim Eintreffen

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm3(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 3; i++) { v += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; } return v; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec3 hueShift(vec3 c, float a) { const vec3 k = vec3(0.57735); float cs = cos(a), sn = sin(a); return c * cs + cross(k, c) * sn + k * dot(k, c) * (1.0 - cs); }
vec3 rainbow(float h) { return clamp(abs(mod(h * 6.0 + vec3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0, 0.0, 1.0); }
vec3 pastel(float h) { return mix(vec3(1.0), rainbow(h), 0.72); }
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
vec3 scene(vec2 uv) { return bilin(uSceneTex, clamp(uv, 0.0, 1.0) * uSceneSize, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb; }
vec4 objCell(float idx, vec2 d) {                    // Wurfobjekt, d in -1..1
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 6.0), ri = floor(idx / 6.0);
    vec2 lo = vec2(ci * 192.0, (3.0 - ri) * 192.0);
    return bilin(uObjTex, lo + (d * 0.5 + 0.5) * 192.0, uObjSize, lo, lo + 191.0);
}
vec4 crewCell(float idx, vec2 d) {                   // Kopf der Crew, d in -1..1
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 4.0), ri = floor(idx / 4.0);
    vec2 lo = vec2(ci * 256.0, (uCrewRows - 1.0 - ri) * 256.0);
    return bilin(uCrewTex, lo + (d * 0.5 + 0.5) * 256.0, uCrewSize, lo, lo + 255.0);
}
vec4 throwCell(float idx, vec2 d) { return idx > 99.5 ? crewCell(idx - 100.0, d) : objCell(idx, d); }
float crewRow(int k) {
    return k == 0 ? uCrewRowsA.x : (k == 1 ? uCrewRowsA.y : (k == 2 ? uCrewRowsA.z : (k == 3 ? uCrewRowsA.w :
          (k == 4 ? uCrewRowsB.x : (k == 5 ? uCrewRowsB.y : (k == 6 ? uCrewRowsB.z : uCrewRowsB.w))))));
}
vec4 bitCell(float idx, vec2 d) {                    // kleine Süßigkeit, d in -1..1
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 128.0, (1.0 - ri) * 128.0);
    return bilin(uBitsTex, lo + (d * 0.5 + 0.5) * 128.0, uBitsSize, lo, lo + 127.0);
}
float ringAt(int i) { return i == 0 ? uRing0 : (i == 1 ? uRing1 : (i == 2 ? uRing2 : (i == 3 ? uRing3 : (i == 4 ? uRing4 : uRing5)))); }
float shockAt(int i) { return i == 0 ? uShock0 : (i == 1 ? uShock1 : uShock2); }
vec4 throwAt(int i) { return i == 0 ? uThrow0 : (i == 1 ? uThrow1 : uThrow2); }
vec4 parAt(int i) { return i == 0 ? uThrowPar0 : (i == 1 ? uThrowPar1 : uThrowPar2); }
float variantW(float v) { return (abs(uVariant.x - v) < 0.5 ? uVariant.z : 0.0) + (abs(uVariant.y - v) < 0.5 ? 1.0 - uVariant.z : 0.0); }

// Lauflicht: ist Zone z (0 links, 1 rechts, 2 oben, 3 unten) im Schritt uStep bei Muster uPattern an?
float zoneOn(float z) {
    float s = uStep;
    if (uPattern < 0.5) return z == s ? 1.0 : 0.0;                                        // reihum
    if (uPattern < 1.5) return (mod(s, 2.0) == 0.0 ? (z == 0.0 ? 1.0 : 0.0) : (z == 1.0 ? 1.0 : 0.0));   // links / rechts
    if (uPattern < 2.5) return (mod(s, 2.0) == 0.0 ? (z == 2.0 ? 1.0 : 0.0) : (z == 3.0 ? 1.0 : 0.0));   // oben / unten
    if (uPattern < 3.5) return s == 0.0 ? 1.0 : 0.0;                                     // alle vier Beats alles
    if (uPattern < 4.5) return (mod(s, 2.0) == 0.0 ? (z < 1.5 ? 1.0 : 0.0) : (z > 1.5 ? 1.0 : 0.0));     // Seiten / Mitte
    return step(0.5, hash12(vec2(z, s + floor(uSpinT * 0.1))));                           // zufällig
}

// Bausch-Feld der Watte: rundliche Klumpen mit scharfen Furchen (|2n-1|-Rauschen) in einem Koordinatensystem, das mit
// der Drehung mitläuft und zur Mitte hin logarithmisch verdreht ist, so werden aus Klumpen Spiralbausche.
vec2 swirlPos(vec2 pe, float k) {
    float r = length(pe), a = atan(pe.y, pe.x);
    float tw = a - uSpinT * (0.6 + 0.2 * k) - (1.3 - 0.3 * k) * r + k * 2.1;      // innen dreht es voraus
    return r * vec2(cos(tw), sin(tw));
}
float billow(vec2 p) {
    float v = 0.0, a = 0.55;
    for (int i = 0; i < 3; i++) { v += a * abs(2.0 * noise(p) - 1.0); p = p * 2.1 + 3.7; a *= 0.5; }
    return v;
}
float puffAt(vec2 pe) { return billow(swirlPos(pe, 0.0) * 2.5 + uSeed); }
// Rand der Watte in Schüssel-Einheiten (ohne Naht: Rauschen auf dem Kreis), atmet mit Bass und Beat
float cottonEdge(float a, float fill) {
    vec2 c = vec2(cos(a), sin(a));
    float b = noise(c * 2.3 + uSeed + uSpinT * 0.05) * 0.6 + noise(c * 5.5 - uSpinT * 0.09 + 3.0) * 0.4;
    return fill * (0.93 + 0.14 * b) * (1.0 + 0.07 * uBassS + 0.04 * uBeatPulse);
}
// Feine Zuckerfäden: hohe Frequenz quer zur Spirale, niedrige längs
float threadsAt(vec2 pe, float k) {
    float r = length(pe);
    vec2 sp = swirlPos(pe, k) / max(r, 0.02);
    float n = noise(sp * (2.6 + k) + r * vec2(17.0, 23.0) + k * 9.1 + uSeed);
    return 1.0 - abs(2.0 * n - 1.0);
}

// Zuckerwatte in der Schüssel. pe = Schüssel-Koordinaten (Rand der Schüssel bei 1). Liefert Farbe und Deckkraft.
vec4 cotton(vec2 pe, float fill, float t, float live, float beam) {
    float r = length(pe), a = atan(pe.y, pe.x);
    float edge = cottonEdge(a, fill);
    if (r > edge + 0.34) return vec4(0.0);
    float puff = puffAt(pe);
    float puffL = puffAt(pe + vec2(-0.045, 0.06));                     // Richtung Licht (oben links): Relief
    float th = threadsAt(pe, 0.0) * 0.6 + threadsAt(pe, 1.0) * 0.4;
    vec2 sp = swirlPos(pe, 0.0);
    // zwei Zuckerfarben in breiten, weichen Spiralarmen (man sieht die Drehung), pastellig
    float arm = sin(2.0 * atan(sp.y, sp.x) + 4.5 * log(r + 0.12)) + (noise(sp * 2.0 + 7.0) - 0.5) * 1.4;
    vec3 cA = hueShift(vec3(1.0, 0.62, 0.86), uHue), cB = hueShift(vec3(0.64, 0.87, 1.0), uHue);
    vec3 base = mix(cA, cB, smoothstep(-0.7, 0.7, arm));
    base = mix(base, pastel(fract(atan(sp.y, sp.x) / TAU + r * 0.6)), 0.8 * beam);                 // Strahl: Watte wird bunt
    float w1 = variantW(1.0), w2 = variantW(2.0);
    if (w1 > 0.001) base = mix(base, pastel(fract(atan(sp.y, sp.x) / TAU + 0.5 * r + 0.1 * puff)), w1);   // Regenbogenspirale
    // Volumen: Klumpen hell, Furchen dunkler und satter, Relief zum Licht, Fäden als feine helle Linien
    float relief = clamp((puff - puffL) * 2.2, -0.2, 0.24);
    float light = 0.93 + 0.3 * (puff - 0.42) + relief + 0.1 * dot(pe, vec2(-0.5, 0.75)) / max(fill, 0.3);
    vec3 deep = base * mix(base, vec3(1.0), 0.55);                                                // Furchen: satter, nie schwarz
    vec3 col = mix(deep, base, smoothstep(0.12, 0.5, puff)) * max(light, 0.72);
    col = mix(col, vec3(1.0, 0.97, 0.99), 0.34 * smoothstep(0.45, 0.9, puff + relief));           // weiße Bauschkuppen
    col *= 0.9 + 0.14 * th;
    col += vec3(1.0, 0.97, 0.98) * sq(smoothstep(0.7, 1.0, th)) * (0.14 + 0.4 * uHighS * live);
    // Trichter in der Mitte: es geht hinab, dunkler, sattere Farbe, heller Punkt ganz unten
    float fun = smoothstep(0.3, 0.02, r);
    col = mix(col, base * mix(base, vec3(1.0), 0.2) * 0.75, fun * 0.8);
    col += cA * smoothstep(0.06, 0.0, r) * (0.4 + 0.8 * uBassS * live + 0.6 * uBeatPulse);
    // Zuckerkristalle glitzern (Höhen)
    vec2 gp = sp * 30.0;
    float gl = step(0.988 - 0.03 * uHighS * live, hash12(floor(gp) + floor(t * 5.0) * 0.13));
    col += vec3(1.0) * gl * smoothstep(0.5, 0.1, length(fract(gp) - 0.5)) * (0.2 + 0.9 * uHighS * live);
    // flauschiger Rand: die Bausche formen den Umriss (Blumenkohl), einzelne Fäden stehen über
    float body = (edge - r) + (puff - 0.45) * 0.26;
    float alpha = smoothstep(-0.04, 0.07, body);
    col = mix(col, mix(base, vec3(1.0), 0.5), (1.0 - smoothstep(0.0, 0.16, body)) * 0.55);         // durchscheinender Saum
    vec2 cdir = pe / max(r, 0.01);
    float fuzz = noise(cdir * 17.0 + r * 3.0 + uSeed - uSpinT * 0.2) * 0.6 + noise(cdir * 41.0 + r * 5.0) * 0.4;   // abstehende Fäden
    float wisp = smoothstep(0.5, 0.85, fuzz) * smoothstep(edge + 0.22, edge - 0.02, r);
    alpha = clamp(max(alpha, wisp * 0.4), 0.0, 1.0);
    if (w2 > 0.001) {                                                                          // Bonbonwirbel: hartes Pfefferminz
        float st = sin(7.0 * (a - uSpinT * 0.8) + 9.0 * r * r + 1.5 * sin(r * 6.0));
        vec3 cc = mix(vec3(1.0, 0.98, 0.97), hueShift(vec3(0.95, 0.12, 0.3), uHue), smoothstep(-0.12, 0.12, st));
        float dome = sqrt(max(0.0, 1.0 - sq(r / max(fill, 0.2))));
        cc *= 0.62 + 0.45 * dome + 0.12 * dot(pe, vec2(-0.5, 0.75));
        cc += vec3(1.0) * exp(max(-sq(length(pe - vec2(-0.3, 0.38) * fill) / (0.16 * fill)), -60.0)) * 0.7;     // Glanzlicht
        cc += vec3(1.0) * smoothstep(0.07, 0.0, abs(r - fill * 0.93)) * 0.2;
        float ca = smoothstep(fill + 0.015, fill - 0.015, r);
        col = mix(col, cc, w2);
        alpha = mix(alpha, ca, w2);
    }
    return vec4(col, alpha);
}

// Geworfenes Objekt. qe = Koordinaten um die Schüsselmitte (Bildhöhen, Ellipse entzerrt). Phase A (Flug, erste Runde):
// das Bild fliegt ein und legt sich an die Bahn. Phase B: es wird entlang der Spirale gestreckt (bis über zwei
// Windungen), in Strähnen zerlegt (jede Strähne eine Farbe des Objekts) und als Band auf die Watte gewickelt.
vec3 throwFx(vec3 col, vec2 qe, float t, int i, float live) {
    vec4 th = throwAt(i), par = parAt(i);
    float P = th.x;
    if (P <= 0.0) return col;
    float side = th.z, seed = th.w, swirl = par.x;
    float fly = smoothstep(0.0, 0.08, P);
    float pull = smoothstep(0.08, 1.0, P);
    float rEnd = uRadius * 0.32;
    float rad = mix(ORBIT0, rEnd, pow(pull, 1.25));
    vec2 start = vec2(side * 1.02, par.z);
    float a0 = atan(start.y, start.x);
    float ang = a0 + swirl * (pull * 10.0 + 0.25 * pull * uSpinT);
    float fade = smoothstep(1.0, 0.86, P);
    float r = length(qe), a = atan(qe.y, qe.x);
    float wob = 1.0 + 0.06 * uBassS * live;
    if (pull < 0.1) {
        // Phase A: Bild als Ganzes, dreht sich von aufrecht in die Bahnrichtung
        vec2 c = mix(start, vec2(cos(ang), sin(ang)) * rad, fly);
        float k = smoothstep(0.0, 0.1, pull);
        float phi = (mod(ang - PI * 0.5 + PI, TAU) - PI) * k + 0.25 * sin(t * 2.0 + seed) * (1.0 - k);
        vec2 v = (qe - c) / (OBJ * wob);
        vec2 ex = rot(phi) * vec2(-swirl, 0.0), ey = rot(phi) * vec2(0.0, 1.0);
        vec4 s = throwCell(th.y, vec2(dot(v, ex), dot(v, ey)));
        return mix(col, s.rgb, s.a * fly);
    }
    // Phase B: Band auf der Spirale
    float thin = mix(1.0, 0.2, smoothstep(0.1, 0.8, pull));
    float hw = OBJ * thin * wob;
    float e0 = 2.0 * OBJ / rad;
    float E = mix(e0, 13.5, pow(smoothstep(0.1, 0.95, pull), 1.5));
    float slope = mix(0.03, 0.011, pull);
    float front = ang + swirl * OBJ / rad;
    float rel0 = mod((front - a) * swirl, TAU);
    float strands = mix(7.0, 4.0, smoothstep(0.3, 0.9, pull));
    float split = smoothstep(0.14, 0.55, pull);
    for (int k = 0; k < 3; k++) {
        float rel = rel0 + TAU * float(k);
        if (rel > E) break;
        float rb = rad + slope * rel;
        float y = (r - rb) / hw;
        if (abs(y) >= 1.0) continue;
        float x = 1.0 - 2.0 * rel / E;
        // Strähnen: quer gerastert, jede Strähne nimmt die Farbe ihrer Mittellinie und wellt sich leicht
        float sy = y + 0.05 * split * sin(rel * 9.0 + seed + uSpinT * 2.0);
        float sid = floor((sy * 0.5 + 0.5) * strands);
        float sc = ((sid + 0.5) / strands) * 2.0 - 1.0;
        float within = abs(fract((sy * 0.5 + 0.5) * strands) - 0.5) * 2.0;          // 0 Mitte der Strähne .. 1 Rand
        vec4 s = throwCell(th.y, vec2(x, mix(y, sc, split)));
        float gap = mix(1.0, smoothstep(1.0, 0.35, within), split);                 // Lücken zwischen den Strähnen
        float fuzz = 0.75 + 0.25 * noise(vec2(rel * 30.0 + seed, sid * 3.0));
        vec3 sc3 = s.rgb * (0.85 + 0.3 * (1.0 - within)) + vec3(1.0) * 0.18 * split * (1.0 - within);   // Zuckerglanz
        sc3 = mix(sc3, mix(sc3, vec3(1.0, 0.8, 0.9), 0.5), smoothstep(0.6, 1.0, pull));                 // wird zu Watte
        col = mix(col, sc3, s.a * gap * fuzz * fade * smoothstep(1.0, 0.8, abs(y)));
    }
    return col;
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    vec2 cen = uCenter;
    vec2 uv = mix(vUv, cen + (vUv - cen) / 2.0, uZoom);
    uv += vec2(0.0015 * sin(t * 0.3), 0.001 * cos(t * 0.23));
    float ejectT = uEjectT;
    float surge = ejectT >= 0.0 ? (ejectT < 1.2 ? ejectT / 1.2 : exp(max(-(ejectT - 1.2) * 0.7, -60.0))) : 0.0;
    uv += vec2(0.005 * sin(t * 47.0), 0.004 * cos(t * 37.0)) * surge * step(0.0, ejectT) * step(ejectT, 2.0);
    vec2 q = (uv - cen) * vec2(aspect, 1.0);
    vec2 qe = vec2(q.x, q.y / uSquash);                          // Ellipse der Schüssel entzerrt
    float r = length(qe), a = atan(qe.y, qe.x);
    float R = uRadius;
    float fill = uFill * (1.0 + 0.05 * sin(t * 0.7) * (1.0 - live)) * (1.0 + 0.3 * surge * step(ejectT, 1.2) * step(0.0, ejectT));
    float Rc = R * fill;
    // ---- Puffwellen (Bass-Schlag): das Bild wird um die Schüssel kurz radial gestaucht
    float shock = 0.0, shockEnv = 0.0;
    for (int i = 0; i < 3; i++) {
        float s = shockAt(i);
        if (s > 1.6) continue;
        float d = r - Rc - s * 0.9;
        float env = exp(max(-sq(d * 9.0), -60.0)) * exp(-s * 1.8);
        shock += env;
        shockEnv += env * (d < 0.0 ? 1.0 : -1.0);
    }
    vec2 dir = r > 0.001 ? q / length(q) : vec2(1.0, 0.0);
    vec2 suv = uv - dir * (0.035 * shockEnv) / vec2(aspect, 1.0);
    vec3 col = scene(suv);
    vec3 plate = col;
    float lum = max(col.r, max(col.g, col.b));
    // Halle: nach dem Drop umgefärbt
    col = hueShift(col, -2.6 * uHallT);                       // Farbkreis-Drehung klingt ab (kein Grauschleier)
    // ---- Zuckerringe (Beat): rot-weiß gedrehte Reifen laufen von der Schüssel durch die Halle
    float wave = 0.0;
    vec3 ringC = vec3(0.0);
    float ringA = 0.0;
    for (int i = 0; i < 6; i++) {
        float age = ringAt(i);
        if (age > 3.0) continue;
        float d = r - Rc - age * RING_V;
        float fadeR = exp(-age * 1.5);
        wave += exp(max(-sq(d * 16.0), -60.0)) * fadeR;
        float band = smoothstep(0.016, 0.008, abs(d)) * fadeR;
        if (band > 0.001) {
            float tw = sin(a * 26.0 + age * 5.0 + float(i) * 2.0 + d * 220.0);
            vec3 rc = mix(vec3(1.0, 0.98, 0.98), hueShift(vec3(1.0, 0.25, 0.5), uHue), smoothstep(-0.2, 0.2, tw));
            rc *= 0.75 + 0.5 * smoothstep(0.016, 0.0, abs(d + 0.004));                 // runder Glanz
            ringC += rc * band;
            ringA += band;
        }
    }
    wave = min(wave, 1.5);
    // Lampen der Fabrik: helle Stellen des Bildes leuchten mit der Welle und im Lauflicht
    float lights = smoothstep(0.86, 0.98, lum) * smoothstep(R * 1.1, R * 1.35, r);
    float zone = uv.x < 0.36 ? 0.0 : (uv.x > 0.64 ? 1.0 : (uv.y > cen.y ? 2.0 : 3.0));
    float run = zoneOn(zone) * (1.0 - 0.7 * uStepPhase);
    col += plate * lights * min(0.2 * uBassS + 0.7 * run + 0.8 * wave, 1.0) * live;
    col += plate * wave * 0.1 * live * smoothstep(R * 1.1, R * 1.35, r);
    col = mix(col, ringC / max(ringA, 1.0), min(ringA, 1.0) * 0.9 * (0.5 + 0.5 * live));
    col += vec3(1.0, 0.85, 0.92) * shock * 0.22;
    // Zuckernebel über der Schüssel (Energie), steigt auf
    float mist = fbm3(vec2(q.x * 5.0 + uSeed, q.y * 3.0 - t * 0.25)) * smoothstep(R * 2.6, R * 0.6, abs(q.x))
               * smoothstep(-R * 0.2, R * 0.9, q.y) * smoothstep(R * 4.5, R * 1.2, q.y);
    col = mix(col, hueShift(vec3(1.0, 0.78, 0.9), uHue), mist * (0.1 + 0.3 * uEnergy * live + 0.4 * surge));
    // ---- Schatten unter der Watte, dann die Watte selbst
    vec2 pe = qe / R;
    float beamOn = uBeamT >= 0.0 ? smoothstep(0.0, 0.2, uBeamT) * smoothstep(3.0, 1.8, uBeamT) : 0.0;
    if (r < Rc * 1.5 + 0.05) {
        float sh = smoothstep(fill * 1.25, fill * 0.8, length(pe - vec2(0.05, -0.1)));
        col *= 1.0 - 0.3 * sh;
        vec4 cc = cotton(pe, fill, t, live, beamOn);
        cc.rgb *= 0.8 + 0.2 * live + 0.25 * uFlash + 0.2 * surge;
        col = mix(col, cc.rgb, cc.a);
    }
    // ---- Geworfene Objekte
    for (int i = 0; i < 3; i++) col = throwFx(col, qe, t, i, live);
    // ---- Die ganze Crew als Karussell: Köpfe fliegen von außen an, drehen eine Runde um die Schüssel (wippen im Beat,
    // lachen und zwinkern im Wechsel) und trudeln dann nach außen weg
    if (uCrewRide.x >= 0.0 && uCrewRide.y > 0.5) {
        float ct = uCrewRide.x, cn = uCrewRide.y, dur = uCrewRide.z;
        float cin = smoothstep(0.0, 1.3, ct);
        float cout = smoothstep(dur - 1.6, dur, ct);
        float crad = mix(1.6, ORBIT0 * 0.86, cin) + 1.5 * cout * cout;
        float cang = uCrewRide.w + TAU * ct / (dur - 1.6);
        float csz = 0.105 * mix(0.55, 1.0, cin) * (1.0 + 0.12 * uBeatPulse * live);
        // Leuchtspur der Bahn, nur während der Runde
        float lane = exp(max(-sq((length(qe) - crad) * 26.0), -60.0)) * cin * (1.0 - cout);
        col += pastel(a / TAU + ct * 0.3) * lane * 0.14;
        for (int k = 0; k < 8; k++) {
            if (float(k) >= cn) break;
            float row = crewRow(k);
            if (row < 0.0) continue;
            float fk = float(k);
            float ak = cang + TAU * fk / cn;
            vec2 c = vec2(cos(ak), sin(ak) * uSquash) * crad;
            c.y += 0.018 * sin(t * 3.1 + fk * 1.9) + 0.022 * uBeatPulse * live * (mod(fk, 2.0) < 0.5 ? 1.0 : -1.0);
            vec2 v = q - c;
            if (abs(v.x) > csz * 1.5 || abs(v.y) > csz * 1.5) continue;
            float tilt = 0.2 * sin(t * 2.3 + fk * 1.7) + cout * (ct - (dur - 1.6)) * 5.0 * (mod(fk, 2.0) < 0.5 ? 1.0 : -1.0);
            vec2 d = rot(tilt) * v / csz;
            col += pastel(fk / cn + ct * 0.1) * exp(-dot(d, d) * 1.3) * 0.22 * (1.0 - cout);        // Lichthof
            float pose = mod(fk + uBeatStep, 2.0) < 0.5 ? 1.0 : 3.0;                                // lacht / zwinkert
            vec4 hd = crewCell(pose + 4.0 * row, d);
            col = mix(col, hd.rgb * 1.04, hd.a * smoothstep(0.0, 0.25, cin) * (1.0 - smoothstep(0.7, 1.0, cout)));
        }
    }
    // ---- Konfettikanone: Papierschnipsel aus zwei Kanonen unten, Süßigkeiten fliegen im Bogen und kreisen in den Strudel
    if (uSwarmT >= 0.0) {
        float st = uSwarmT;
        vec2 qs = (vUv - 0.5) * vec2(aspect, 1.0);               // Papier fliegt im Bildraum (ohne Zoom)
        if (st < 4.5) {
            for (int k = 0; k < 36; k++) {
                float fk = float(k);
                float h1 = hash12(vec2(fk, 1.0 + uSeed)), h2 = hash12(vec2(fk, 2.0)), h3 = hash12(vec2(fk, 3.0));
                float sd = mod(fk, 2.0) < 0.5 ? -1.0 : 1.0;
                float bt = st - h3 * 0.5;
                if (bt < 0.0) continue;
                vec2 v0 = vec2(-sd * (0.35 + 0.75 * h1), 1.25 + 0.75 * h2);
                float drag = 1.0 - exp(-bt * 1.6);
                vec2 p = vec2(sd * aspect * 0.5, -0.5) + v0 * drag / 1.6 + vec2(0.04 * sin(bt * 5.0 + fk), -0.11 * bt * bt);
                vec2 d = rot(bt * (4.0 + 8.0 * h2) + fk) * (qs - p);
                d.y /= 0.35 + 0.65 * abs(cos(bt * (5.0 + 6.0 * h1) + fk));     // Schnipsel taumelt
                float on = step(max(abs(d.x), abs(d.y)), 0.008 + 0.006 * h3);
                col = mix(col, pastel(h1 + h2) * (0.85 + 0.3 * h3), on * smoothstep(4.5, 3.5, st));
            }
            col += vec3(1.0, 0.9, 0.7) * exp(-st * 6.0) * (exp(-length(qs - vec2(-aspect * 0.5, -0.5)) * 5.0) + exp(-length(qs - vec2(aspect * 0.5, -0.5)) * 5.0)) * 1.5;
        }
        for (int k = 0; k < 14; k++) {
            float fk = float(k);
            float lt = st - 0.25 - fk * 0.16;                     // Abschuss nacheinander
            if (lt < 0.0) continue;
            float h1 = hash12(vec2(fk, 11.0 + uSeed)), h2 = hash12(vec2(fk, 12.0));
            float sd = mod(fk, 2.0) < 0.5 ? -1.0 : 1.0;
            float an0 = (sd < 0.0 ? PI : 0.0) + (h1 - 0.5) * 1.2 + 0.9;
            float p = clamp((lt - 1.1) / (16.0 + 6.0 * h2), 0.0, 1.0);
            float rad = mix(ORBIT0 * (0.7 + 0.3 * h2), R * 0.3, pow(p, 0.8));
            float an = an0 + p * 13.0 + 0.3 * p * uSpinT;
            vec2 orb = vec2(cos(an), sin(an)) * rad;
            float u = clamp(lt / 1.1, 0.0, 1.0);
            vec2 gun = vec2(sd * aspect * 0.5, -0.5 / uSquash);
            vec2 c = mix(gun, orb, u) + vec2(0.0, 0.5 * u * (1.0 - u));      // Bogen aus der Kanone
            float sz = 0.045 * (1.0 - 0.6 * p) * (0.8 + 0.4 * h1);
            vec2 d = rot(lt * (2.0 + 3.0 * h2) * sd) * (qe - c) / sz;
            if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
                vec4 s = bitCell(floor(h1 * 16.0), d);
                col = mix(col, s.rgb * 1.05, s.a * (1.0 - smoothstep(0.93, 1.0, p)));
            }
        }
    }
    // ---- Umkehrung: Anschwellen, Knall, Fontäne aus der Schüssel, Bonbonregen von oben
    if (ejectT >= 0.0) {
        if (ejectT < 1.2) {
            col += hueShift(vec3(1.0, 0.75, 0.88), uHue) * smoothstep(Rc * 1.3, Rc * 0.2, r) * surge * 0.6;
        } else {
            float bt = ejectT - 1.2;
            col += vec3(1.0, 0.92, 0.96) * exp(-bt * 4.0) * exp(-r * 2.2) * 1.6;
            float pd = r - bt * 0.8;
            col += pastel(a / TAU + bt) * exp(max(-sq(pd * 12.0), -60.0)) * exp(-bt * 1.1) * 0.7;
            vec2 qs = (vUv - 0.5) * vec2(aspect, 1.0);
            vec2 c0 = (cen - 0.5) * vec2(aspect, 1.0);
            // Fontäne: Süßigkeiten schießen hoch und fallen
            if (bt < 4.0) {
                for (int k = 0; k < 22; k++) {
                    float fk = float(k);
                    float h1 = hash12(vec2(fk, 3.0 + uSeed)), h2 = hash12(vec2(fk, 5.0)), h3 = hash12(vec2(fk, 7.0));
                    float lt = bt - h3 * 0.5;
                    if (lt < 0.0) continue;
                    vec2 p = c0 + vec2((h1 - 0.5) * 1.5 * lt, (1.0 + 0.8 * h2) * lt - 0.75 * lt * lt);
                    float sz = 0.035 + 0.03 * h3;
                    vec2 d = rot(lt * (h2 - 0.5) * 12.0) * (qs - p) / sz;
                    if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
                        vec4 s = bitCell(floor(h2 * 16.0), d);
                        col = mix(col, s.rgb * 1.1, s.a);
                    }
                }
            }
            // Regen: zwei Lagen fallender Süßigkeiten im Raster (je Pixel höchstens ein Texturzugriff je Lage)
            float rain = smoothstep(0.9, 2.2, bt) * smoothstep(6.8, 5.0, bt);
            if (rain > 0.001) {
                for (int L = 0; L < 2; L++) {
                    float fl = float(L);
                    float n = 5.0 + 3.0 * fl;
                    vec2 g = qs * n;
                    float cx = floor(g.x);
                    float hc = hash12(vec2(cx, 40.0 + fl * 9.0 + uSeed));
                    g.y += bt * (2.6 + 2.2 * hc + fl) + hc * 20.0;
                    float cy = floor(g.y);
                    float h = hash12(vec2(cx, cy) + fl * 31.0);
                    if (h > 0.45) continue;
                    vec2 f = fract(g) - 0.5 - (vec2(hash12(vec2(cy, cx)), hash12(vec2(cy + 5.0, cx))) - 0.5) * 0.4;
                    vec2 d = rot(bt * (h - 0.2) * 9.0 + h * 40.0) * f / (0.26 - 0.05 * fl);
                    if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
                        vec4 s = bitCell(floor(h * 35.5), d);
                        col = mix(col, s.rgb * (1.05 - 0.15 * fl), s.a * rain);
                    }
                }
            }
        }
    }
    // ---- Regenbogenstrahl aus der Mitte nach oben: sieben Farbbänder, heller Kern, Glitzer
    if (uBeamT >= 0.0) {
        float bt = uBeamT;
        float head = bt * 3.2;
        float y = q.y;
        float w = R * (0.34 + 1.1 * max(y, 0.0)) * (1.0 + 0.08 * uBassS + 0.1 * uBeatPulse);
        float x = (q.x + 0.012 * sin(y * 14.0 - t * 9.0)) / w;
        float inb = smoothstep(1.0, 0.9, abs(x)) * smoothstep(-0.03, 0.06, y) * smoothstep(head, head - 0.25, y);
        float bandId = floor((x * 0.5 + 0.5) * 7.0);
        float bf = fract((x * 0.5 + 0.5) * 7.0);
        vec3 bc = rainbow((6.0 - bandId) / 7.0 * 0.83) * (0.86 + 0.14 * sin(bf * PI));
        bc = mix(bc, vec3(1.0), 0.18 + 0.5 * exp(-y * 3.0) * smoothstep(0.5, 0.0, abs(x)));
        float streak = 0.85 + 0.15 * noise(vec2(x * 30.0, y * 3.0 - t * 6.0));
        col = mix(col, bc * streak * 1.15, inb * beamOn * 0.88);
        col += pastel(x * 0.4 + 0.5) * exp(-abs(x) * 1.6) * smoothstep(-0.1, 0.1, y) * beamOn * 0.16;   // Lichtschein
        col += vec3(1.0, 0.95, 0.98) * exp(-r * 7.0) * beamOn * 0.9;                                    // Quelle
        col += plate * lights * beamOn * 0.8;
        // Glitzer steigt im Strahl auf
        vec2 sp = vec2(x * 6.0, y * 9.0 - t * 5.0);
        float gs = step(0.93, hash12(floor(sp))) * smoothstep(0.35, 0.0, length(fract(sp) - 0.5));
        col += vec3(1.0) * gs * inb * beamOn;
    }
    // ---- Drop-Blitz, Stille, Vignette
    col += hueShift(vec3(1.0, 0.7, 0.88), uHue) * uFlash * 0.28 * exp(-r * 2.0);
    col *= 0.8 + 0.2 * live;
    col *= 1.0 - 0.25 * pow(length(vUv - 0.5) * 1.3, 2.5);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
