#version 140
// Krampusnacht: das festlichste Weihnachtsdorf (uSceneTex) verliert in Wellen sein Licht (uPhase 0 Heiligabend, 1 Licht um
// Licht, 2 Krampusnacht, 3 Stille Nacht). Oben stehen sieben Kerzen (prozedural, Lage uCandles = Fußlinie, Größe); uOut0/uOut1
// = je Kerzenplatz 0..1 gelöscht (Platz 0 links .. 6 rechts). Unter jeder Kerze liegt ein senkrechter Streifen des Dorfs mit
// ausgefranstem Rand: geht die Kerze aus, fällt ihr Streifen von oben her ins dunkle Bild (uDarkTex: Lichter aus, blauschwarz),
// die übrigen strahlen daneben weiter. uNight = Krampusnacht (eiskalte Kurve, Schneesturm, rote Augenpaare, Atemwolken
// uBreath0..3 = x, y, Stärke, Richtung), uChains = rostige Ketten mit Schellen wachsen von oben herab und rasseln (uRattle),
// uSilence = Dunkel der Stillen Nacht mit der einen Kerze uCandle (Fuß x, y, Flackern).
// Heiligabend, wo es hell ist: wärmer und goldener als das Bild, Lichterketten uGar0..2 (x0, y0, x1, y1) mit Durchhang uGarSag
// als Lauflicht (uStripe rückt je Beat), Fensterglühen mit dem Bass, Glitzer auf dem Schnee mit den Höhen, sanfter Schneefall.
// Der Krampus uFig (x, Fuß y, Höhe, Zelle) / uFigP (Sichtbarkeit, vorige Zelle + 8 wenn gespiegelt, Mischung, gespiegelt) aus uFigTex 4x2 à
// 256x384; goldene Lichtfunken ziehen als Ströme in seinen Korb uBasket mit uSuck.
// Licht kehrt zurück, wo die Maske R gilt: Laternen uLan0..3 (x, y, Radius, Alter) / uLanP (Seed, Seite, Lebensdauer),
// Lichtspur des Schlittens uSleigh (Alter, Flughöhe, Bild, Flugzeit; uSleighTex 8x1 à 256), Glocken uBellT (Lichtwellen vom
// Kirchturm uTower), Wunderkerzen uSpark (Alter, x, y, Seed; uBitsTex 8x2 à 128), Rückkehr-Welle uReturn (Alter, x, y), alles
// kurz uRestore. Unter der Decke uBlanket mit Taschenlampe uLamp (x, y, Radius). Gestalten uCre0..3 / uCreP (4x3 à 256).
// uKontra = Gegenschlag im Takt: > 0 ein Schlag Lichterglanz mitten in der Finsternis, < 0 ein Schlag Finsternis im Hellen.
// Crew (nur wenn uCrewRows > 0): Dorfbewohner uRes0..2 (x, Fuß y, Höhe, Zelle) / uResP0..2 (Sichtbarkeit, Sprung, geduckt,
// gespiegelt) aus uCrewBodyTex 4 x uCrewRows à 256x384 (Hüllrechteck uResBox), sie stehen im Licht oder im Dunkeln wie das
// Dorf; die Liste des Krampus uPost0..1 (x, y, Höhe, Kopfzelle "erschrocken") / uPostP0..1 (Sichtbarkeit, Neigung, Seed, -)
// mit dem Kopf aus uCrewHeadTex 4 x uCrewRows à 256, kalt und blass, beim Licht-Gegenschlag warm und lachend (Zelle - 1).
// Je Pixel höchstens zwei Zugriffe auf die großen Platten (Szene und dunkles Bild, je bilinear, nur wo sie zu sehen sind).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uDarkTex, uFigTex, uCreTex, uSleighTex, uBitsTex;
uniform vec2 uSceneSize, uDarkSize, uFigSize, uCreSize, uSleighSize, uBitsSize, uCut, uTower;
uniform float uDarkOK, uSeed, uPhase, uPhaseK, uNight, uChains, uSilence, uGloom, uSuck, uBellT, uRestore, uBlanket;
uniform float uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uFlash, uVivid, uKontra, uStripe, uRattle;
uniform vec4 uOut0, uOut1, uBasket, uFig, uFigP, uSleigh, uSpark, uReturn, uCandles;
uniform vec3 uLamp, uCandle, uGarSag;
uniform vec4 uGar0, uGar1, uGar2;
uniform vec4 uCre0, uCre1, uCre2, uCre3, uCreP0, uCreP1, uCreP2, uCreP3;
uniform vec4 uLan0, uLan1, uLan2, uLan3, uLanP0, uLanP1, uLanP2, uLanP3;
uniform vec4 uBreath0, uBreath1, uBreath2, uBreath3;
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
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
vec3 sceneA(vec2 uv) { return bilin(uSceneTex, clamp(uv, 0.0, 1.0) * uSceneSize, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb; }
vec3 sceneD(vec2 uv) { return bilin(uDarkTex, clamp(uv, 0.0, 1.0) * uDarkSize, uDarkSize, vec2(0.0), uDarkSize - 1.0).rgb; }
// Atlaszelle (cols x rows à cw x ch), d -1..1 in der Zelle; Schwarz = frei, falls der Bogen keinen Alphakanal hat
vec4 cell(sampler2D tex, vec2 size, float idx, float cols, float rows, vec2 cs, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0 || idx < 0.0) return vec4(0.0);
    float ci = mod(idx, cols), ri = floor(idx / cols);
    vec2 lo = vec2(ci * cs.x, (rows - 1.0 - ri) * cs.y);
    vec4 s = bilin(tex, lo + (d * 0.5 + 0.5) * cs, size, lo, lo + cs - 1.0);
    s.a *= smoothstep(0.02, 0.1, dot(s.rgb, vec3(0.33)) + s.a * 0.5);
    return s;
}
// Wie weit ist die Kerze auf Platz i (0 links .. 6 rechts) aus?
float outAt(float i) {
    return i < 0.5 ? uOut0.x : (i < 1.5 ? uOut0.y : (i < 2.5 ? uOut0.z : (i < 3.5 ? uOut0.w
         : (i < 4.5 ? uOut1.x : (i < 5.5 ? uOut1.y : uOut1.z)))));
}
// Eiskalte Kurve der Krampusnacht: Schatten saufen blauschwarz ab, Schnee bleibt fahl weiß
vec3 coldCurve(vec3 c, float k) {
    float l = luma(c);
    vec3 dk = vec3(l * l * 0.75 + l * 0.2) * vec3(0.62, 0.84, 1.3);
    vec3 bw = mix(dk, vec3(0.74, 0.82, 0.95), smoothstep(0.34, 0.7, l) * 0.9);
    return mix(c, bw, k);
}
vec4 lanAt(int i) { return i == 0 ? uLan0 : (i == 1 ? uLan1 : (i == 2 ? uLan2 : uLan3)); }
vec4 lanPAt(int i) { return i == 0 ? uLanP0 : (i == 1 ? uLanP1 : (i == 2 ? uLanP2 : uLanP3)); }
vec4 creAt(int i) { return i == 0 ? uCre0 : (i == 1 ? uCre1 : (i == 2 ? uCre2 : uCre3)); }
vec4 crePAt(int i) { return i == 0 ? uCreP0 : (i == 1 ? uCreP1 : (i == 2 ? uCreP2 : uCreP3)); }
vec4 breathAt(int i) { return i == 0 ? uBreath0 : (i == 1 ? uBreath1 : (i == 2 ? uBreath2 : uBreath3)); }

