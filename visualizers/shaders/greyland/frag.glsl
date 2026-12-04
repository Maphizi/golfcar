#version 140
// Grauland: das bunte Dorf (uSceneTex) verliert in Wellen seine Farbe (uPhase 0 Farbdieb kommt, 1 Farbe um Farbe,
// 2 Grauland, 3 Stille). uDead0/uDead1 = je Regenbogenfarbe 0..1 gestorben (Rot, Orange, Gelb, Grün | Türkis, Blau,
// Violett): jedes Pixel wird nach seinem Farbton entsättigt, die sterbende Farbe flackert und läuft nach unten aus.
// uGrey = Rauschauflösung ins tote Bild (uDeadTex), uTar = Teer tropft von oben, uSilence = Dunkel der Stille mit dem
// Herzschlag-Punkt uHeart (x, y, Puls). Der Farbdieb uThief (x, Fuß y, Höhe, Zelle) / uThiefP (Sichtbarkeit, vorige Zelle,
// Mischung, gespiegelt) aus uThiefTex 4x2 à 256x384; Farbströme laufen zu seinem Trichter uFunnel mit uSuck.
// Farbe kehrt zurück, wo die Maske R gilt: Kleckse uSplat0..3 (x, y, Radius, Alter) / uSplatC (Farbe, Seed), Farbspur des
// Einhorns uHero (Alter, Fußlinie, Bild, Laufzeit; uHeroTex 8x1 à 256), Regenbogenkanone uCannonT, Konfettibombe uBomb
// (Alter, x, y, Seed; uBitsTex 8x2 à 128), Rückkehr-Welle uReturn (Alter, x, y), alles kurz uRestore. Unter der Decke
// uBlanket mit Taschenlampe uLamp (x, y, Radius). Graue Gestalten uCre0..3 / uCreP (4x3 à 256).
// Kontrast: uVivid = Regenbogenland (übersatt, Regenbogenlicht rückt je Beat uStripe, Sonnenstrahlen, Glitzer), Grauland =
// dunkel, weiß und trüb (Schwarz-Weiß-Kurve, ausgebleichte Lichter, Nebelbänke). uKontra = Gegenschlag im Takt: > 0 ein
// Schlag Farbe mitten im Grau, < 0 ein Schlag Grauland mitten im Bunten.
// Crew (visualizers/engine/crew.py, nur wenn uCrewRows > 0): Dorfbewohner uRes0..2 (x, Fuß y, Höhe, Zelle) / uResP0..2
// (Sichtbarkeit, Sprung, gebeugt, gespiegelt) aus uCrewBodyTex 4 x uCrewRows à 256x384 werden VOR der Farbbehandlung ins
// Szenenbild gesetzt (Hüllrechteck uResBox) und vergrauen mit der Welt; Vermisstenzettel uPost0..1 (x, y, Höhe, Kopfzelle
// "erschrocken") / uPostP0..1 (Sichtbarkeit, Neigung, Seed, -) mit dem Kopf aus uCrewHeadTex 4 x uCrewRows à 256 in Grau,
// beim Farb-Gegenschlag kurz bunt und lachend (Zelle - 1).
// Je Pixel höchstens drei Zugriffe auf die großen Platten (Szene bilinear, Schlieren-Abtastung einfach, totes Bild bilinear).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uDeadTex, uThiefTex, uCreTex, uHeroTex, uBitsTex;
uniform vec2 uSceneSize, uDeadSize, uThiefSize, uCreSize, uHeroSize, uBitsSize, uCut;
uniform float uDeadOK, uSeed, uPhase, uPhaseK, uGrey, uTar, uSilence, uGloom, uSuck, uCannonT, uRestore, uBlanket;
uniform float uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uFlash, uVivid, uKontra, uStripe;
uniform vec4 uDead0, uDead1, uFunnel, uThief, uThiefP, uHero, uBomb, uReturn;
uniform vec3 uLamp, uHeart;
uniform vec4 uCre0, uCre1, uCre2, uCre3, uCreP0, uCreP1, uCreP2, uCreP3;
uniform vec4 uSplat0, uSplat1, uSplat2, uSplat3, uSplatC0, uSplatC1, uSplatC2, uSplatC3;
uniform sampler2D uCrewBodyTex, uCrewHeadTex;
uniform vec2 uCrewBodySize, uCrewHeadSize;
uniform float uCrewRows;
uniform vec4 uRes0, uRes1, uRes2, uResP0, uResP1, uResP2, uResBox, uPost0, uPost1, uPostP0, uPostP1;
const float PI = 3.14159265;

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; } return v; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float luma(vec3 c) { return dot(c, vec3(0.3, 0.55, 0.15)); }
vec3 rgb2hsv(vec3 c) {
    vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
    vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
    float d = q.x - min(q.w, q.y);
    return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + 1.0e-6)), d / (q.x + 1.0e-6), q.x);
}
vec3 hsv2rgb(vec3 c) { vec3 p = abs(fract(c.xxx + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0); return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y); }
vec3 rainbow(float k) { return hsv2rgb(vec3(0.82 * clamp(k, 0.0, 1.0), 0.85, 1.0)); }   // 0 Rot .. 1 Violett
vec3 band7(float k) { return rainbow((floor(clamp(k, 0.0, 0.999) * 7.0) + 0.5) / 7.0); }   // sieben harte Streifen
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
vec3 sceneA(vec2 uv) { return bilin(uSceneTex, clamp(uv, 0.0, 1.0) * uSceneSize, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb; }
vec3 sceneFast(vec2 uv) { return texture(uSceneTex, clamp(uv, 0.0, 1.0)).rgb; }            // Schlieren: eine Abtastung reicht
vec3 sceneD(vec2 uv) { return bilin(uDeadTex, clamp(uv, 0.0, 1.0) * uDeadSize, uDeadSize, vec2(0.0), uDeadSize - 1.0).rgb; }
// Atlaszelle (cols x rows à cw x ch), d -1..1 in der Zelle; Schwarz = frei, falls der Bogen keinen Alphakanal hat
vec4 cell(sampler2D tex, vec2 size, float idx, float cols, float rows, vec2 cs, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0 || idx < 0.0) return vec4(0.0);
    float ci = mod(idx, cols), ri = floor(idx / cols);
    vec2 lo = vec2(ci * cs.x, (rows - 1.0 - ri) * cs.y);
    vec4 s = bilin(tex, lo + (d * 0.5 + 0.5) * cs, size, lo, lo + cs - 1.0);
    s.a *= smoothstep(0.02, 0.1, dot(s.rgb, vec3(0.33)) + s.a * 0.5);
    return s;
}
// Wie tot ist der Farbton h (0..1)? Stützstellen Rot, Orange, Gelb, Grün, Türkis, Blau, Violett, (Rot)
const float HC[8] = float[8](0.0, 0.085, 0.165, 0.33, 0.5, 0.63, 0.80, 1.0);
float deadAt(float h) {
    float dv[8] = float[8](uDead0.x, uDead0.y, uDead0.z, uDead0.w, uDead1.x, uDead1.y, uDead1.z, uDead0.x);
    float d = 0.0;
    for (int i = 0; i < 7; i++) {
        if (h >= HC[i] && h <= HC[i + 1]) d = mix(dv[i], dv[i + 1], smoothstep(0.3, 0.7, (h - HC[i]) / (HC[i + 1] - HC[i])));
    }
    return d;
}
vec3 desat(vec3 c, float keep) {                                             // keep 1 = Farbe, 0 = Asche
    vec3 g = vec3(luma(c)) * vec3(0.9, 0.92, 0.98) * 0.88;
    return mix(g, c, keep);
}
vec4 splatAt(int i) { return i == 0 ? uSplat0 : (i == 1 ? uSplat1 : (i == 2 ? uSplat2 : uSplat3)); }
vec4 splatCAt(int i) { return i == 0 ? uSplatC0 : (i == 1 ? uSplatC1 : (i == 2 ? uSplatC2 : uSplatC3)); }
vec4 creAt(int i) { return i == 0 ? uCre0 : (i == 1 ? uCre1 : (i == 2 ? uCre2 : uCre3)); }
vec4 crePAt(int i) { return i == 0 ? uCreP0 : (i == 1 ? uCreP1 : (i == 2 ? uCreP2 : uCreP3)); }