// Eine Kerze in Kerzen-Einheiten q (x seitlich, y 0 = Fuß; Wachs bis 0.52, Docht, Flamme bis etwa 1): o = wie weit aus
// (0 brennt .. 1 aus), fl = Flackern 0..1 (Bass), ph = eigene Phase. Rauchfähnchen, wenn sie verlischt und danach.
void candle(inout vec3 col, vec2 q, float o, float fl, float ph, float t) {
    if (abs(q.x) > 1.0 || q.y < -0.04 || q.y > 2.0) return;
    float burn = 1.0 - o;
    float dying = 4.0 * o * (1.0 - o);
    float hd = length(vec2(q.x, (q.y - 0.74) * 0.8));
    col += vec3(1.0, 0.68, 0.28) * exp(-hd * hd * 7.0) * (0.3 + 0.22 * fl + 0.06 * sin(t * 8.0 + ph)) * burn;   // Lichthof
    float top = 0.52 - 0.025 * cos(q.x * 11.0);
    float body = smoothstep(0.155, 0.125, abs(q.x)) * smoothstep(-0.015, 0.01, q.y) * smoothstep(top + 0.02, top - 0.02, q.y);
    vec3 wax = vec3(0.8, 0.1, 0.08) * (0.5 + 0.7 * smoothstep(0.16, 0.0, abs(q.x + 0.04)));
    wax += vec3(1.0, 0.55, 0.2) * smoothstep(0.12, 0.55, q.y) * 0.5 * burn;                 // vom eigenen Licht beschienen
    wax = mix(wax, vec3(luma(wax) + 0.12) * vec3(0.55, 0.66, 0.95), 0.85 * o);              // aus: kalt und blass
    col = mix(col, wax, body * 0.96);
    float wick = smoothstep(0.03, 0.012, abs(q.x)) * step(0.5, q.y) * smoothstep(0.63, 0.59, q.y);
    col = mix(col, mix(vec3(0.04), vec3(1.0, 0.35, 0.08), dying * (0.6 + 0.4 * sin(t * 30.0 + ph))), wick);   // glimmt nach
    if (burn > 0.02) {
        float fh = (0.4 + 0.07 * sin(t * 9.0 + ph * 3.0) + 0.14 * fl) * (0.35 + 0.65 * burn)
                 * (1.0 - 0.45 * dying * (0.5 + 0.5 * sin(t * 43.0 + ph)));
        float yy = (q.y - 0.57) / max(fh, 0.02);
        if (yy > 0.0 && yy < 1.0) {
            float lean = (0.05 * sin(t * 6.3 + ph * 5.0) + 0.03 * sin(t * 14.7 + ph)) * yy * yy;
            float wp = 0.115 * sqrt(yy) * (1.0 - yy) * 2.6 + 0.004;
            float ax = abs(q.x - lean);
            float m = smoothstep(wp, wp * 0.55, ax);
            vec3 fc = mix(vec3(1.0, 0.5, 0.08), vec3(1.0, 0.96, 0.75), smoothstep(wp, wp * 0.15, ax * 1.5) * smoothstep(1.0, 0.25, yy));
            fc = mix(vec3(0.3, 0.45, 1.0), fc, smoothstep(0.02, 0.2, yy));
            col = mix(col, fc * 1.35, m * min(1.0, burn * 3.0));
        }
    }
    if (o > 0.25) {
        float sy = q.y - 0.6;
        if (sy > 0.0) {
            float sx = 0.09 * sin(sy * 6.0 - t * 2.2 + ph) * sy + 0.03 * sin(sy * 14.0 - t * 3.3 + ph * 2.0);
            float sw = 0.03 + 0.09 * sy;
            float sm = smoothstep(sw, sw * 0.25, abs(q.x - sx)) * smoothstep(1.4, 0.3, sy) * smoothstep(0.0, 0.06, sy);
            float str = dying * 0.85 + smoothstep(0.5, 1.0, o) * 0.3 * (0.55 + 0.45 * sin(sy * 9.0 - t * 2.6 + ph));
            col = mix(col, vec3(0.72, 0.74, 0.8), sm * str);
        }
    }
}