const float HERO_X0 = -0.16;      // Start des Einhorns links außerhalb
const float HERO_DX = 1.34;       // Strecke in Bildbreiten
const float TRAIL_UP = 0.085;     // Mitte der Farbspur über der Fußlinie
const float CANNON_R = 0.93;      // Radius des Kanonenbogens (Bildhöhen), Mitte unter dem Bild
const vec2 CANNON_C = vec2(0.5, -0.24);

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    float heart = uHeart.z;
    // sanftes Zucken auf den Beat, Herzschlag pumpt das Bild ganz leicht
    vec2 uv = vUv + uCut;
    uv = (uv - 0.5) * (1.0 - 0.006 * uBassS * (0.4 + uGloom) - 0.004 * heart * uSilence) + 0.5;
    vec3 a = sceneA(uv);

    // ================= Maske R: wo die Farbe zurück ist (1 = bunt wie am ersten Tag) =================
    float R = uRestore;
    vec3 paintCol = vec3(0.0);                                                // nasse Farbe der Kleckse obenauf
    float paintA = 0.0;
    for (int i = 0; i < 4; i++) {
        vec4 s = splatAt(i);
        if (s.z <= 0.0 || s.w > 9.0) continue;
        vec4 sc = splatCAt(i);
        float age = s.w;
        vec2 d = (uv - s.xy) * vec2(aspect, 1.0);
        if (age < 0.0) {                                                      // der Eimer fliegt im Bogen von unten herein
            float k = 1.0 + age / 0.45;
            vec2 from = vec2(s.x < 0.5 ? -0.05 : 1.05, -0.05);
            vec2 p = mix(from, s.xy, k) + vec2(0.0, 0.22 * sin(k * PI));
            float bl = length((uv - p) * vec2(aspect, 1.0));
            float blob = smoothstep(0.03, 0.018, bl) + 0.5 * smoothstep(0.07, 0.0, bl) * (0.5 + 0.5 * noise(uv * 60.0 + t * 9.0));
            paintCol = mix(paintCol, sc.rgb, clamp(blob, 0.0, 1.0));
            paintA = max(paintA, clamp(blob, 0.0, 1.0));
            continue;
        }
        float rr = length(d);
        if (rr > s.z * 2.6) continue;                                         // Hüllkreis (Klecks + Spritzer + Nasen)
        float ang = atan(d.y, d.x);
        float grow = 1.0 - exp(-age * 9.0);                                   // klatscht auf
        float erode = smoothstep(4.2, 8.0, age);                              // franst aus und vergraut
        float spikes = pow(noise(vec2(ang * 5.0 + sc.a, sc.a)), 2.0) * 0.55 + (noise(vec2(ang * 2.0 - sc.a, 3.0)) - 0.5) * 0.4
                     + (noise(vec2(ang * 13.0, sc.a * 2.0)) - 0.5) * 0.12;
        float edge = s.z * grow * (0.8 + spikes) * (1.0 - 0.75 * erode);
        float eat = fbm(uv * vec2(aspect, 1.0) * 9.0 + sc.a) ;                // Löcher fressen sich hinein
        float m = smoothstep(edge, edge - 0.018, rr) * smoothstep(erode * 1.15 - 0.12, erode * 1.15, eat + 0.15);
        // Spritzer rings um den Klecks
        vec2 sg = floor(d / (s.z * 0.22));
        float sh = hash12(sg + sc.a);
        vec2 sp = (sg + 0.5 + (vec2(hash12(sg + 7.0 + sc.a), hash12(sg + 13.0 + sc.a)) - 0.5) * 0.7) * s.z * 0.22;
        float spr = step(0.72, sh) * smoothstep(s.z * 0.05 * (0.4 + sh), s.z * 0.02 * (0.4 + sh), length(d - sp))
                  * step(rr, s.z * 2.0 * grow) * step(s.z * 0.6, rr) * (1.0 - erode);
        // Nasen laufen nach unten
        float colx = floor(d.x / (s.z * 0.2));
        float dh = hash12(vec2(colx, sc.a));
        float halfw = sqrt(max(sq(s.z * 0.62 * grow) - sq(d.x), 0.0));
        float dripLen = step(0.6, dh) * s.z * (0.25 + 2.6 * sq(dh - 0.6) * 6.0) * smoothstep(0.2, 3.5, age) * (1.0 - erode);
        float dw = 0.1 + 0.3 * fract(dh * 7.3);
        float dxc = abs(fract(d.x / (s.z * 0.2) + (fract(dh * 3.1) - 0.5) * 0.4) - 0.5);
        float inCol = smoothstep(dw, dw * 0.6, dxc);
        float tipK = clamp((halfw + dripLen + d.y) / (s.z * 0.06), 0.0, 1.0);   // 0 an der Spitze: läuft rund zu
        float drip = smoothstep(dw * sqrt(tipK), dw * sqrt(tipK) * 0.6, dxc) * inCol * step(d.y, 0.0) * step(-d.y, halfw + dripLen) * step(0.001, halfw);
        float mm = clamp(max(m, max(spr, drip)), 0.0, 1.0);
        R = max(R, mm);
        float wet = 1.0 - smoothstep(0.15, 1.1, age);                         // erst deckende Farbe, dann zieht sie ein
        float rim = smoothstep(edge - 0.035, edge - 0.012, rr) * m * (1.0 - erode);
        float pa2 = clamp(mm * wet + rim * 0.55 + max(spr, drip * (1.0 - m)) * 0.7 * (1.0 - erode), 0.0, 1.0);
        paintCol = mix(paintCol, sc.rgb * (0.85 + 0.25 * noise(d * 40.0 + sc.a)), pa2);
        paintA = max(paintA, pa2);
    }
    // Farbspur des Einhorns: ein breites Band, das hinter ihm bunt bleibt und langsam wieder vergraut
    float heroX = -9.0;
    float ribbon = 0.0, ribbonK = 0.0;
    if (uHero.x >= 0.0) {
        float speed = HERO_DX / uHero.w;
        heroX = HERO_X0 + min(uHero.x, uHero.w + 1.0) * speed;
        float since = uHero.x - (uv.x - HERO_X0) / speed;                     // so lange ist es an dieser Stelle vorbei
        float mid = uHero.y + TRAIL_UP + 0.03 * sin(uv.x * 7.0 + uSeed) + 0.02 * sin(uv.x * 17.0);
        float wob = (fbm(vec2(uv.x * 6.0, uv.y * 9.0) + uSeed) - 0.5) * 0.12;
        float halfb = 0.17 * (1.0 - 0.55 * smoothstep(3.5, 9.0, since));
        float bandM = smoothstep(halfb, halfb - 0.05, abs(uv.y - mid) + wob);
        float fadeT = 1.0 - smoothstep(4.0, 9.0, since + (fbm(uv * 5.0 + 3.0) - 0.5) * 3.0);
        float lead = smoothstep(-0.05, 0.45, since - 0.5 * abs(uv.y - mid) / max(halfb, 0.01));   // läuft vorne spitz zu
        R = max(R, bandM * lead * fadeT);
        // direkt hinter dem Einhorn: sieben Streifen Regenbogen als Schweif
        float rk = (uv.y - (mid - 0.075)) / 0.15;
        ribbon = step(0.0, since) * (1.0 - smoothstep(0.0, 0.9, since)) * step(0.0, rk) * step(rk, 1.0)
               * smoothstep(0.0, 0.08, since + 0.02);
        ribbonK = 1.0 - rk;
    }
    // Regenbogenkanone: rings um den Bogen ist die Welt bunt
    float cannonArc = 0.0, cannonK = 0.0, cannonHead = 0.0;
    if (uCannonT >= 0.0) {
        vec2 cd = (uv - CANNON_C) * vec2(aspect, 1.0);
        float cr = length(cd);
        float ca = atan(cd.y, cd.x);                                          // PI links .. 0 rechts
        float prog = clamp(uCannonT / 0.9, 0.0, 1.0);
        float shown = step((PI - ca) / PI, prog * 1.02) * step(0.0, cd.y + 0.3);
        float fade = 1.0 - smoothstep(3.2, 5.0, uCannonT);
        float thick = 0.075 + 0.012 * uBeatPulse;
        cannonArc = smoothstep(thick, thick - 0.008, abs(cr - CANNON_R)) * shown * fade;
        cannonK = clamp((cr - CANNON_R + thick) / (2.0 * thick), 0.0, 1.0);
        float headA = PI - prog * PI;
        vec2 hp = vec2(cos(headA), sin(headA)) * CANNON_R;
        cannonHead = exp(-length(cd - hp) * 14.0) * (1.0 - smoothstep(0.85, 1.3, uCannonT));
        R = max(R, smoothstep(0.3, 0.1, abs(cr - CANNON_R)) * shown * fade);
    }
    // Konfettibombe: Farbstoß als Scheibe
    if (uBomb.x >= 0.0) {
        float br = length((uv - uBomb.yz) * vec2(aspect, 1.0));
        float rad = 1.1 * (1.0 - exp(-uBomb.x * 3.5));
        R = max(R, smoothstep(rad, rad - 0.15, br + (fbm(uv * 8.0 + uBomb.w) - 0.5) * 0.12) * (1.0 - smoothstep(1.2, 3.2, uBomb.x)));
    }
    // Rückkehr: Farbwelle breitet sich aus, dahinter ist alles wieder da
    float retRim = 0.0, retK = 0.0, retIn = 0.0;
    if (uReturn.x >= 0.0) {
        float rr = length((uv - uReturn.yz) * vec2(aspect, 1.0)) + (fbm(uv * 6.0 + uSeed) - 0.5) * 0.06;
        float rad = uReturn.x * 1.45;
        retIn = smoothstep(rad, rad - 0.05, rr);
        R = max(R, retIn);
        retK = clamp((rad - rr) / 0.2, 0.0, 1.0);
        retRim = step(rr, rad) * step(rad - 0.2, rr) * (1.0 - smoothstep(1.2, 1.9, uReturn.x));
    }
    // Stille: der Herzschlag-Punkt behält seine Farbe
    float heartDot = 0.0;
    if (uSilence > 0.01) {
        float hd = length((uv - uHeart.xy) * vec2(aspect, 1.0));
        float hr = 0.042 + 0.05 * heart;
        heartDot = smoothstep(hr, hr * 0.55, hd) * uSilence;
        R = max(R, heartDot);
    }
    float kp = smoothstep(0.0, 0.3, max(uKontra, 0.0));                       // Gegenschlag: Farbe blitzt im Grau auf
    float kn = smoothstep(0.0, 0.3, max(-uKontra, 0.0));                      // Gegenschlag: Grauland zuckt durchs Bunte
    R = clamp(max(R, kp), 0.0, 1.0);

    // ================= Die Crew wohnt im Dorf: Teil des Bilds, vergraut mit der Welt =================
    float resA = 0.0;
    if (uCrewRows > 0.5 && uv.x > uResBox.x && uv.x < uResBox.z && uv.y > uResBox.y && uv.y < uResBox.w) {
        for (int i = 0; i < 3; i++) {
            vec4 r = i == 0 ? uRes0 : (i == 1 ? uRes1 : uRes2);
            if (r.w < 0.0 || r.z <= 0.0) continue;
            vec4 p = i == 0 ? uResP0 : (i == 1 ? uResP1 : uResP2);
            float h = r.z * 0.5;
            vec2 dd = (uv - vec2(r.x, r.y + p.y + h)) * vec2(aspect, 1.0) / vec2(h * 2.0 / 3.0, h);
            if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
            float up = dd.y * 0.5 + 0.5;                                      // 0 Fuß .. 1 Kopf
            dd.x += (p.w > 0.5 ? -1.0 : 1.0) * 0.16 * p.z * up * up;          // gebeugt: der Oberkörper sinkt nach vorn
            dd.y = (dd.y + 1.0) * (1.0 + 0.05 * p.z) - 1.0;
            if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
            if (p.w > 0.5) dd.x = -dd.x;
            vec4 s = cell(uCrewBodyTex, uCrewBodySize, r.w, 4.0, uCrewRows, vec2(256.0, 384.0), dd);
            vec3 rc = mix(s.rgb, vec3(0.02, 0.02, 0.03), 0.92 * uSilence * (1.0 - R));   // Stille: nur die Silhouette
            rc = mix(rc, a, 0.16 * smoothstep(-0.55, -1.0, dd.y));            // Füße stehen im Dorf
            float al = s.a * p.x;
            a = mix(a, rc, al);
            resA = max(resA, al);
        }
    }

    // ================= Farbe stirbt nach Farbton =================
    vec3 hsv = rgb2hsv(a);
    float d = deadAt(hsv.x);
    float dying = 4.0 * d * (1.0 - d);                                        // 1 = stirbt gerade
    float flick = 0.5 + 0.5 * sin(t * 19.0 + hsv.x * 40.0 + uv.y * 30.0) * sin(t * 7.3 + uv.x * 13.0);
    float dEff = clamp(d + dying * (flick - 0.45) * 0.55, 0.0, 1.0);
    float keep = mix(1.0 - dEff, 1.0, R);
    keep *= 1.0 - 0.18 * uSuck * (1.0 - R);                                   // der Sauger bleicht alles etwas aus
    vec3 col = desat(a, keep);
    col += a * dying * flick * 0.18 * hsv.y * (1.0 - R);                      // die sterbende Farbe glüht noch einmal auf
    float satw = smoothstep(0.08, 0.3, hsv.y);

    // ================= Regenbogenland: knallbunt, wo die Farbe lebt =================
    float V = clamp(max(uVivid * (1.0 - dEff), R), 0.0, 1.0) * (1.0 - kn);
    if (V > 0.01) {
        col = max(mix(vec3(luma(col)), col, 1.0 + 0.45 * V), 0.0);            // übersatt
        col *= 1.0 + V * (0.06 + 0.1 * uBeatPulse);
        float bk = fract((uv.x * aspect * 0.55 + uv.y * 0.45) * 1.1 - t * 0.05 - uStripe / 7.0);
        col += band7(bk) * V * (0.05 + 0.06 * uBassS + 0.07 * uBeatPulse) * smoothstep(0.1, 0.8, uv.y);   // Regenbogenlicht
        vec2 sd = (uv - vec2(0.5, 1.15)) * vec2(aspect, 1.0);
        float ray = sq(noise(vec2(atan(sd.x, -sd.y) * 9.0 + t * 0.05, 1.0 + uSeed)));
        col += vec3(1.0, 0.95, 0.8) * ray * V * 0.12 * (0.6 + 0.4 * uMidS) * smoothstep(1.5, 0.3, length(sd));
        vec2 gg = uv * vec2(aspect, 1.0) * 46.0;
        vec2 gi = floor(gg);
        float gh = hash12(gi + floor(t * 3.0) * 0.37);
        vec2 gc = fract(gg) - 0.5 - (vec2(hash12(gi + 5.0), hash12(gi + 11.0)) - 0.5) * 0.6;
        float tw = step(0.982 - 0.04 * uHighS, gh) * smoothstep(0.2, 0.02, length(gc));
        col += vec3(1.0, 0.95, 1.0) * tw * V * (0.25 + 0.9 * uHighS);        // Glitzer mit den Höhen
    }

    // ---- Schlieren: Ströme zum Trichter (uSuck) oder die sterbende Farbe läuft nach unten aus
    float anyDying = max(max(max(4.0 * uDead0.x * (1.0 - uDead0.x), 4.0 * uDead0.y * (1.0 - uDead0.y)),
                             max(4.0 * uDead0.z * (1.0 - uDead0.z), 4.0 * uDead0.w * (1.0 - uDead0.w))),
                         max(max(4.0 * uDead1.x * (1.0 - uDead1.x), 4.0 * uDead1.y * (1.0 - uDead1.y)), 4.0 * uDead1.z * (1.0 - uDead1.z)));
    vec2 fd = (uFunnel.xy - uv) * vec2(aspect, 1.0);
    float fr = length(fd);
    if (uSuck > 0.02) {
        vec2 dir = fd / max(fr, 1.0e-4);
        float ang = atan(fd.y, fd.x);
        float st = noise(vec2(ang * 17.0 + uSeed, fr * 2.0 + t * 0.9)) * 0.6 + noise(vec2(ang * 43.0 - uSeed, fr * 3.5 + t * 1.5)) * 0.4;
        st = smoothstep(0.57, 0.76, st) * smoothstep(1.7, 0.2, fr) * smoothstep(0.0, 0.06, fr);
        if (st > 0.01) {
            vec2 up = uv - dir / vec2(aspect, 1.0) * (0.05 + 0.2 * st + 0.05 * sin(fr * 20.0 - t * 6.0));   // stromaufwärts
            vec3 s = sceneFast(up);
            vec3 sh = rgb2hsv(s);
            float sd = deadAt(sh.x);
            float alive = (1.0 - sd) + 4.0 * sd * (1.0 - sd);                 // tote Farben fließen nicht mehr
            vec3 sc = hsv2rgb(vec3(sh.x, min(1.0, sh.y * 1.5 + 0.1), min(1.0, sh.z * 1.15 + 0.05)));
            float pulse = 0.75 + 0.25 * sin(fr * 26.0 - t * 9.0);
            col = mix(col, sc * pulse, st * uSuck * 0.72 * clamp(alive, 0.0, 1.0) * smoothstep(0.12, 0.35, sh.y));
        }
        // am Trichter: kleiner Wirbel aus gestohlenen Farben
        float sw = exp(-fr * 16.0) * uSuck;
        col += rainbow(fract(ang / (2.0 * PI) + t * 0.6 + fr * 3.0)) * sw * (0.7 + 0.3 * uBassS);
    } else if (anyDying > 0.05 && uGrey < 0.02) {
        float n = 110.0;
        float ux = uv.x + 0.0012 * sin(uv.y * 31.0 + uv.x * 7.0);
        float cx = floor(ux * n);
        float h1 = hash12(vec2(cx, uSeed)), h2 = hash12(vec2(cx, uSeed + 5.0));
        float len = step(0.62, h1 + 0.25 * (noise(vec2(cx * 0.09, uSeed)) - 0.5)) * (0.025 + 0.085 * h2);
        float inCol = smoothstep(0.2 + 0.26 * h2, 0.1 + 0.2 * h2, abs(fract(ux * n) - 0.5));
        if (len > 0.0) {
            float k = fract(h2 * 7.0 + t * 0.11);                             // die Nase wandert
            vec3 s = sceneFast(vec2((cx + 0.5) / n, uv.y + len * (0.35 + 0.65 * k)));
            vec3 sh = rgb2hsv(s);
            float sd = deadAt(sh.x);
            float sdy = 4.0 * sd * (1.0 - sd) * smoothstep(0.25, 0.5, sh.y);
            vec3 sc = hsv2rgb(vec3(sh.x, min(1.0, sh.y * 1.3), sh.z * 0.85));
            col = mix(col, sc, sdy * inCol * 0.62 * (1.0 - R));
        }
    }

    // ================= Grauland: Rauschauflösung ins tote Bild =================
    float g = 0.0;
    if (uGrey > 0.001) {
        float thr = fbm(uv * vec2(aspect, 1.0) * 3.2 + uSeed) * 0.62 + (1.0 - uv.y) * 0.3 + 0.04;   // der Himmel stirbt zuerst
        g = smoothstep(thr - 0.05, thr + 0.03, uGrey * 1.05);
        float rimG = smoothstep(thr - 0.09, thr - 0.03, uGrey * 1.05) * (1.0 - g);
        g *= 1.0 - R;
        if (g > 0.003) {
            vec3 dc = uDeadOK > 0.5 ? sceneD(uv) : vec3(luma(a)) * vec3(0.78, 0.8, 0.84) + vec3(0.02);
            if (resA > 0.003) dc = mix(dc, vec3(luma(a)) * vec3(0.78, 0.8, 0.84) + vec3(0.02), resA);   // die Crew steht auch im toten Bild
            col = mix(col, dc, g);
        }
        col = mix(col, vec3(0.78, 0.78, 0.8), rimG * 0.45 * (1.0 - R));       // Aschesaum an der Grenze
    }
    // ================= Grauland: dunkel und weiß (Schwarz-Weiß-Kurve, Lichter bleichen aus) =================
    float Mfog = max(g, kn * (1.0 - R));
    float M = max(Mfog, 0.65 * dEff * satw * (1.0 - R));                      // schon tote Farben fallen ins Dunkle
    if (M > 0.003) {
        float l = luma(col);
        float dk = l * l * 0.6 + l * 0.12;
        float wh = smoothstep(0.42, 0.72, l);
        vec3 bw = mix(vec3(dk) * vec3(0.9, 0.96, 1.08), vec3(0.93, 0.94, 0.97), wh * 0.92);
        col = mix(col, bw, M);
    }
    // nasse Farbe der Kleckse, Eimer im Flug
    col = mix(col, paintCol, paintA);

    // ================= Graue Gestalten =================
    for (int i = 0; i < 4; i++) {
        vec4 c = creAt(i);
        if (c.w < 0.0 || c.z <= 0.0) continue;
        vec4 p = crePAt(i);
        float sz = c.z * (1.0 + 0.07 * p.y) * 0.5;
        vec2 dd = (uv - vec2(c.x, c.y + sz)) * vec2(aspect, 1.0) / sz;
        if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
        dd.x += 0.012 * sin(t * 0.7 + p.z) + 0.04 * p.y * sin(t * 40.0);      // schwankt, zuckt
        if (p.w > 0.5) dd.x = -dd.x;
        vec4 s = cell(uCreTex, uCreSize, c.w, 4.0, 3.0, vec2(256.0), dd);
        float dis = noise(dd * 5.0 + p.z) * 0.6 + noise(dd * 14.0 - p.z) * 0.4;
        float vis = smoothstep(p.x + 0.06, p.x - 0.1, dis * 0.9) * smoothstep(0.0, 0.12, p.x);
        vec3 sc = mix(vec3(luma(s.rgb)), s.rgb, 0.12 + 0.88 * R) * (0.72 + 0.15 * p.y + 0.1 * uBassS);
        sc = mix(sc, col, 0.18 * smoothstep(0.2, -0.9, dd.y));                // Füße stehen im Dunst
        col = mix(col, sc, s.a * vis * (1.0 - 0.6 * uSilence));
        col += vec3(0.55) * s.a * (1.0 - vis) * step(0.02, p.x) * (1.0 - p.x) * 0.2;   // löst sich als Asche auf
    }

    // ================= Der Farbdieb =================
    if (uThiefP.x > 0.01) {
        float h = uThief.z * 0.5;
        vec2 dd = (uv - vec2(uThief.x, uThief.y + h)) * vec2(aspect, 1.0) / vec2(h * 2.0 / 3.0, h);
        if (abs(dd.x) < 1.0 && abs(dd.y) < 1.0) {
            dd.x += 0.008 * sin(t * 0.9 + dd.y * 2.0);                         // wiegt sich
            if (uThiefP.w > 0.5) dd.x = -dd.x;
            vec4 s = cell(uThiefTex, uThiefSize, uThief.w, 4.0, 2.0, vec2(256.0, 384.0), dd);
            if (uThiefP.z < 0.999) s = mix(cell(uThiefTex, uThiefSize, uThiefP.y, 4.0, 2.0, vec2(256.0, 384.0), dd), s, uThiefP.z);
            float dis = noise(dd * vec2(4.0, 6.0) + uSeed) * 0.6 + noise(dd * vec2(11.0, 16.0) - uSeed) * 0.4;
            float vis = smoothstep(uThiefP.x + 0.06, uThiefP.x - 0.1, dis * 0.9) * smoothstep(0.0, 0.1, uThiefP.x);
            vec3 sc = s.rgb * (0.9 - 0.45 * uSilence);
            col = mix(col, sc, s.a * vis);
            col += vec3(0.5, 0.5, 0.55) * s.a * (1.0 - vis) * (1.0 - uThiefP.x) * 0.25;
        }
    }

    // ================= Vermisstenzettel: "VERMISST: DIE FARBE VON ..." =================
    if (uCrewRows > 0.5) {
        for (int i = 0; i < 2; i++) {
            vec4 po = i == 0 ? uPost0 : uPost1;
            vec4 pp = i == 0 ? uPostP0 : uPostP1;
            if (po.z <= 0.0 || pp.x <= 0.01) continue;
            float h = po.z * 0.5;
            vec2 d0 = (uv - po.xy) * vec2(aspect, 1.0);
            if (abs(d0.x) > po.z * 0.72 || abs(d0.y) > po.z * 0.72) continue; // Hüllrechteck
            vec2 dd = rot(pp.y + 0.04 * sin(t * 1.3 + pp.z)) * d0 / vec2(h * 0.72, h);
            float fl = 0.5 - dd.y * 0.5;                                      // 0 oben (angepinnt) .. 1 unten (weht)
            float wind = 0.5 + 0.8 * uMidS + 0.5 * uBeatPulse;
            dd.x += 0.09 * fl * fl * sin(t * 2.6 + pp.z + dd.y * 3.0) * wind;
            dd.y += 0.035 * fl * sin(t * 3.1 + dd.x * 4.0 + pp.z) * wind;
            // Schatten auf der Wand
            vec2 ds = dd + vec2(-0.08, 0.06);
            col *= 1.0 - 0.3 * pp.x * step(abs(ds.x), 1.0) * step(abs(ds.y), 1.0);
            if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
            float fold = dd.x * 0.72 - dd.y - 1.36;                           // Ecke unten rechts ist umgeknickt
            if (fold > 0.0) continue;
            float wave = sin(t * 2.6 + pp.z + dd.y * 3.0) * fl;
            vec3 paper = vec3(0.93, 0.91, 0.85) * (0.9 + 0.07 * noise(dd * 7.0 + pp.z) + 0.07 * wave);
            paper *= 1.0 - 0.25 * smoothstep(-0.2, 0.0, fold);                // Knick wirft Schatten, Rückseite dunkler
            vec2 hd = (vec2(dd.x * 0.72, dd.y - 0.1)) / 0.56;                 // Foto: quadratisch, etwas über der Mitte
            if (abs(hd.x) < 1.0 && abs(hd.y) < 1.0) {
                float colK = max(kp, R);                                      // Farbe zurück: das Foto ist bunt und lacht
                vec3 back = mix(vec3(0.62, 0.62, 0.65), band7(fract(hd.y * 0.5 + 0.5)) * 0.9, colK);
                paper = back * (0.9 + 0.1 * noise(hd * 30.0 + pp.z));
                vec4 s = cell(uCrewHeadTex, uCrewHeadSize, po.w - step(0.5, kp), 4.0, uCrewRows, vec2(256.0), hd * 1.04);
                vec3 ph = mix(vec3(luma(s.rgb)) * vec3(0.95, 0.96, 1.0), s.rgb, colK);
                paper = mix(paper, ph, s.a);
                paper *= 0.92 + 0.08 * hash12(floor(hd * 90.0) + floor(t * 12.0));   // Kopierrauschen
            }
            float pin = smoothstep(0.075, 0.05, length(vec2(dd.x * 0.72, dd.y - 0.93)));
            paper = mix(paper, mix(vec3(0.25, 0.25, 0.28), vec3(0.95, 0.2, 0.25), max(kp, R)), pin);
            col = mix(col, paper, pp.x);
        }
    }

    // ================= Grauland: trüb, Nebelbänke ziehen durchs Bild =================
    if (Mfog > 0.003) {
        vec2 fp = vec2(uv.x * aspect * 1.5 + t * 0.03, uv.y * 2.6 - t * 0.01);
        float f = fbm(fp + uSeed) * 0.8 + 0.2 * noise(fp * 3.1 - t * 0.04);
        float fog = smoothstep(0.38, 0.78, f + (0.5 - uv.y) * 0.45 + 0.06 * uBassS);
        col = mix(col, vec3(0.78, 0.8, 0.84) * (0.85 + 0.15 * f), fog * 0.62 * Mfog);
    }

    // ================= Teer tropft von oben =================
    if (uTar > 0.005) {
        float tarM = 0.0, tarHi = 0.0;
        for (int L = 0; L < 2; L++) {
            float n = L == 0 ? 34.0 : 21.0;
            float cx = floor(uv.x * n);
            float h1 = hash12(vec2(cx, 11.0 + float(L) * 7.0 + floor(uSeed)));
            float h2 = hash12(vec2(cx, 23.0 + float(L) * 3.0));
            float h3 = hash12(vec2(cx, 37.0 + float(L)));
            if (h1 < 0.38) continue;
            float len = (0.06 + 0.5 * h2 * h2) * uTar * (0.85 + 0.15 * sin(t * 0.3 + h3 * 6.0)) + 0.012 * sin(t * 0.8 + h3 * 9.0) * uTar;
            float xc = (cx + 0.5 + (h3 - 0.5) * 0.4) / n;
            float w = (0.1 + 0.22 * h3) / n;
            float dx = abs(uv.x - xc);
            float tipY = 1.0 - len;
            float body = smoothstep(w, w * 0.75, dx) * step(tipY, uv.y);
            float tipR = w * 1.45;
            float tip = smoothstep(tipR, tipR * 0.8, length(vec2(dx, (uv.y - tipY) / aspect * 0.7)));
            // einzelner Tropfen fällt
            float fall = fract(t * (0.12 + 0.1 * h2) + h3);
            float dy = tipY - fall * fall * (tipY + 0.1);
            float drop = smoothstep(w * 0.9, w * 0.6, length(vec2(dx, (uv.y - dy) / aspect * 0.55))) * step(0.5, h2) * step(0.15, uTar);
            float m = max(max(body, tip), drop);
            tarHi = max(tarHi, m * smoothstep(w * 0.55, w * 0.2, abs(uv.x - xc + w * 0.35)));
            tarM = max(tarM, m);
        }
        float top = smoothstep(0.0, 0.012, uv.y - (1.0 - 0.035 * uTar * (0.7 + 0.6 * noise(vec2(uv.x * 30.0, uSeed)))));
        tarM = max(tarM, top);
        tarM *= 1.0 - retIn;
        tarM *= 1.0 - uSilence * smoothstep(0.16, 0.07, length((uv - uHeart.xy) * vec2(aspect, 1.0)));
        col = mix(col, vec3(0.015, 0.015, 0.02) + vec3(0.22, 0.24, 0.3) * tarHi * 0.5, tarM * 0.96);
    }

    // ================= Ascheregen =================
    if (uGrey > 0.02) {
        for (int L = 0; L < 2; L++) {
            float sc = L == 0 ? 16.0 : 27.0;
            vec2 p = uv * vec2(aspect, 1.0) * sc + vec2(t * (0.25 + 0.2 * float(L)) + 0.4 * sin(t * 0.3 + uv.y * 3.0), t * (1.1 + 0.6 * float(L)));
            vec2 id = floor(p);
            float h = hash12(id + float(L) * 17.0);
            vec2 c = fract(p) - 0.5 - (vec2(hash12(id + 3.0), hash12(id + 9.0)) - 0.5) * 0.6;
            float fl = smoothstep(0.09 + 0.05 * h, 0.02, length(c)) * step(0.55, h);
            col = mix(col, vec3(0.92, 0.92, 0.96) * (0.75 + 0.25 * h), fl * uGrey * 0.7 * (1.0 - 0.7 * R));
        }
    }

    // ================= Das Einhorn galoppiert, Regenbogenschweif =================
    if (uHero.x >= 0.0) {
        col = mix(col, band7(ribbonK) * (0.9 + 0.2 * sin(uv.x * 90.0 - t * 20.0)), ribbon * 0.85);
        if (uHero.x < uHero.w + 0.6) {
            float hsz = 0.15;
            float bob = 0.018 * abs(sin(uHero.x * 13.0 * PI / 4.0));
            vec2 dd = (uv - vec2(heroX, uHero.y + hsz + bob)) * vec2(aspect, 1.0) / hsz;
            if (abs(dd.x) < 1.0 && abs(dd.y) < 1.0) {
                vec4 s = cell(uHeroTex, uHeroSize, uHero.z, 8.0, 1.0, vec2(256.0), dd);
                col = mix(col, s.rgb * 1.08, s.a);
            }
            // Glitzer stiebt hinter den Hufen auf
            for (int k = 0; k < 10; k++) {
                float fk = float(k);
                float lifeK = fract(t * (1.3 + 0.9 * hash12(vec2(fk, 2.0))) + hash12(vec2(fk, 5.0)));
                vec2 sp = vec2(heroX - 0.03 - 0.16 * lifeK * (0.5 + hash12(vec2(fk, 9.0))), uHero.y + 0.02 + 0.2 * hash12(vec2(fk, 7.0)) * sin(lifeK * PI));
                float gl = smoothstep(0.012, 0.0, length((uv - sp) * vec2(aspect, 1.0)));
                col += rainbow(hash12(vec2(fk, 4.0))) * gl * (1.0 - lifeK) * 1.8;
            }
        }
    }
    // ================= Regenbogenkanone: der Bogen selbst =================
    if (uCannonT >= 0.0) {
        col = mix(col, band7(1.0 - cannonK) * (1.0 + 0.25 * uBeatPulse), cannonArc * 0.82);
        col += vec3(1.0, 0.95, 0.8) * cannonHead * 1.6;
    }
    // ================= Konfetti =================
    if (uBomb.x >= 0.0) {
        float age = uBomb.x;
        float fadeC = 1.0 - smoothstep(2.4, 3.3, age);
        for (int k = 0; k < 16; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, uBomb.w)), h2 = hash12(vec2(fk, uBomb.w + 3.0)), h3 = hash12(vec2(fk, uBomb.w + 8.0));
            float an = h1 * 2.0 * PI;
            vec2 v = vec2(cos(an), sin(an) * 0.8 + 0.35) * (0.35 + 0.75 * h2);
            vec2 p = uBomb.yz + v * (1.0 - exp(-age * 1.7)) / 1.7 / vec2(aspect, 1.0) * 1.6 + vec2(0.0, -0.16 * age * age);
            float sz = 0.03 + 0.025 * h3;
            vec2 dd = (uv - p) * vec2(aspect, 1.0) / sz;
            if (abs(dd.x) >= 1.42 || abs(dd.y) >= 1.42) continue;
            dd = rot(age * (h3 - 0.5) * 9.0 + h1 * 6.0) * dd;
            vec4 s = cell(uBitsTex, uBitsSize, mod(fk + floor(uBomb.w), 16.0), 8.0, 2.0, vec2(128.0), dd);
            col = mix(col, s.rgb * 1.1, s.a * fadeC);
        }
        // Papierschnipsel (prozedural), damit es auch ohne Bogen stiebt
        vec2 g2 = uv * vec2(aspect, 1.0) * 22.0 + vec2(0.0, age * 5.0);
        vec2 id = floor(g2);
        float hh = hash12(id + uBomb.w);
        float br = length((uv - uBomb.yz) * vec2(aspect, 1.0));
        float inBlast = step(br, 1.2 * (1.0 - exp(-age * 3.0)));
        vec2 cc = rot(age * 6.0 * (hh - 0.5) + hh * 6.0) * (fract(g2) - 0.5);
        float chip = step(0.8, hh) * step(abs(cc.x), 0.16) * step(abs(cc.y), 0.07);
        col = mix(col, rainbow(fract(hh * 7.0)), chip * inBlast * fadeC * 0.9);
    }
    // ================= Rückkehr: Regenbogenfront der Welle =================
    if (uReturn.x >= 0.0) {
        col = mix(col, band7(retK) * 1.2, retRim * 0.8);
        col += vec3(1.0, 0.9, 0.95) * exp(-uReturn.x * 5.0) * 0.6;
    }
    // Trauerflor: je grauer die Welt, desto enger die Vignette; der Bass ist der Herzschlag
    float rr = length((vUv - 0.5) * vec2(1.0, 1.15));
    float gloom = max(uGloom * (1.0 - 0.8 * uRestore) * (1.0 - retIn) * (1.0 - kp), kn);
    col *= 1.0 - smoothstep(0.62 - 0.22 * gloom - 0.05 * uBassS * gloom, 0.95, rr) * (0.25 + 0.5 * gloom);
    col = mix(col, col * vec3(0.93, 0.96, 1.04), 0.6 * gloom);

    // ================= Stille: dunkel, nur der Punkt schlägt =================
    if (uSilence > 0.01) {
        float hd = length((uv - uHeart.xy) * vec2(aspect, 1.0));
        vec3 dark = vec3(luma(col)) * 0.3;
        col = mix(col, dark, uSilence * (1.0 - heartDot) * (1.0 - retIn) * (1.0 - 0.9 * R));
        vec3 beatCol = mix(vec3(1.0, 0.25, 0.4), rainbow(fract(t * 0.05)), 0.25);
        float halo = exp(-hd * (9.0 - 3.0 * heart)) * (0.25 + 0.75 * heart);
        col = mix(col, mix(col, beatCol, 0.8) * (1.0 + 0.5 * heart), heartDot * (1.0 - retIn));
        col += beatCol * halo * 0.55 * uSilence * (1.0 - retIn);
        float ring = smoothstep(0.012, 0.0, abs(hd - (0.05 + 0.5 * (1.0 - heart)))) * heart * (1.0 - heart) * 3.0;
        col += beatCol * ring * 0.35 * uSilence * (1.0 - retIn);              // Welle läuft vom Herzen weg
    }
    // ================= Regenbogen-Ampel oben: sieben Punkte, jeder stirbt mit seiner Farbe =================
    {
        vec2 q = (vUv - vec2(0.5, 0.955)) * vec2(aspect, 1.0);
        float idx = floor(q.x / 0.036 + 3.5);
        if (idx >= 0.0 && idx <= 6.0 && abs(q.y) < 0.02) {
            float dv = idx < 0.5 ? uDead0.x : (idx < 1.5 ? uDead0.y : (idx < 2.5 ? uDead0.z : (idx < 3.5 ? uDead0.w
                     : (idx < 4.5 ? uDead1.x : (idx < 5.5 ? uDead1.y : uDead1.z)))));
            dv = max(dv, uGrey) * (1.0 - retIn) * (1.0 - uRestore);
            vec2 c = vec2((idx - 3.0) * 0.036, 0.0);
            float dot1 = smoothstep(0.012, 0.009, length(q - c));
            vec3 dc = mix(hsv2rgb(vec3(HC[int(idx)], 0.85, 1.0)), vec3(0.32, 0.32, 0.35), dv);
            dc *= 1.0 + 0.5 * 4.0 * dv * (1.0 - dv) * sin(t * 20.0);         // flackert im Sterben
            col = mix(col, dc, dot1 * 0.85 * (1.0 - uBlanket));
        }
    }
    // ================= Unter der Decke: nur die Taschenlampe zeigt die Welt =================
    if (uBlanket > 0.001) {
        float ld = length((vUv - uLamp.xy) * vec2(aspect, 1.0));
        float lampM = smoothstep(uLamp.z, uLamp.z * 0.55, ld + (noise(vUv * 30.0 + t) - 0.5) * 0.01);
        float folds = fbm(vec2(vUv.x * 5.0 + 0.6 * sin(vUv.y * 4.0), vUv.y * 2.5) + uSeed);
        vec3 cloth = vec3(0.035, 0.03, 0.05) * (0.5 + folds) + vec3(0.05, 0.04, 0.02) * exp(-ld * 3.0);
        vec3 lit = col * vec3(1.12, 1.03, 0.82) * (0.85 + 0.15 * smoothstep(uLamp.z, 0.0, ld));
        col = mix(col, mix(cloth, lit, lampM), uBlanket);
    }
    col += vec3(1.0, 0.96, 1.0) * uFlash * 0.35;
    // ohne Musik: die Welt hält den Atem an
    float breath = 0.5 + 0.5 * sin(t * 0.6);
    col *= mix(0.72 + 0.1 * breath, 1.0, live);
    col *= 1.0 - 0.2 * pow(length(vUv - 0.5) * 1.3, 2.5);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