const float SL_X0 = -0.16;        // Start des Schlittens links außerhalb
const float SL_DX = 1.34;         // Strecke in Bildbreiten
const float BELL_V = 0.85;        // Lichtwellen der Glocken: Bildhöhen je Sekunde

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    // Kettenrasseln: kurzes Bildzittern; der Bass pumpt das Bild ganz leicht
    vec2 uv = vUv + uCut;
    uv.x += 0.0035 * uRattle * sin(t * 97.0 + uv.y * 31.0);
    uv = (uv - 0.5) * (1.0 - 0.006 * uBassS * (0.4 + uGloom) - 0.004 * uCandle.z * uSilence) + 0.5;
    vec2 ua = uv * vec2(aspect, 1.0);
    float kp = smoothstep(0.0, 0.3, max(uKontra, 0.0));                       // Gegenschlag: Lichterglanz blitzt in der Finsternis auf
    float kn = smoothstep(0.0, 0.3, max(-uKontra, 0.0));                      // Gegenschlag: Finsternis zuckt durchs Helle

    // ================= Maske R: wo das Licht zurück ist (1 = hell wie am Heiligabend) =================
    float R = uRestore;
    float glow = 0.0;                                                         // warmer Schein obenauf (Laternen, Glocken)
    vec4 lanObj = vec4(0.0);                                                  // die Laternen selbst
    for (int i = 0; i < 4; i++) {
        vec4 s = lanAt(i);
        if (s.z <= 0.0 || s.w > 90.0) continue;
        vec4 sp = lanPAt(i);
        float age = s.w;
        vec2 pos = s.xy;
        float rad = 0.07, spin = 0.0, die = 0.0, lit = 1.0;
        float fl = 0.88 + 0.12 * sin(t * 13.0 + sp.x) * sin(t * 7.1 + sp.x * 2.0);
        if (age < 0.0) {                                                      // die Laterne fliegt im Bogen von unten herein
            float k = 1.0 + age / 0.45;
            vec2 from = vec2(sp.y < 0.0 ? -0.05 : 1.05, -0.05);
            pos = mix(from, s.xy, k) + vec2(0.0, 0.22 * sin(k * PI));
            spin = (1.0 - k) * 5.0 * sp.y;
        } else {
            die = smoothstep(sp.z - 2.6, sp.z, age);                          // die Flamme wird kleiner und verlischt
            lit = (1.0 - die) * fl * (1.0 - 0.5 * die * step(0.5, fract(t * 9.0 + sp.x)));
            rad = s.z * (1.0 - exp(-age * 7.0)) * (1.0 - 0.85 * die) * (0.93 + 0.07 * fl);
        }
        vec2 d = (uv - pos) * vec2(aspect, 1.0);
        float rr = length(d);
        if (rr > rad * 1.35 + 0.07) continue;                                 // Hüllkreis
        float edge = rr + (noise(ua * 7.0 + sp.x + t * 0.7) - 0.5) * 0.3 * rad;   // weicher, flackernder Rand
        float m = smoothstep(rad, rad * 0.45, edge);
        R = max(R, m * (age < 0.0 ? 0.5 : 1.0));
        glow += exp(max(-rr * rr / max(rad * rad * 0.2, 1.0e-4), -60.0)) * 0.3 * lit;
        vec2 q = rot(spin) * d / 0.026;                                       // Laternen-Einheiten: Gehäuse ±0.62 x ±1
        if (abs(q.x) < 1.6 && abs(q.y) < 2.0) {
            float frame = step(abs(q.x), 0.62) * step(abs(q.y), 1.0);
            float glass = step(abs(q.x), 0.46) * step(abs(q.y), 0.76) * step(0.07, abs(q.x));
            float roof = step(1.0, q.y) * step(q.y, 1.42) * step(abs(q.x), (1.5 - q.y) * 1.7);
            float ring = smoothstep(0.1, 0.04, abs(length(q - vec2(0.0, 1.62)) - 0.2));
            vec3 oc = mix(vec3(0.1, 0.07, 0.05), vec3(1.0, 0.8, 0.36) * (0.25 + 1.2 * lit), glass);
            float al = max(max(frame, roof), ring) * (1.0 - smoothstep(sp.z - 0.4, sp.z, age));
            lanObj = mix(lanObj, vec4(oc, 1.0), al);
        }
    }
    // Lichtspur des Schlittens: ein breites Band, das hinter ihm hell bleibt und langsam wieder verlischt
    float sleighX = -9.0, trailM = 0.0, trailSince = 0.0, trailMid = 0.0;
    if (uSleigh.x >= 0.0) {
        float speed = SL_DX / uSleigh.w;
        sleighX = SL_X0 + min(uSleigh.x, uSleigh.w + 1.0) * speed;
        trailSince = uSleigh.x - (uv.x - SL_X0) / speed;                      // so lange ist er an dieser Stelle vorbei
        trailMid = uSleigh.y + 0.07 * sin(uv.x * PI) + 0.012 * sin(uv.x * 11.0 + uSeed);
        float wob = (noise(vec2(uv.x * 6.0, uv.y * 9.0) + uSeed) - 0.5) * 0.12;
        float halfb = 0.24 * (1.0 - 0.55 * smoothstep(3.5, 9.0, trailSince));
        float bandM = smoothstep(halfb, halfb - 0.1, abs(uv.y - trailMid) + wob);
        float fadeT = 1.0 - smoothstep(4.0, 9.0, trailSince + (noise(uv * 5.0 + 3.0) - 0.5) * 3.0);
        float lead = smoothstep(-0.05, 0.45, trailSince - 0.5 * abs(uv.y - trailMid) / max(halfb, 0.01));   // läuft vorne spitz zu
        trailM = bandM * lead * fadeT;
        R = max(R, trailM);
    }
    // Alle Glocken läuten: goldene Lichtwellen laufen vom Kirchturm über das Bild
    float bellRing = 0.0, bellR = 9.0, bellFade = 0.0;
    if (uBellT >= 0.0) {
        bellR = length((uv - uTower) * vec2(aspect, 1.0)) + (noise(ua * 5.0 + uSeed) - 0.5) * 0.03;
        bellFade = 1.0 - smoothstep(3.2, 5.0, uBellT);
        for (int k = 0; k < 4; k++) {
            float ag = uBellT - float(k) * 0.5;
            if (ag <= 0.0) continue;
            float rad = ag * BELL_V;
            bellRing += smoothstep(0.035, 0.0, abs(bellR - rad)) * exp(max(-ag * 0.8, -60.0)) + 0.25 * smoothstep(0.14, 0.0, rad - bellR) * step(bellR, rad) * exp(max(-ag * 1.2, -60.0));
        }
        float rad0 = uBellT * BELL_V;
        R = max(R, smoothstep(rad0, rad0 - 0.14, bellR) * bellFade);
        glow += exp(max(-bellR * 7.0, -60.0)) * bellFade * 0.6;
    }
    // Wunderkerzen: Lichtstoß als Scheibe
    if (uSpark.x >= 0.0) {
        float br = length((uv - uSpark.yz) * vec2(aspect, 1.0));
        float rad = 1.1 * (1.0 - exp(-uSpark.x * 3.5));
        R = max(R, smoothstep(rad, rad - 0.15, br + (noise(ua * 8.0 + uSpark.w) - 0.5) * 0.12) * (1.0 - smoothstep(1.2, 3.2, uSpark.x)));
    }
    // Rückkehr: Lichtwelle breitet sich aus, dahinter brennt alles wieder
    float retRim = 0.0, retK = 0.0, retIn = 0.0;
    if (uReturn.x >= 0.0) {
        float rr = length((uv - uReturn.yz) * vec2(aspect, 1.0)) + (noise(ua * 6.0 + uSeed) - 0.5) * 0.06;
        float rad = uReturn.x * 1.45;
        retIn = smoothstep(rad, rad - 0.05, rr);
        R = max(R, retIn);
        retK = clamp((rad - rr) / 0.2, 0.0, 1.0);
        retRim = step(rr, rad) * step(rad - 0.2, rr) * (1.0 - smoothstep(1.2, 1.9, uReturn.x));
    }
    // Stille Nacht: im Schein der einen Kerze ist das Dorf noch da
    float candleLit = 0.0, cdist = 9.0;
    if (uSilence > 0.01) {
        cdist = length((uv - uCandle.xy - vec2(0.0, 0.09)) * vec2(aspect, 1.0));
        float cr = 0.2 + 0.05 * uCandle.z + 0.01 * sin(t * 11.0);
        candleLit = smoothstep(cr, cr * 0.15, cdist) * uSilence;
        R = max(R, candleLit * 0.85);
    }
    R = clamp(max(R, kp), 0.0, 1.0);

    // ================= Sieben Streifen, sieben Kerzen: wo ist das Dorf schon finster? =================
    float xw = uv.x + (noise(vec2(uv.y * 7.0, uSeed)) - 0.5) * 0.034 + (noise(ua * 36.0 + uSeed) - 0.5) * 0.011;
    float zi = floor(clamp(xw, 0.0, 0.9999) * 7.0);
    float o = clamp(outAt(zi), 0.0, 1.0);
    float dying = 4.0 * o * (1.0 - o);                                        // 1 = die Kerze verlischt gerade
    float zd = o, zrim = 0.0;
    if (o > 0.001 && o < 0.999) {                                             // die Finsternis fällt von der Kerze herab
        float thr = fbm(ua * 3.2 + uSeed) * 0.5 + (1.0 - uv.y) * 0.42 + 0.04;
        zd = smoothstep(thr - 0.05, thr + 0.03, o * 1.05);
        zrim = smoothstep(thr - 0.1, thr - 0.03, o * 1.05) * (1.0 - zd);
    }
    float g = clamp(max(zd, kn) * (1.0 - R), 0.0, 1.0);                       // 1 = dunkles Bild
    float V = 1.0 - g;                                                        // 1 = Lichterglanz
    float NK = max(uNight, kn);                                               // wie sehr die Krampusnacht regiert

    // ================= Das Dorf: hell (golden) und dunkel (eiskalt) =================
    vec3 a = vec3(0.0);
    if (g < 0.997 || uDarkOK < 0.5) a = sceneA(uv);
    vec3 col = vec3(0.0);
    float snowy = 0.0;
    if (V > 0.003) {
        float l = luma(a);
        float sat = max(a.r, max(a.g, a.b)) - min(a.r, min(a.g, a.b));
        float warm = clamp((a.r - a.b) * 2.4, 0.0, 1.0);
        vec3 lit = a * vec3(1.1, 1.0, 0.84);                                  // wärmer und goldener als das Bild
        lit = max(mix(vec3(luma(lit)), lit, 1.22), 0.0);
        lit *= 1.0 + 0.06 + 0.08 * uBeatPulse;
        float win = smoothstep(0.5, 0.82, l) * warm;                          // Fenster und Lichter glühen mit dem Bass
        lit += a * vec3(1.0, 0.82, 0.45) * win * (0.1 + 0.6 * uBassS + 0.22 * uBeatPulse);
        lit += vec3(1.0, 0.72, 0.3) * 0.05 * uVivid * smoothstep(0.9, 0.2, uv.y) * (0.6 + 0.4 * uMidS);   // goldener Dunst über dem Platz
        lit *= 1.0 - dying * (0.3 + 0.3 * sin(t * 37.0 + zi * 5.0) * sin(t * 11.3 + zi)) * (1.0 - R);     // der Streifen flackert
        lit *= 1.0 - 0.14 * uSuck * (1.0 - R);                                // der Korb zieht Licht ab
        snowy = smoothstep(0.55, 0.8, l) * (1.0 - smoothstep(0.1, 0.32, sat));
        col = lit;
    }
    if (g > 0.003) {
        vec3 dc = uDarkOK > 0.5 ? sceneD(uv) : vec3(luma(a)) * vec3(0.22, 0.3, 0.5) + vec3(0.0, 0.004, 0.012);
        dc = coldCurve(dc, 0.3 + 0.55 * NK);
        col = mix(col, dc, g);
    }
    col += vec3(1.0, 0.45, 0.12) * zrim * 0.5 * (1.0 - R);                    // letzter Glutsaum an der Grenze

    // ================= Die Crew wohnt im Dorf: im Licht oder im Dunkeln wie alles andere =================
    if (uCrewRows > 0.5 && uv.x > uResBox.x && uv.x < uResBox.z && uv.y > uResBox.y && uv.y < uResBox.w) {
        for (int i = 0; i < 3; i++) {
            vec4 r = i == 0 ? uRes0 : (i == 1 ? uRes1 : uRes2);
            if (r.w < 0.0 || r.z <= 0.0) continue;
            vec4 p = i == 0 ? uResP0 : (i == 1 ? uResP1 : uResP2);
            float h = r.z * 0.5;
            vec2 dd = (uv - vec2(r.x, r.y + p.y + h)) * vec2(aspect, 1.0) / vec2(h * 2.0 / 3.0, h);
            if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
            float up = dd.y * 0.5 + 0.5;                                      // 0 Fuß .. 1 Kopf
            dd.x += (p.w > 0.5 ? -1.0 : 1.0) * 0.16 * p.z * up * up;          // geduckt: der Oberkörper sinkt nach vorn
            if (abs(dd.x) >= 1.0) continue;
            if (p.w > 0.5) dd.x = -dd.x;
            vec4 s = cell(uCrewBodyTex, uCrewBodySize, r.w, 4.0, uCrewRows, vec2(256.0, 384.0), dd);
            vec3 rc = mix(s.rgb * vec3(1.08, 1.0, 0.88), coldCurve(s.rgb * 0.5, 0.75), g);
            rc = mix(rc, vec3(0.012, 0.014, 0.024), 0.93 * uSilence * (1.0 - R));   // Stille Nacht: nur die Silhouette
            rc = mix(rc, col, 0.16 * smoothstep(-0.55, -1.0, dd.y));          // Füße stehen im Schnee
            col = mix(col, rc, s.a * p.x);
        }
    }

    // ================= Lichterketten quer über den Platz: Lauflicht im Takt =================
    for (int k = 0; k < 3; k++) {
        vec4 gr = k == 0 ? uGar0 : (k == 1 ? uGar1 : uGar2);
        float sag = k == 0 ? uGarSag.x : (k == 1 ? uGarSag.y : uGarSag.z);
        float w = gr.z - gr.x;
        if (w <= 0.001) continue;
        float gx = (uv.x - gr.x) / w;
        if (gx < 0.0 || gx > 1.0) continue;
        float swing = 0.006 * NK * g * sin(t * 2.3 + gx * 5.0 + float(k));    // im Sturm schaukeln sie
        float yc = mix(gr.y, gr.w, gx) - sag * 4.0 * gx * (1.0 - gx) + swing * sin(gx * PI);
        float dy = uv.y - yc;
        if (abs(dy) > 0.04) continue;
        float nb = floor(w * (26.0 + 3.0 * float(k)) + 0.5);
        float bi = floor(gx * nb);
        float bx = (bi + 0.5) / nb;
        float byc = mix(gr.y, gr.w, bx) - sag * 4.0 * bx * (1.0 - bx) + swing * sin(bx * PI) - 0.009;
        vec2 bd = vec2((gx - bx) * w * aspect, uv.y - byc);
        float bl = length(bd * vec2(1.0, 0.85));
        col = mix(col, col * 0.3, smoothstep(0.003, 0.001, abs(dy)) * 0.6);   // das Kabel
        float on = mod(bi + float(k) - uStripe + 24.0, 3.0) < 0.5 ? 1.0 : 0.24;   // jede dritte Birne hell, rückt je Beat
        float kind = mod(bi + float(k) * 2.0, 4.0);
        vec3 bc = kind < 0.5 ? vec3(1.0, 0.76, 0.3) : (kind < 1.5 ? vec3(1.0, 0.28, 0.2) : (kind < 2.5 ? vec3(1.0, 0.93, 0.75) : vec3(0.3, 0.9, 0.4)));
        float core = smoothstep(0.0085, 0.0055, bl);
        float halo = exp(max(-bl * bl * 2400.0, -60.0));
        float lv = V * (0.75 + 0.25 * live);
        col = mix(col, bc * (0.3 + 1.0 * on), core * lv);
        col += bc * halo * on * lv * (0.4 + 0.25 * uBeatPulse + 0.2 * uBassS);
        col = mix(col, vec3(0.03, 0.04, 0.07), core * g * 0.85);              // erloschene Birne
    }

    // ================= Heiligabend: Glitzer auf dem Schnee, sanfter Schneefall =================
    if (V > 0.01) {
        vec2 gg = ua * 46.0;
        vec2 gi = floor(gg);
        float gh = hash12(gi + floor(t * 3.0) * 0.37);
        vec2 gc = fract(gg) - 0.5 - (vec2(hash12(gi + 5.0), hash12(gi + 11.0)) - 0.5) * 0.6;
        float tw = step(0.975 - 0.05 * uHighS, gh) * smoothstep(0.2, 0.02, length(gc));
        col += vec3(1.0, 0.95, 0.85) * tw * V * (0.15 + 0.85 * snowy) * (0.3 + 1.0 * uHighS);
    }
    float calm = max(V, 0.6 * uSilence);
    if (calm > 0.01) {
        for (int L = 0; L < 2; L++) {
            float fl = float(L);
            vec2 p = ua * (11.0 + 8.0 * fl) + vec2(0.5 * sin(t * 0.3 + uv.y * 3.0 + fl), t * (0.7 + 0.45 * fl));
            vec2 id = floor(p);
            float h = hash12(id + fl * 17.0);
            vec2 c = fract(p) - 0.5 - (vec2(hash12(id + 3.0), hash12(id + 9.0)) - 0.5) * 0.6;
            float flake = smoothstep(0.075 + 0.04 * h, 0.015, length(c)) * step(0.62, h);
            col = mix(col, vec3(1.0, 0.97, 0.92) * (0.8 + 0.2 * h), flake * calm * 0.6);
        }
    }

    // ---- goldene Lichtfunken ziehen als Ströme aus dem Bild in den Korb des Krampus (uSuck)
    if (uSuck > 0.02) {
        vec2 fd = (uBasket.xy - uv) * vec2(aspect, 1.0);
        float fr = length(fd);
        float ang = atan(fd.y, fd.x);
        float lanes = 46.0;
        float ai = floor(ang / (2.0 * PI) * lanes);
        float af = fract(ang / (2.0 * PI) * lanes) - 0.5;
        float lh = hash12(vec2(ai, floor(uSeed)));
        if (lh > 0.35) {
            float rp = fr * (5.0 + 3.0 * lh) + t * (0.9 + 1.3 * lh) + lh * 7.0;   // läuft nach innen
            float ri = floor(rp), rf = fract(rp) - 0.5;
            float sh = hash12(vec2(ai * 1.7, ri));
            float wav = 0.25 * sin(rp * 2.0 + lh * 9.0);                      // die Bahn schlängelt sich
            float tail = smoothstep(0.3, -0.15, rf) * smoothstep(-0.5, -0.32, rf);   // Schweif zeigt nach außen
            float dotv = smoothstep(0.2, 0.0, abs(af - wav) * (1.0 + fr * 4.0)) * tail * step(0.45, sh);
            float reach = smoothstep(1.5, 0.3, fr) * smoothstep(0.015, 0.07, fr);
            col += vec3(1.0, 0.8, 0.35) * dotv * reach * uSuck * V * (0.9 + 0.5 * uBassS);
        }
        col += vec3(1.0, 0.72, 0.25) * exp(max(-fr * 15.0, -60.0)) * uSuck * (0.8 + 0.3 * sin(t * 9.0));   // im Korb glimmt es
    }

    // ================= Krampusnacht: Schneesturm in schrägen Streifen, Böen =================
    float stormK = g * (0.4 + 0.6 * NK) * (1.0 - 0.9 * uSilence);
    if (stormK > 0.01) {
        float gust = 0.55 + 0.45 * sin(t * 0.7 + uv.x * 2.0 + 3.0 * noise(vec2(t * 0.25, uSeed)));
        vec2 pr = rot(-1.05) * ua;
        for (int L = 0; L < 3; L++) {
            float fl = float(L);
            float sc = 13.0 + 9.0 * fl;
            vec2 p = vec2(pr.x * sc + 0.4 * sin(t * 0.5 + fl * 2.0), pr.y * sc * 0.2 + t * (5.0 + 2.5 * fl) * (0.75 + 0.5 * gust));
            vec2 id = floor(p);
            float h = hash12(id + fl * 17.0);
            vec2 c = fract(p) - 0.5;
            c.x -= (hash12(id + 3.0) - 0.5) * 0.6;
            float streak = smoothstep(0.1 + 0.05 * h, 0.0, abs(c.x)) * smoothstep(0.5, 0.12, abs(c.y)) * step(0.52 - 0.22 * gust - 0.1 * uBassS, h);
            col = mix(col, vec3(0.78, 0.86, 1.0) * (0.6 + 0.4 * h), streak * stormK * (0.6 - 0.12 * fl));
        }
        float veil = noise(vec2(ua.x * 1.3 - t * 0.9, ua.y * 2.2 + t * 0.25) + uSeed) * 0.65 + noise(vec2(ua.x * 3.1 - t * 1.7, ua.y * 4.0) + 7.0) * 0.35;
        veil = smoothstep(0.48, 0.85, veil + 0.12 * uBassS + 0.12 * gust - 0.06);
        col = mix(col, vec3(0.5, 0.58, 0.74), veil * 0.42 * stormK);          // eine Bö fegt weiß durchs Bild
    }

    // ================= Rote Augenpaare blinzeln in den dunklen Ecken =================
    float eyeK = g * NK * (1.0 - 0.6 * uSilence);
    if (eyeK > 0.05 && uv.y < 0.72) {
        vec2 eg = ua * 5.5;
        vec2 ei = floor(eg);
        float e0 = hash12(ei + 0.5);
        float life = t / 5.5 + e0 * 5.0;
        float epoch = floor(life), lk = fract(life);
        float eh = hash12(ei + epoch * 7.3 + floor(uSeed));
        if (eh > 0.9 - 0.08 * uNight) {
            vec2 ec = fract(eg) - 0.5 - (vec2(hash12(ei + epoch + 2.0), hash12(ei + epoch + 9.0)) - 0.5) * 0.45;
            float op = smoothstep(0.0, 0.07, lk) * smoothstep(1.0, 0.92, lk) * smoothstep(0.0, 0.035, abs(fract(t * 0.37 + eh * 9.0) - 0.5));
            if (op > 0.05) {
                float sep = 0.07 + 0.025 * fract(eh * 31.0);
                vec2 ed = vec2((abs(ec.x) - sep) / 0.034, ec.y / (0.027 * op));
                float el = length(ed);
                float darkW = smoothstep(0.2, 0.06, luma(col));               // nur wo es wirklich dunkel ist
                col += (vec3(1.0, 0.1, 0.04) * smoothstep(1.0, 0.45, el) * 1.4 + vec3(0.6, 0.02, 0.0) * exp(max(-el * el * 0.25, -60.0)) * 0.35 * op) * eyeK * darkW;
            }
        }
    }

    // ================= Gestalten der Krampusnacht =================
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
        vec3 sc = s.rgb * mix(vec3(0.62, 0.74, 1.0), vec3(1.05, 1.0, 0.9), R) * (0.7 + 0.15 * p.y + 0.12 * uBassS);
        sc = mix(sc, col, 0.18 * smoothstep(0.2, -0.9, dd.y));                // Füße stehen im Schneetreiben
        col = mix(col, sc, s.a * vis * (1.0 - 0.6 * uSilence));
        col += vec3(0.6, 0.68, 0.85) * s.a * (1.0 - vis) * step(0.02, p.x) * (1.0 - p.x) * 0.2;   // zerstiebt als Schnee
    }

    // ================= Der Krampus =================
    if (uFigP.x > 0.01) {
        float h = uFig.z * 0.5;
        vec2 dd = (uv - vec2(uFig.x, uFig.y + h)) * vec2(aspect, 1.0) / vec2(h * 2.0 / 3.0, h);
        if (abs(dd.x) < 1.0 && abs(dd.y) < 1.0) {
            dd.x += 0.008 * sin(t * 0.9 + dd.y * 2.0) + 0.012 * uRattle * sin(t * 60.0);   // wiegt sich, die Ketten rasseln
            vec2 dc = vec2(uFigP.w > 0.5 ? -dd.x : dd.x, dd.y);
            vec4 s = cell(uFigTex, uFigSize, uFig.w, 4.0, 2.0, vec2(256.0, 384.0), dc);
            if (uFigP.z < 0.999) {                                             // vorige Pose (ab 8 = gespiegelt) blendet aus
                vec2 dp = vec2(uFigP.y > 7.5 ? -dd.x : dd.x, dd.y);
                s = mix(cell(uFigTex, uFigSize, mod(uFigP.y, 8.0), 4.0, 2.0, vec2(256.0, 384.0), dp), s, uFigP.z);
            }
            float dis = noise(dd * vec2(4.0, 6.0) + uSeed) * 0.6 + noise(dd * vec2(11.0, 16.0) - uSeed) * 0.4;
            float vis = smoothstep(uFigP.x + 0.06, uFigP.x - 0.1, dis * 0.9) * smoothstep(0.0, 0.1, uFigP.x);
            vec3 sc = s.rgb * mix(vec3(0.95), vec3(0.72, 0.82, 1.05), g) * (0.92 - 0.5 * uSilence);
            col = mix(col, sc, s.a * vis);
            col += vec3(0.55, 0.62, 0.8) * s.a * (1.0 - vis) * (1.0 - uFigP.x) * 0.25;
        }
    }
    // ---- Atemwolken in der Kälte (Krampus und Dorfbewohner)
    for (int i = 0; i < 4; i++) {
        vec4 b = breathAt(i);
        if (b.z <= 0.01) continue;
        vec2 b0 = (uv - b.xy) * vec2(aspect, 1.0);
        if (abs(b0.x) > 0.17 || b0.y < -0.06 || b0.y > 0.15) continue;        // Hüllrechteck
        for (int k = 0; k < 2; k++) {
            float ag = fract(t * 0.36 + float(k) * 0.5 + float(i) * 0.23);
            vec2 pp = vec2(b.w * (0.015 + 0.1 * ag), 0.008 + 0.055 * ag * ag);
            float rad = 0.012 + 0.045 * ag;
            float dd = length(b0 - pp) + (noise(ua * 26.0 + t * 0.8 + float(i) * 5.0) - 0.5) * 0.014;
            float puff = smoothstep(rad, rad * 0.25, dd) * smoothstep(0.0, 0.12, ag) * sq(1.0 - ag);
            col = mix(col, vec3(0.72, 0.78, 0.9), puff * 0.42 * b.z);
        }
    }

    // ================= Die Liste des Krampus: "WAR NICHT ARTIG: ..." =================
    if (uCrewRows > 0.5) {
        for (int i = 0; i < 2; i++) {
            vec4 po = i == 0 ? uPost0 : uPost1;
            vec4 pp = i == 0 ? uPostP0 : uPostP1;
            if (po.z <= 0.0 || pp.x <= 0.01) continue;
            float h = po.z * 0.5;
            vec2 d0 = (uv - po.xy) * vec2(aspect, 1.0);
            if (abs(d0.x) > po.z * 0.72 || abs(d0.y) > po.z * 0.72) continue; // Hüllrechteck
            vec2 dd = rot(pp.y + 0.04 * sin(t * 1.3 + pp.z)) * d0 / vec2(h * 0.72, h);
            float fl = 0.5 - dd.y * 0.5;                                      // 0 oben (angenagelt) .. 1 unten (weht)
            float wind = 0.6 + 0.9 * uMidS + 0.5 * uBeatPulse + 0.8 * stormK;
            dd.x += 0.09 * fl * fl * sin(t * 2.6 + pp.z + dd.y * 3.0) * wind;
            dd.y += 0.035 * fl * sin(t * 3.1 + dd.x * 4.0 + pp.z) * wind;
            vec2 ds = dd + vec2(-0.08, 0.06);                                 // Schatten auf der Wand
            col *= 1.0 - 0.3 * pp.x * step(abs(ds.x), 1.0) * step(abs(ds.y), 1.0);
            if (abs(dd.x) >= 1.0 || abs(dd.y) >= 1.0) continue;
            float torn = -1.0 + 0.05 * abs(fract(dd.x * 5.0 + pp.z) - 0.5) + 0.03 * noise(vec2(dd.x * 14.0, pp.z));
            if (dd.y < torn) continue;                                        // unten ist der Zettel abgerissen
            float lightK = max(kp, R);                                        // Licht zurück: das Foto ist warm und lacht
            float wave = sin(t * 2.6 + pp.z + dd.y * 3.0) * fl;
            vec3 paper = mix(vec3(0.6, 0.66, 0.74), vec3(0.94, 0.86, 0.66), 0.35 + 0.65 * lightK)
                       * (0.86 + 0.1 * noise(dd * 7.0 + pp.z) + 0.07 * wave);
            paper *= 1.0 - 0.3 * smoothstep(0.75, 1.0, max(abs(dd.x), abs(dd.y)));   // Ränder vergilbt
            vec2 hd = (vec2(dd.x * 0.72, dd.y - 0.1)) / 0.56;                 // Foto: quadratisch, etwas über der Mitte
            if (abs(hd.x) < 1.0 && abs(hd.y) < 1.0) {
                vec3 back = mix(vec3(0.3, 0.36, 0.48), vec3(0.95, 0.72, 0.3), lightK);
                paper = back * (0.9 + 0.1 * noise(hd * 30.0 + pp.z));
                vec4 s = cell(uCrewHeadTex, uCrewHeadSize, po.w - step(0.5, kp), 4.0, uCrewRows, vec2(256.0), hd * 1.04);
                vec3 ph = mix(vec3(luma(s.rgb)) * vec3(0.7, 0.82, 1.05), s.rgb, lightK);
                paper = mix(paper, ph, s.a);
                paper *= 0.92 + 0.08 * hash12(floor(hd * 90.0) + floor(t * 12.0));
            }
            float cu = dd.x * 0.9 + dd.y * 0.5;                               // drei Krallenspuren quer über das Foto
            float claw = smoothstep(0.17, 0.05, abs(fract(cu * 7.0) - 0.5)) * step(0.0, cu) * step(cu, 3.0 / 7.0)
                       * smoothstep(-0.62, -0.45, dd.y) * smoothstep(0.5, 0.3, dd.y) * smoothstep(1.0, 0.8, abs(dd.x));
            paper = mix(paper, vec3(0.07, 0.03, 0.03), claw * 0.8 * (1.0 - 0.6 * kp));
            float nail = smoothstep(0.075, 0.05, length(vec2(dd.x * 0.72, dd.y - 0.93)));
            paper = mix(paper, vec3(0.2, 0.13, 0.1) + vec3(0.25, 0.22, 0.2) * smoothstep(0.05, 0.0, length(vec2(dd.x * 0.72 + 0.015, dd.y - 0.945))), nail);
            col = mix(col, paper, pp.x);
        }
    }

    // ================= Rostige Ketten mit Schellen hängen von oben herab und rasseln =================
    if (uChains > 0.005) {
        float bi = floor(uv.x * 7.0 + 0.5);                                   // zwischen den Kerzen
        float top = 1.0 - uv.y;
        if (bi >= 1.0 && bi <= 6.0 && top < 0.6) {
            float h1 = hash12(vec2(bi, 11.0 + floor(uSeed))), h2 = hash12(vec2(bi, 23.0 + floor(uSeed)));
            float len = (0.14 + 0.3 * h2) * uChains * step(0.2, h1);
            float lw = 0.0085;                                                // halbe Gliedbreite (Bildhöhen)
            if (len > 0.0 && top < len + lw * 5.0) {
                float sway = (0.007 * sin(t * 1.1 + h1 * 20.0) + 0.008 * uRattle * sin(t * 70.0 + h2 * 30.0)
                              + 0.004 * uBassS * sin(t * 23.0 + h1 * 9.0)) * (top / 0.3);
                float dx = (uv.x - bi / 7.0 - sway) * aspect;
                if (abs(dx) < lw * 2.6) {
                    float ly = top / (lw * 2.4);
                    float li = floor(ly), lf = (fract(ly) - 0.5) * 2.0;
                    float ringd = abs(length(vec2(dx / lw, lf * 1.15)) - 0.82);
                    float link = mod(li, 2.0) < 0.5 ? smoothstep(0.34, 0.2, ringd)                       // Glied von vorn
                                                    : smoothstep(0.34, 0.2, abs(dx) / lw) * step(abs(lf), 1.0);   // Glied von der Seite
                    link *= step(top, len);
                    float bell = smoothstep(lw * 2.3, lw * 1.9, length(vec2(dx, top - len - lw * 1.8)));   // Schelle am Ende
                    float slit = bell * smoothstep(lw * 0.32, lw * 0.14, abs(top - len - lw * 2.5)) * step(abs(dx), lw * 1.2);
                    float hi = smoothstep(lw * 0.9, 0.0, abs(dx + lw * 0.4));
                    vec3 cc = mix(vec3(0.13, 0.075, 0.05), vec3(0.3, 0.2, 0.09), bell) + vec3(0.3, 0.36, 0.5) * hi * (0.25 + 0.3 * bell);
                    cc = mix(cc, vec3(0.01), slit);
                    cc *= mix(1.0, 1.6, R) * (1.0 - 0.8 * uSilence);
                    col = mix(col, cc, max(link, bell) * 0.96 * (1.0 - retIn));
                }
            }
        }
    }

    // ================= Der Schlitten des Weihnachtsmanns fegt durchs Dorf, Lichtspur mit Sternenstaub =================
    if (uSleigh.x >= 0.0) {
        float young = 1.0 - smoothstep(0.0, 7.0, trailSince);
        if (trailM > 0.003) {
            vec2 sg = ua * 50.0 + vec2(0.0, t * 0.9);                         // der Staub rieselt langsam
            vec2 si = floor(sg);
            float sh = hash12(si + floor(t * 2.5 + hash12(si) * 4.0) * 0.61);
            vec2 sc = fract(sg) - 0.5 - (vec2(hash12(si + 5.0), hash12(si + 11.0)) - 0.5) * 0.5;
            float star = smoothstep(0.2, 0.03, length(sc)) + smoothstep(0.045, 0.0, min(abs(sc.x), abs(sc.y))) * smoothstep(0.42, 0.1, length(sc));
            col += vec3(1.0, 0.86, 0.5) * star * step(0.88 - 0.3 * young, sh) * trailM * (0.5 + 1.3 * young);
            col += vec3(1.0, 0.72, 0.3) * trailM * 0.12 * young;
        }
        float tail = step(0.0, trailSince) * (1.0 - smoothstep(0.0, 1.1, trailSince));
        col += vec3(1.0, 0.85, 0.5) * exp(max(-abs(uv.y - trailMid + 0.01) * 55.0, -60.0)) * tail * (0.8 + 0.3 * sin(uv.x * 90.0 - t * 20.0));
        if (uSleigh.x < uSleigh.w + 0.6) {
            float hsz = uCandles.w * 0.5;
            float sy = uSleigh.y + 0.07 * sin(sleighX * PI) + 0.012 * sin(sleighX * 11.0 + uSeed);
            vec2 dd = (uv - vec2(sleighX, sy)) * vec2(aspect, 1.0) / hsz;
            if (abs(dd.x) < 1.0 && abs(dd.y) < 1.0) {
                dd = rot(0.22 * cos(sleighX * PI)) * dd;                      // steigt und sinkt mit der Bahn
                vec4 s = cell(uSleighTex, uSleighSize, uSleigh.z, 8.0, 1.0, vec2(256.0), dd);
                col = mix(col, s.rgb * 1.1, s.a);
            }
            for (int k = 0; k < 10; k++) {                                    // Sternenstaub stiebt hinter den Kufen auf
                float fk = float(k);
                float lifeK = fract(t * (1.3 + 0.9 * hash12(vec2(fk, 2.0))) + hash12(vec2(fk, 5.0)));
                vec2 sp = vec2(sleighX - 0.04 - 0.2 * lifeK * (0.5 + hash12(vec2(fk, 9.0))), sy - 0.03 + 0.12 * (hash12(vec2(fk, 7.0)) - 0.5) - 0.08 * lifeK * lifeK);
                float gl = smoothstep(0.013, 0.0, length((uv - sp) * vec2(aspect, 1.0)));
                col += mix(vec3(1.0, 0.8, 0.35), vec3(1.0, 0.97, 0.9), hash12(vec2(fk, 4.0))) * gl * (1.0 - lifeK) * 1.8;
            }
        }
    }
    // ================= Alle Glocken läuten: Lichtwellen und die Glocke im Turm =================
    if (uBellT >= 0.0) {
        col += vec3(1.0, 0.8, 0.38) * bellRing * bellFade * (0.75 + 0.25 * uBeatPulse);
        vec2 bq = (uv - uTower) * vec2(aspect, 1.0) / 0.05;
        if (abs(bq.x) < 1.6 && abs(bq.y) < 1.6) {
            bq = rot(0.55 * sin(uBellT * 6.5) * bellFade) * (bq - vec2(0.0, 1.0)) + vec2(0.0, 1.0);   // schwingt um die Aufhängung
            float wy = bq.y > 0.3 ? 0.52 * sqrt(max(1.0 - sq((bq.y - 0.3) / 0.55), 0.0)) : 0.52 + 0.36 * sq(clamp((0.3 - bq.y) / 1.0, 0.0, 1.0));
            float dome = smoothstep(wy, wy - 0.08, abs(bq.x)) * step(-0.7, bq.y) * step(bq.y, 0.85);
            float clap = smoothstep(0.17, 0.11, length(bq - vec2(0.0, -0.82)));
            vec3 gold = vec3(1.0, 0.74, 0.22) * (0.55 + 0.75 * smoothstep(0.5, -0.3, abs(bq.x + 0.15)));
            col = mix(col, gold, max(dome, clap) * bellFade);
        }
    }
    // ================= Wunderkerzen: sprühende Sterne und fliegende Kleinigkeiten =================
    if (uSpark.x >= 0.0) {
        float age = uSpark.x;
        float fadeC = 1.0 - smoothstep(2.4, 3.3, age);
        for (int k = 0; k < 3; k++) {
            float fk = float(k);
            float ak = age - fk * 0.14;
            if (ak <= 0.0) continue;
            vec2 c = uSpark.yz + vec2((fk - 1.0) * 0.21, 0.08 * (hash12(vec2(fk, uSpark.w)) - 0.5));
            vec2 d = (uv - c) * vec2(aspect, 1.0);
            float r = length(d);
            if (r > 0.23) continue;
            float burn = smoothstep(0.0, 0.12, ak) * (1.0 - smoothstep(1.7, 2.7, ak));
            float an = atan(d.y, d.x) / (2.0 * PI) * 44.0;
            float rayLen = 0.035 + 0.185 * sq(hash12(vec2(floor(an) + fk * 50.0, floor(t * 26.0))));
            float ray = smoothstep(0.34, 0.08, abs(fract(an) - 0.5)) * step(r, rayLen) * (0.25 + 0.75 * smoothstep(rayLen * 0.55, rayLen, r));
            float tip = smoothstep(0.012, 0.0, abs(r - rayLen)) * smoothstep(0.3, 0.05, abs(fract(an) - 0.5));
            col += (vec3(1.0, 0.82, 0.45) * ray * 1.1 + vec3(1.0, 0.97, 0.88) * tip * 1.6 + vec3(1.0, 0.9, 0.7) * exp(max(-r * 38.0, -60.0)) * 1.3) * burn;
            float stick = smoothstep(0.004, 0.002, abs(d.x)) * step(d.y, 0.0) * step(-0.2, d.y);   // der Draht
            col = mix(col, vec3(0.25, 0.24, 0.26), stick * burn * 0.8);
        }
        for (int k = 0; k < 16; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, uSpark.w)), h2 = hash12(vec2(fk, uSpark.w + 3.0)), h3 = hash12(vec2(fk, uSpark.w + 8.0));
            float an = h1 * 2.0 * PI;
            vec2 v = vec2(cos(an), sin(an) * 0.8 + 0.35) * (0.35 + 0.75 * h2);
            vec2 p = uSpark.yz + v * (1.0 - exp(-age * 1.7)) / 1.7 / vec2(aspect, 1.0) * 1.6 + vec2(0.0, -0.16 * age * age);
            float sz = 0.03 + 0.025 * h3;
            vec2 dd = (uv - p) * vec2(aspect, 1.0) / sz;
            if (abs(dd.x) >= 1.42 || abs(dd.y) >= 1.42) continue;
            dd = rot(age * (h3 - 0.5) * 9.0 + h1 * 6.0) * dd;
            vec4 s = cell(uBitsTex, uBitsSize, mod(fk + floor(uSpark.w), 16.0), 8.0, 2.0, vec2(128.0), dd);
            col = mix(col, s.rgb * 1.1, s.a * fadeC);
        }
        // Funkenregen (prozedural), damit es auch ohne Bogen sprüht
        vec2 g2 = ua * 30.0 + vec2(0.0, age * 6.0);
        vec2 id = floor(g2);
        float hh = hash12(id + uSpark.w);
        float br = length((uv - uSpark.yz) * vec2(aspect, 1.0));
        float inBlast = step(br, 1.2 * (1.0 - exp(-age * 3.0)));
        vec2 cc = fract(g2) - 0.5 - (vec2(hash12(id + 4.0), hash12(id + 8.0)) - 0.5) * 0.6;
        float sparkle = step(0.8, hh) * smoothstep(0.16, 0.02, length(cc * vec2(1.0, 0.45))) * step(0.3, fract(t * 11.0 + hh * 7.0));
        col += mix(vec3(1.0, 0.75, 0.3), vec3(1.0, 0.97, 0.85), fract(hh * 7.0)) * sparkle * inBlast * fadeC * 1.2;
    }
    // ================= Rückkehr: goldene Front der Lichtwelle =================
    if (uReturn.x >= 0.0) {
        col = mix(col, mix(vec3(1.0, 0.62, 0.2), vec3(1.0, 0.97, 0.82), retK) * 1.25, retRim * 0.8 * (0.35 + 0.65 * (1.0 - retK)));
        col += vec3(1.0, 0.9, 0.7) * exp(max(-uReturn.x * 5.0, -60.0)) * 0.6;
    }
    col += vec3(1.0, 0.72, 0.32) * min(glow, 1.0) * 0.5;
    col = mix(col, lanObj.rgb, lanObj.a);
    // Trauerflor: je finsterer das Dorf, desto enger die Vignette; der Bass ist das Kettenrasseln
    float rr = length((vUv - 0.5) * vec2(1.0, 1.15));
    float gloom = max(uGloom * (1.0 - 0.8 * uRestore) * (1.0 - retIn) * (1.0 - kp), kn);
    col *= 1.0 - smoothstep(0.62 - 0.22 * gloom - 0.07 * uBassS * gloom - 0.05 * uRattle * gloom, 0.95, rr) * (0.25 + 0.5 * gloom);
    col = mix(col, col * vec3(0.9, 0.96, 1.08), 0.6 * gloom);

    // ================= Stille Nacht: fast schwarz, nur die eine Kerze flackert =================
    if (uSilence > 0.01) {
        float flick = uCandle.z;
        vec3 dark = vec3(luma(col)) * vec3(0.1, 0.13, 0.2);
        col = mix(col, dark, uSilence * (1.0 - retIn) * (1.0 - 0.9 * R));
        col *= mix(vec3(1.0), vec3(1.05, 0.86, 0.6) * (0.72 + 0.3 * flick), candleLit * (1.0 - retIn));   // Kerzenlicht ist warm
        float halo = exp(max(-cdist * (7.5 - 2.5 * flick), -60.0)) * (0.3 + 0.7 * flick);
        col += vec3(1.0, 0.62, 0.22) * halo * 0.5 * uSilence * (1.0 - retIn);
        vec3 cc = col;
        candle(cc, vec2((uv.x - uCandle.x) * aspect, uv.y - uCandle.y) / uCandles.z, 0.0, flick, 3.0, t);
        col = mix(col, cc, uSilence * (1.0 - retIn));
    }
    // ================= Sieben Kerzen oben: jede steht über ihrem Streifen =================
    {
        float dyc = vUv.y - uCandles.x;
        if (dyc > -0.01 && dyc < uCandles.y * 2.0) {
            float ci = floor(clamp(vUv.x, 0.0, 0.9999) * 7.0);
            float rIn = 0.0;
            if (uReturn.x >= 0.0) rIn = smoothstep(uReturn.x * 1.45, uReturn.x * 1.45 - 0.05, length((vec2((ci + 0.5) / 7.0, uCandles.x) - uReturn.yz) * vec2(aspect, 1.0)));
            float co = max(clamp(outAt(ci), 0.0, 1.0) * (1.0 - rIn) * (1.0 - uRestore) * (1.0 - kp), kn);
            vec3 cc = col;
            candle(cc, vec2((vUv.x - (ci + 0.5) / 7.0) * aspect, dyc) / uCandles.y, co, 0.35 * uBassS + 0.3 * uBeatPulse, ci * 2.3 + 1.0, t);
            col = mix(col, cc, (1.0 - uBlanket) * (1.0 - 0.75 * uSilence));
        }
    }
    // ================= Unter der Decke: nur die Taschenlampe zeigt die Welt =================
    if (uBlanket > 0.001) {
        float ld = length((vUv - uLamp.xy) * vec2(aspect, 1.0));
        float lampM = smoothstep(uLamp.z, uLamp.z * 0.55, ld + (noise(vUv * 30.0 + t) - 0.5) * 0.01);
        float folds = fbm(vec2(vUv.x * 5.0 + 0.6 * sin(vUv.y * 4.0), vUv.y * 2.5) + uSeed);
        float zig = abs(fract(vUv.x * aspect * 9.0 + 0.3 * folds) - 0.5) * 2.0;                 // Strickmuster der Wolldecke
        float knit = step(0.5, fract(vUv.y * 11.0 + 0.5 * zig + 0.6 * folds));
        vec3 cloth = mix(vec3(0.115, 0.02, 0.024), vec3(0.05, 0.068, 0.05), knit) * (0.45 + 0.8 * folds) + vec3(0.05, 0.035, 0.015) * exp(max(-ld * 3.0, -60.0));
        vec3 lit = col * vec3(1.12, 1.03, 0.82) * (0.85 + 0.15 * smoothstep(uLamp.z, 0.0, ld));
        col = mix(col, mix(cloth, lit, lampM), uBlanket);
    }
    col += vec3(1.0, 0.93, 0.78) * uFlash * 0.35;
    // ohne Musik: das Dorf hält den Atem an
    float breath = 0.5 + 0.5 * sin(t * 0.6);
    col *= mix(0.74 + 0.1 * breath, 1.0, live);
    col *= 1.0 - 0.2 * sq(length(vUv - 0.5) * 1.3) * sqrt(length(vUv - 0.5) * 1.3 + 1.0e-4);
    col = max(col, 0.0);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
