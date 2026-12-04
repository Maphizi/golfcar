#version 140
// Feuerzangenbowle: Weihnachtsmarkt bei Nacht (uSceneTex) mit leerem Kupferkessel in der Mitte (uCenter, uRadius =
// waagerechter Innenradius in Bildhöhen, uSquash = Stauchung der Ellipse, weil man schräg von oben schaut, uKettle =
// Randbreite in Kesselradien, Tiefe). Im Kessel dreht sich die Bowle (uFill = Radius der Oberfläche im Verhältnis zum
// Rand, uSpinT = Drehung; die Oberfläche fließt innen schneller: zwei Fließphasen FLOW_P werden überblendet): dunkle,
// glänzende Flüssigkeit mit Schaumschlieren, Strudeltrichter, Bläschen, Glanzlichtern und dem Spiegelbild der Buden.
// uVariant = (Sorte, vorige, Mix): 0 Glühwein, 1 Kinderpunsch, 2 Eierpunsch (sahnige Wirbel, Zimtstaub). uHue = Ton der
// Sorte (Schritt alle 8 Beats, Sprung beim Drop), uHallT = Markt nach dem Drop in blauem Licht.
// uFloat[i] = (x, y, Art, Größe) / uFloatP[i] = (Deckkraft, Drehung, Seed): schwimmende Zutaten in Oberflächen-
// Koordinaten (0 Orangenscheibe, 1 Sternanis, 2 Zimtstange, 3 Apfelspalte, 4 Beeren, 5 Sahnetupfer).
// Geworfene Objekte (uThrowN: Fortschritt, Zelle 6x4 à 192, Seite, Seed; uThrowParN: Drehsinn, rückwärts, Starthöhe,
// Alter in s) fliegen im Bogen an, platschen hinein, schwimmen kurz und werden dann entlang der Spirale gestreckt, in
// Schlieren zerlegt und als Band in den Strudel gerührt. Beat = Ring durch die Flüssigkeit (uRing0-5: erst von der Mitte
// zum Rand, dann als Lichtwelle über den Markt), Bass-Schlag = Schwappwelle (uShock0-2 = Alter, Richtung), Lauflicht
// der Budenlampen uStep/uStepPhase/uPattern. uSteam = (Dampf weht zur Seite, Dichte), uGlut = Glut unter dem Kessel
// (x, y, Radius x, Radius y). uTong = (Höhe der Feuerzange im Kessel, halbe Länge des Zuckerhuts), uSugar = Größe des
// Zuckerhuts, uFlameT = (Alter, Stärke) der blauen Flamme, uJetT = Stichflamme, uBlue = blaue Flämmchen auf der Bowle.
// uSpiceT = Gewürzregen (Nelken, Sternanis, Zimt von oben + Plätzchen aus uBitsTex 8x2 à 128, die in den Strudel
// kreisen), uEjectT = der Kessel kocht über (Brodeln, Knall, Fontäne, Spritzer, es läuft über den Rand), uZoom.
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
uniform float uStep, uStepPhase, uPattern, uFlash, uHallT, uHue, uSpinT, uSpinV, uZoom;
uniform float uSpiceT, uEjectT, uJetT, uBlue, uSugar, uRing0, uRing1, uRing2, uRing3, uRing4, uRing5;
uniform vec2 uShock0, uShock1, uShock2, uSteam, uTong, uKettle, uFlameT;
uniform vec3 uVariant;
uniform vec4 uGlut;
uniform vec4 uThrow0, uThrow1, uThrow2, uThrowPar0, uThrowPar1, uThrowPar2;
uniform vec4 uFloat[12];
uniform vec4 uFloatP[12];
const float PI = 3.14159265;
const float TAU = 6.2831853;
const float FLOW_P = 12.5663706;  // Fließperiode in Einheiten uSpinT (4 Pi; bowle.py SPIN_WRAP ist ein Vielfaches)
const float RIGID = 0.5;         // Drehung der Oberfläche je Einheit uSpinT am Rand (bowle.py SPIN_RIGID)
const float SHEAR = 0.19;        // Zuschlag nach innen (bowle.py SPIN_SHEAR)
const float RIPPLE_T = 0.5;      // so lange läuft ein Beat-Ring von der Mitte bis zum Rand (s)
const float RING_V = 0.38;       // danach: Geschwindigkeit der Lichtwelle über den Markt (Bildhöhen pro Sekunde)
const float OBJ = 0.11;          // halbe Größe eines geworfenen Objekts im Flug (Bildhöhen)
const float FLY = 1.5;           // Flugzeit bis zum Platscher (bowle.py FLY_SECONDS)
const float ORBIT0 = 0.56;       // Bahnradius des Crew-Karussells

vec3 gDeep, gBody, gLit, gFoam;   // Farben der laufenden Sorte (Tiefe, Körper, durchleuchtet, Schaum)

float sq(float x) { return x * x; }
float ex(float x) { return exp(max(x, -60.0)); }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
vec3 hueShift(vec3 c, float a) { const vec3 k = vec3(0.57735); float cs = cos(a), sn = sin(a); return c * cs + cross(k, c) * sn + k * dot(k, c) * (1.0 - cs); }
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
vec4 bitCell(float idx, vec2 d) {                    // Plätzchen, Kugel, Stern ..., d in -1..1
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 128.0, (1.0 - ri) * 128.0);
    return bilin(uBitsTex, lo + (d * 0.5 + 0.5) * 128.0, uBitsSize, lo, lo + 127.0);
}
float ringAt(int i) { return i == 0 ? uRing0 : (i == 1 ? uRing1 : (i == 2 ? uRing2 : (i == 3 ? uRing3 : (i == 4 ? uRing4 : uRing5)))); }
vec2 shockAt(int i) { return i == 0 ? uShock0 : (i == 1 ? uShock1 : uShock2); }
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

// Farben der Sorte: Glühwein dunkelrot, Kinderpunsch bernstein, Eierpunsch cremegelb; uHue verschiebt den Ton ein wenig
void sortColors(vec3 W) {
    float tn = 0.3 * sin(uHue);
    gDeep = hueShift(vec3(0.15, 0.004, 0.03) * W.x + vec3(0.30, 0.10, 0.01) * W.y + vec3(0.66, 0.47, 0.15) * W.z, tn);
    gBody = hueShift(vec3(0.40, 0.018, 0.055) * W.x + vec3(0.82, 0.38, 0.05) * W.y + vec3(0.97, 0.83, 0.46) * W.z, tn);
    gLit = hueShift(vec3(0.85, 0.09, 0.09) * W.x + vec3(1.0, 0.63, 0.16) * W.y + vec3(1.0, 0.93, 0.68) * W.z, tn);
    gFoam = vec3(0.98, 0.66, 0.64) * W.x + vec3(1.0, 0.92, 0.72) * W.y + vec3(1.0, 0.98, 0.92) * W.z;
}

// Die Bowle. pl = Oberflächen-Koordinaten (Rand bei edge, sonst 1), uvS = Bildkoordinate (für das Spiegelbild), yTop =
// obere Kante des Kesselrands im Bild, boil = Brodeln 0..1, slosh/crest = Schwappwelle. Liefert Farbe und Deckkraft.
vec4 wine(vec2 pl, float edge, vec2 uvS, float yTop, float t, float live, float boil, vec3 W, float crest) {
    float r = length(pl), a = atan(pl.y, pl.x);
    if (r > edge + 0.02) return vec4(0.0);
    // zwei Fließphasen: jede dreht innen schneller (Scherung wächst mit der Phase), sie lösen einander ab
    float ph = uSpinT / FLOW_P;
    float f1 = fract(ph) - 0.5, f2 = fract(ph + 0.5) - 0.5;
    float w1 = 1.0 - abs(f1) * 2.0, w2 = 1.0 - w1;
    float g = 1.0 / (r + 0.3) - 0.769;
    float base = a - uSpinT * RIGID - 1.5 * log(r + 0.2);
    float tw1 = base - SHEAR * g * f1 * FLOW_P, tw2 = base - SHEAR * g * f2 * FLOW_P + 2.4;
    vec2 c1 = vec2(cos(tw1), sin(tw1)), c2 = vec2(cos(tw2), sin(tw2));
    float n1 = noise(c1 * 2.3 + r * vec2(8.0, 12.0) + uSeed);
    float n2 = noise(c2 * 2.3 + r * vec2(8.0, 12.0) + uSeed + 17.0);
    // Körper: in der Mitte tief und dunkel, am Rand flach und durchleuchtet, breite Spiralarme zeigen die Drehung
    float arm = sin(2.0 * tw1 + 3.0 * n2) * w1 + sin(2.0 * tw2 + 3.0 * n1) * w2;
    vec3 col = mix(gBody, gDeep, smoothstep(0.95, 0.15, r) * 0.7);
    col = mix(col, gLit, smoothstep(0.8, 1.0, r / edge) * 0.14);
    col *= 0.84 + 0.24 * arm;
    // Schaumschlieren: langgezogene weiche Schauminseln längs der Strömung, dazu wenige feine Fäden
    float fo1 = 1.0 - abs(2.0 * n1 - 1.0), fo2 = 1.0 - abs(2.0 * n2 - 1.0);
    float th0 = 0.70 - 0.07 * uEnergy * live - 0.3 * boil;
    float foam = w1 * (smoothstep(th0, th0 + 0.14, n1) + 0.45 * smoothstep(0.93, 0.99, fo1) * smoothstep(0.3, 0.5, n2))
               + w2 * (smoothstep(th0, th0 + 0.14, n2) + 0.45 * smoothstep(0.93, 0.99, fo2) * smoothstep(0.3, 0.5, n1));
    // Eierpunsch: breite sahnige Wirbel statt dünner Schlieren, Zimtstaub in den Bahnen
    if (W.z > 0.001) {
        float marb = smoothstep(0.42, 0.66, w1 * n1 + w2 * n2 + 0.12 * arm);
        col = mix(col, vec3(1.0, 0.985, 0.94), marb * 0.62 * W.z);
        vec2 dp = r * vec2(cos(a - uSpinT * RIGID), sin(a - uSpinT * RIGID)) * 46.0;
        float dust = step(0.78, hash12(floor(dp))) * smoothstep(0.5, 0.2, length(fract(dp) - 0.5));
        col = mix(col, vec3(0.50, 0.26, 0.10), dust * smoothstep(0.35, 0.6, fo1 * w1 + fo2 * w2) * 0.75 * W.z);
        foam *= 1.0 - 0.6 * W.z;
    }
    // Wellen: fließende Riffel + Beat-Ringe von der Mitte zum Rand; daraus Neigung für Glanz und Spiegelbild
    vec2 p1 = r * c1;
    vec2 nrm = 0.5 * (vec2(0.8, 0.6) * cos(dot(p1, vec2(0.8, 0.6)) * 13.0 + t * 1.3)
                    + vec2(-0.5, 0.86) * cos(dot(p1, vec2(-0.5, 0.86)) * 19.0 - t * 1.9));
    nrm += (vec2(n1, n2) - 0.5) * 0.8;
    vec2 pdir = pl / max(r, 0.01);
    float ripple = 0.0;
    for (int i = 0; i < 6; i++) {
        float age = ringAt(i);
        if (age > RIPPLE_T * 1.3) continue;
        float d = r - age / RIPPLE_T;
        float env = ex(-sq(d * 13.0)) * (1.0 - 0.4 * age / RIPPLE_T);
        ripple += env;
        nrm -= pdir * d * 26.0 * env;
    }
    ripple = min(ripple, 1.3);
    col *= 1.0 + 0.35 * ripple * live;
    // Strudeltrichter: es geht hinab, Spirallinien, heller Wulst, dunkles Loch (im Brodeln weg)
    float fr = (0.17 + 0.06 * uBassS * live + 0.03 * uBeatPulse + 0.03 * min(abs(uSpinV), 2.0)) * (1.0 - 0.8 * boil);
    float fun = smoothstep(fr * 1.7, fr * 0.25, r);
    col = mix(col, gDeep * 0.5, fun * 0.85);
    float sl = sin(3.0 * tw1 + 9.0 * log(r + 0.03));
    col += gLit * 0.3 * fun * smoothstep(0.55, 1.0, sl) * smoothstep(0.0, fr * 0.6, r);
    col += gFoam * ex(-sq((r - fr * 1.55) * 22.0)) * 0.16 * (0.6 + 0.4 * pdir.y) * (1.0 - boil);
    col *= 1.0 - 0.75 * smoothstep(fr * 0.4, 0.0, r);
    nrm -= pdir * fun * 0.7;
    // Bläschen: steigen auf, wölben sich, platzen (Energie; im Brodeln überall und groß)
    float bsc = mix(15.0, 7.5, boil);
    vec2 gp = pl * bsc + uSeed;
    vec2 ci = floor(gp), cf = fract(gp) - 0.5;
    float hc = hash12(ci);
    float rate = 0.5 + 1.6 * hc + 2.0 * boil;
    float tick = floor(t * rate + hc * 7.0), bph = fract(t * rate + hc * 7.0);
    float h2 = hash12(ci + tick * 0.37);
    float bden = 0.03 + 0.09 * uEnergy * live + 0.75 * boil + 0.25 * smoothstep(0.8, 1.0, r / edge);
    float bub = 0.0, bubRim = 0.0;
    if (h2 < bden) {
        vec2 off = (vec2(hash12(ci + tick), hash12(ci - tick * 1.3)) - 0.5) * 0.45;
        float br = (0.16 + 0.26 * hash12(ci + tick * 2.1)) * sqrt(min(bph * 1.6, 1.0));
        float d = length(cf - off);
        float pop = smoothstep(0.8, 1.0, bph);
        bub = smoothstep(br, br - 0.07, d) * (1.0 - pop);
        bubRim = smoothstep(0.06, 0.0, abs(d - br * (1.0 + 0.6 * pop))) * (1.0 - 0.7 * pop)
               + smoothstep(0.08, 0.0, length(cf - off - vec2(-0.3, 0.35) * br)) * (1.0 - pop);
    }
    col = mix(col, gLit, bub * 0.4);
    // Schaum: Schlieren, Kranz am Kesselrand, Wellenkämme
    float fringe = smoothstep(0.945, 0.995, r / edge + 0.04 * (n1 - 0.5));
    float fo = clamp(foam * (0.36 + 0.3 * W.z) + fringe * 0.45 + crest * 0.5 + 0.5 * boil * smoothstep(0.5, 0.8, n1 * w1 + n2 * w2 + 0.2), 0.0, 0.92);
    col = mix(col, gFoam, fo);
    col += gFoam * bubRim * 0.55;
    // Glanz: drei Lichter der Buden als wabernde Glanzflecken, Glitzern auf den Riffeln, Spiegelbild des Markts
    vec2 hp = pl + nrm * 0.13;
    float spec = ex(-sq((hp.x + 0.5) * 4.5) - sq((hp.y - 0.12) * 9.0)) + 0.8 * ex(-sq((hp.x - 0.52) * 5.0) - sq((hp.y + 0.1) * 10.0))
               + 0.7 * ex(-sq((hp.x - 0.1) * 3.2) - sq((hp.y + 0.62) * 11.0));
    col += vec3(1.0, 0.86, 0.62) * spec * (0.45 + 0.3 * uBassS * live);
    float glint = smoothstep(0.75, 1.5, nrm.y + 0.6 * nrm.x + 0.5 * ripple);
    col += vec3(1.0, 0.9, 0.72) * glint * (0.22 + 0.5 * uHighS * live);
    vec2 ruv = vec2(uvS.x + nrm.x * 0.012, yTop + (yTop - uvS.y) * 0.8 + 0.02 + nrm.y * 0.02);
    vec3 refl = texture(uSceneTex, clamp(ruv, 0.0, 1.0)).rgb;
    float rl = max(refl.r, max(refl.g, refl.b));
    col += refl * (0.07 + 0.6 * smoothstep(0.5, 0.95, rl)) * (0.6 + 0.4 * smoothstep(-1.0, 1.0, pl.y)) * (1.0 - fo);
    // blaue Flämmchen: brennender Zucker schwimmt auf der Oberfläche und treibt mit
    if (uBlue > 0.01) {
        float patch = noise(p1 * 6.5 + uSeed + 3.0);                                   // wo Zucker schwimmt (treibt mit)
        float lick = noise(vec2(pl.x * 24.0 + uSeed, pl.y * 8.0 - t * 3.5));           // schmale Zungen züngeln nach oben
        float fl = smoothstep(0.68 - 0.1 * uBlue, 0.82, patch) * smoothstep(0.42, 0.85, lick) * uBlue;
        col += vec3(0.05, 0.30, 1.0) * fl * 1.5 + vec3(0.6, 0.85, 1.0) * sq(fl) * 1.2;
        col += vec3(0.01, 0.05, 0.22) * smoothstep(0.55, 0.8, patch) * uBlue;         // blauer Schimmer um die Flämmchen
    }
    return vec4(col, smoothstep(0.0, 0.03, edge - r));
}

// Schwimmende Zutat, d in -1..1
vec4 floater(float kind, vec2 d, float seed) {
    float rr = length(d), ang = atan(d.y, d.x);
    vec3 c = vec3(0.0);
    float al = 0.0;
    if (kind < 0.5) {                                                    // Orangenscheibe
        al = smoothstep(0.92, 0.86, rr);
        vec3 flesh = vec3(1.0, 0.53, 0.06) * (0.9 + 0.12 * sin(ang * 40.0 + rr * 9.0));
        c = mix(vec3(1.0, 0.86, 0.55), flesh, smoothstep(0.1, 0.36, abs(sin(ang * 4.0 + seed))));
        c = mix(c, vec3(1.0, 0.9, 0.7), smoothstep(0.68, 0.72, rr));
        c = mix(c, vec3(0.97, 0.43, 0.03), smoothstep(0.75, 0.79, rr));
        c = mix(c, vec3(1.0, 0.88, 0.6), smoothstep(0.11, 0.05, rr));
    } else if (kind < 1.5) {                                             // Sternanis
        float arm = sq(cos(ang * 4.0 + seed));
        float sr = 0.28 + 0.64 * arm;
        al = smoothstep(sr, sr - 0.1, rr);
        c = mix(vec3(0.28, 0.12, 0.05), vec3(0.62, 0.34, 0.14), arm);
        c = mix(c, vec3(0.92, 0.66, 0.34), smoothstep(0.85, 1.0, arm) * smoothstep(0.14, 0.02, abs(rr - 0.5)));
        c *= 0.75 + 0.35 * smoothstep(0.0, 0.3, rr);
    } else if (kind < 2.5) {                                             // Zimtstange
        vec2 b = abs(d) - vec2(0.8, 0.12);
        float sd = length(max(b, 0.0)) + min(max(b.x, b.y), 0.0) - 0.05;
        al = smoothstep(0.0, -0.04, sd);
        c = vec3(0.60, 0.31, 0.11) * (0.78 + 0.22 * sin(d.y * 26.0 + sin(d.x * 5.0 + seed)));
        c += vec3(0.3, 0.18, 0.07) * smoothstep(0.05, 0.0, abs(d.y - 0.06));
        c *= 1.0 - 0.5 * smoothstep(0.7, 0.85, abs(d.x));
    } else if (kind < 3.5) {                                             // Apfelspalte
        float sdf = max(rr - 0.9, 0.78 - length(d - vec2(0.0, -0.62)));
        al = smoothstep(0.0, -0.05, sdf);
        c = mix(vec3(1.0, 0.95, 0.72), vec3(0.86, 0.10, 0.09), smoothstep(0.78, 0.84, rr));
        c = mix(c, vec3(0.32, 0.16, 0.05), smoothstep(0.07, 0.04, length(d - vec2(0.16, 0.42))) + smoothstep(0.07, 0.04, length(d - vec2(-0.16, 0.42))));
    } else if (kind < 4.5) {                                             // drei rote Beeren
        for (int k = 0; k < 3; k++) {
            vec2 o = 0.46 * vec2(cos(seed + float(k) * 2.094), sin(seed + float(k) * 2.094));
            float dd = length(d - o) / 0.44;
            if (dd < 1.0) {
                al = max(al, smoothstep(1.0, 0.88, dd));
                c = vec3(0.80, 0.04, 0.10) * (0.55 + 0.6 * (1.0 - dd * dd)) + vec3(1.0) * smoothstep(0.3, 0.1, length(d - o - vec2(-0.13, 0.15)) / 0.44) * 0.7;
            }
        }
    } else {                                                             // Sahnetupfer mit Zimt
        float edge = 0.76 + 0.1 * sin(ang * 7.0 + seed);
        al = smoothstep(edge, edge - 0.14, rr);
        c = vec3(1.0, 0.985, 0.93) * (0.86 + 0.13 * sin(ang * 2.0 + rr * 14.0 + seed));
        c = mix(c, vec3(0.55, 0.3, 0.12), step(0.84, hash12(floor(d * 9.0) + floor(seed))) * 0.7);
    }
    c += vec3(1.0, 0.95, 0.85) * ex(-sq(length(d - vec2(-0.3, 0.35)) * 4.0)) * 0.22;      // nasser Glanz
    return vec4(c, al);
}

// Geworfenes Objekt. q = Bildkoordinaten um die Kesselmitte (Bildhöhen), ql = Oberflächen-Koordinaten (Ellipse
// entzerrt, Bildhöhen, Mitte der Oberfläche), soR = Versatz der Oberfläche, Rl = ihr Radius, lmask = Deckkraft der Bowle.
// stage 1 (Luft): Flug im Bogen von der Seite bis zum Platscher. stage 0 (im Kessel): erst schwimmt das Objekt als
// Ganzes mit, dann wird es entlang der Spirale gestreckt (bis über zwei Windungen), in Schlieren zerlegt und verrührt.
vec3 throwFx(vec3 col, vec2 q, vec2 ql, vec2 soR, float Rl, float t, int i, float live, float lmask, int stage) {
    vec4 th = throwAt(i), par = parAt(i);
    float P = th.x;
    if (P <= 0.0) return col;
    float side = th.z, seed = th.w, swirl = par.x;
    float fly = par.y > 0.5 ? smoothstep(0.0, 0.03, P) : clamp(par.w / FLY, 0.0, 1.0);
    if ((fly < 1.0) != (stage == 1)) return col;
    float pull = smoothstep(0.03, 1.0, P);
    float objL = 0.27 * Rl;
    float rad = Rl * mix(0.64, 0.15, pow(pull, 1.1));
    float ang = fract(seed * 0.37) * TAU + swirl * pull * 10.0 + RIGID * uSpinT;
    float phi = mod(ang - PI * 0.5 + PI, TAU) - PI;
    float wob = 1.0 + 0.06 * uBassS * live;
    vec2 c = vec2(cos(ang), sin(ang)) * rad;
    if (stage == 1) {
        // Flug: von der Seite im hohen Bogen, wird dabei kleiner (kommt von oben herab), trudelt
        vec2 land = vec2(c.x + soR.x, (c.y + soR.y) * uSquash);
        vec2 start = vec2(side * 1.05, par.z);
        vec2 p = mix(start, land, fly) + vec2(0.0, 0.3 * 4.0 * fly * (1.0 - fly));
        float sz = mix(OBJ * 1.2, objL, fly * fly);
        vec2 v = (q - p) / sz;
        if (abs(v.x) > 1.5 || abs(v.y) > 1.5) return col;
        float ph2 = phi + side * (1.0 - fly) * 5.0;
        vec2 ex1 = rot(ph2) * vec2(-swirl, 0.0), ey1 = rot(ph2) * vec2(0.0, 1.0);
        vec4 s = throwCell(th.y, vec2(dot(v, ex1), dot(v, ey1)));
        return mix(col, s.rgb, s.a);
    }
    float fade = smoothstep(1.0, 0.86, P);
    float r = length(ql), a = atan(ql.y, ql.x);
    // Platscher: Schaumring und Spritzer um die Stelle, an der es gelandet ist
    float sa = par.w - FLY;
    if (par.y < 0.5 && sa < 1.0) {
        float d = length(ql - c);
        float rs = objL * (0.9 + 1.6 * sa);
        col = mix(col, gFoam, smoothstep(0.02, 0.0, abs(d - rs)) * (1.0 - sa) * 0.8 * lmask);
        float sp = step(0.72, hash12(floor(vec2(atan(ql.y - c.y, ql.x - c.x) * 4.0, sa * 9.0) + seed)));
        col = mix(col, gLit * 1.3, sp * smoothstep(0.03, 0.0, abs(d - rs * 1.25)) * (1.0 - sa) * lmask);
    }
    if (pull < 0.1) {
        // schwimmt als Ganzes mit, schaukelt, dunkler Rand, wo es eintaucht
        vec2 v = (ql - c) / (objL * wob);
        if (abs(v.x) > 1.3 || abs(v.y) > 1.3) return col;
        vec2 ex1 = rot(phi) * vec2(-swirl, 0.0), ey1 = rot(phi) * vec2(0.0, 1.0);
        vec2 d = vec2(dot(v, ex1), dot(v, ey1)) * (1.0 + 0.04 * sin(t * 3.0 + seed));
        vec4 s = throwCell(th.y, d);
        col *= 1.0 - 0.28 * smoothstep(1.25, 0.7, length(d)) * (1.0 - s.a) * lmask;
        return mix(col, mix(s.rgb, gBody, 0.12), s.a * lmask);
    }
    // Band auf der Spirale: der Kopf vorn innen, der Schweif zieht sich nach außen
    float thin = mix(1.0, 0.3, smoothstep(0.1, 0.8, pull));
    float hw = objL * thin * wob;
    float e0 = 2.0 * objL / rad;
    float E = mix(e0, 13.5, pow(smoothstep(0.1, 0.95, pull), 1.5));
    float slope = max(0.0, 0.9 * Rl - rad - hw) / max(E, 3.0);
    float front = ang + swirl * objL / rad;
    float rel0 = mod((front - a) * swirl, TAU);
    float strands = mix(6.0, 3.0, smoothstep(0.3, 0.9, pull));
    float split = smoothstep(0.14, 0.55, pull);
    float dis = smoothstep(0.35, 1.0, pull);
    for (int k = 0; k < 3; k++) {
        float rel = rel0 + TAU * float(k);
        if (rel > E) break;
        float rb = rad + slope * rel;
        float y = (r - rb) / hw;
        if (abs(y) >= 1.0) continue;
        float x = 1.0 - 2.0 * rel / E;
        // Schlieren: quer gerastert, jede nimmt die Farbe ihrer Mittellinie und schlängelt sich
        float sy = y + 0.09 * split * sin(rel * 7.0 + seed + uSpinT * 2.0);
        float sid = floor((sy * 0.5 + 0.5) * strands);
        float sc = ((sid + 0.5) / strands) * 2.0 - 1.0;
        float within = abs(fract((sy * 0.5 + 0.5) * strands) - 0.5) * 2.0;          // 0 Mitte der Schliere .. 1 Rand
        vec4 s = throwCell(th.y, vec2(x, mix(y, sc, split)));
        float gap = mix(1.0, smoothstep(1.0, 0.5, within), split * 0.8);
        vec3 sc3 = s.rgb * (0.8 + 0.3 * (1.0 - within));
        sc3 = mix(sc3, gLit * 1.1, 0.15 + 0.5 * dis);                                // zieht durch: nimmt die Farbe der Bowle an
        sc3 += gFoam * 0.3 * split * smoothstep(0.6, 1.0, within) * noise(vec2(rel * 25.0 + seed, sid * 3.0));
        col = mix(col, sc3, s.a * gap * fade * smoothstep(1.0, 0.8, abs(y)) * (1.0 - 0.45 * dis) * lmask);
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
    float surge = ejectT >= 0.0 ? (ejectT < 1.2 ? ejectT / 1.2 : ex(-(ejectT - 1.2) * 0.7)) : 0.0;
    float boil = ejectT >= 0.0 ? (ejectT < 1.2 ? ejectT / 1.2 : ex(-(ejectT - 1.2) * 1.4)) : 0.0;
    uv += vec2(0.005 * sin(t * 47.0), 0.004 * cos(t * 37.0)) * surge * step(0.0, ejectT) * step(ejectT, 2.0);
    vec2 q = (uv - cen) * vec2(aspect, 1.0);
    vec2 qe = vec2(q.x, q.y / uSquash);                          // Ellipse des Kessels entzerrt
    float r = length(qe), a = atan(qe.y, qe.x);
    float R = uRadius;
    vec2 pe = qe / R;                                            // Kessel-Koordinaten: Innenrand bei 1
    float rpe = length(pe);
    float rimOut = 1.0 + uKettle.x;
    vec3 W = vec3(variantW(0.0), variantW(1.0), variantW(2.0));
    sortColors(W);
    float flameK = uFlameT.y;
    float jet = uJetT >= 0.0 ? smoothstep(0.0, 0.15, uJetT) * smoothstep(2.2, 1.0, uJetT) : 0.0;
    // Füllstand: die Oberfläche ist kleiner als der Rand und sitzt tiefer; im Brodeln steigt sie bis über den Rand
    float fill = max(uFill * (1.0 + 0.02 * sin(t * 0.7) * (1.0 - live)), 1.03 * smoothstep(0.0, 0.9, boil));
    vec2 so = vec2(0.0, -uKettle.y * (1.0 - min(fill, 1.0)));
    // Schwappwellen: die Oberfläche rutscht hin und her, läuft an der Wand hoch, ein Schaumkamm zieht durch
    vec2 slosh = vec2(0.0);
    float crest = 0.0;
    vec2 plr = (pe - so) / fill;
    for (int i = 0; i < 3; i++) {
        vec2 s = shockAt(i);
        if (s.x > 2.0) continue;
        vec2 dv = vec2(cos(s.y), sin(s.y));
        float env = ex(-s.x * 2.4);
        slosh += dv * 0.07 * env * cos(s.x * 9.0);
        crest += ex(-sq((dot(plr, dv) - 0.75 * cos(s.x * 9.0)) * 7.0)) * env * smoothstep(0.0, 0.15, s.x);
    }
    vec2 pl = plr - slosh * 0.6;
    float edge = 1.0 + 1.3 * dot(plr / max(length(plr), 0.01), slosh) + 0.012 * uBassS * live + 0.008 * uBeatPulse;
    float Rl = R * fill;
    vec2 ql = (pe - so) * R - slosh * 0.6 * Rl;
    vec3 col = scene(uv);
    vec3 plate = col;
    float lum = max(col.r, max(col.g, col.b));
    // blaues Licht: nach dem Drop der ganze Markt, bei Flamme und Stichflamme vom Kessel aus
    float blueL = min(uHallT * 0.9 + 0.8 * jet + 0.22 * flameK, 1.2) * (0.45 + 0.55 * ex(-r * 1.6));
    col = mix(col, dot(col, vec3(0.3, 0.5, 0.2)) * vec3(0.35, 0.6, 1.7), min(0.75 * blueL, 0.8));
    col += vec3(0.04, 0.11, 0.4) * blueL * ex(-r * 2.5);
    // ---- Beat: die Ringe laufen erst durch die Bowle (in wine()), dann als warme Lichtwelle über den Markt
    float wave = 0.0;
    for (int i = 0; i < 6; i++) {
        float age = ringAt(i) - RIPPLE_T;
        if (age > 2.5 || age < 0.0) continue;
        float d = r - R * rimOut - age * RING_V;
        wave += ex(-sq(d * 10.0)) * ex(-age * 1.6);
    }
    wave = min(wave, 1.5);
    // Budenlampen: helle Stellen des Bildes leuchten mit der Welle und im Lauflicht
    float outside = smoothstep(R * rimOut * 1.02, R * rimOut * 1.22, r);
    float lights = smoothstep(0.80, 0.97, lum) * outside;
    float zone = uv.x < 0.36 ? 0.0 : (uv.x > 0.64 ? 1.0 : (uv.y > cen.y ? 2.0 : 3.0));
    float run = zoneOn(zone) * (1.0 - 0.7 * uStepPhase);
    col += plate * vec3(1.0, 0.88, 0.66) * lights * min(0.2 * uBassS + 0.7 * run + 0.8 * wave, 1.0) * live;
    col += plate * vec3(1.0, 0.8, 0.55) * wave * 0.16 * live * outside;
    // ---- Glut unter dem Kessel: glimmt mit dem Bass, heiße Nester, Funken steigen auf
    float heat = 0.35 + 1.1 * uBassS * live + 0.4 * uBeatPulse * live + 0.7 * surge;
    vec2 gd = vec2((uv.x - uGlut.x) * aspect, uv.y - uGlut.y) / uGlut.zw;
    float g2 = dot(gd, gd);
    if (g2 < 5.0) {
        float gl = ex(-g2 * 1.3);
        float fl = noise(vec2(gd.x * 5.0 + uSeed, t * 2.5)) * 0.5 + noise(vec2(gd.x * 13.0, gd.y * 6.0 - t * 1.5)) * 0.5;
        col += plate * gl * heat * 0.9;
        col += vec3(1.0, 0.33, 0.04) * gl * (0.25 + 0.75 * fl) * heat * 0.5;
        col += vec3(1.0, 0.8, 0.3) * smoothstep(0.7, 1.0, fl) * gl * heat * 0.3;
    }
    if (abs(gd.x) < 1.5 && gd.y > -1.0 && uv.y < uGlut.y + 0.5) {
        for (int k = 0; k < 8; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 61.0 + uSeed)), h2 = hash12(vec2(fk, 62.0));
            float life = fract(t * (0.22 + 0.25 * h2) + h1 * 5.0);
            float sx = (h1 < 0.5 ? -1.0 : 1.0) * (0.55 + 0.7 * h2) + 0.12 * sin(life * 9.0 + fk);
            vec2 sp = vec2(gd.x - sx, (uv.y - uGlut.y) - life * (0.2 + 0.25 * h1));
            sp.x *= uGlut.z;
            col += vec3(1.0, 0.55, 0.15) * smoothstep(0.006, 0.0015, length(sp)) * (1.0 - life) * min(heat, 1.6);
        }
    }
    // ---- Kupferrand: warmer Schein von der Glut (unten stärker), bei Flamme blau; Innenwand über der Bowle
    float rimM = smoothstep(0.93, 1.0, rpe) * smoothstep(rimOut + 0.06, rimOut - 0.01, rpe);
    if (rimM > 0.001) {
        float low = 0.55 + 0.45 * smoothstep(0.6, -1.0, pe.y);
        col += plate * vec3(1.0, 0.72, 0.42) * rimM * low * (0.2 + 0.9 * uBassS * live + 0.4 * uBeatPulse * live + 0.6 * surge);
        float hl = ex(-sq((rpe - 1.0 - 0.45 * uKettle.x) * 28.0)) * (0.5 + 0.5 * sin(a * 3.0 + 1.0));
        col += vec3(1.0, 0.6, 0.25) * hl * rimM * (0.08 + 0.22 * uBassS * live);
        col += vec3(0.25, 0.5, 1.0) * rimM * (0.5 * jet + 0.2 * flameK) * smoothstep(-0.3, 0.8, pe.y);
    }
    float lalpha = 0.0;
    float yTop = cen.y + R * uSquash * rimOut;
    if (rpe < 1.04) {
        float inner = smoothstep(1.0, 0.97, rpe);
        col = mix(col, col * 0.7 + gBody * 0.1 * (0.6 + 0.6 * uBassS * live), inner);       // nasse Innenwand
        float sh = smoothstep(edge + 0.25, edge, length(plr - vec2(0.0, 0.1)));
        col *= 1.0 - 0.3 * sh * inner;
        vec4 wn = wine(pl, edge, uv, yTop, t, live, boil, W, crest);
        wn.rgb *= 0.8 + 0.2 * live + 0.25 * uFlash + 0.3 * boil;
        wn.rgb = mix(wn.rgb, wn.rgb * vec3(0.6, 0.75, 1.5), min(0.5 * blueL, 0.5));
        lalpha = wn.a * (fill > 1.0 ? smoothstep(1.04, 1.01, rpe) : smoothstep(1.0, 0.985, rpe));
        col = mix(col, wn.rgb, lalpha);
    }
    // ---- Geworfene Objekte im Kessel, dann die schwimmenden Zutaten
    if (lalpha > 0.001) {
        float lk = 0.85 + 0.15 * live + 0.2 * uFlash;
        for (int i = 0; i < 3; i++) col = throwFx(col, q, ql, so * R, Rl, t, i, live, lalpha, 0);
        for (int i = 0; i < 12; i++) {
            vec4 fp = uFloatP[i];
            if (fp.x <= 0.01) continue;
            vec4 fa = uFloat[i];
            vec2 d = pl - fa.xy;
            if (abs(d.x) > fa.w * 1.2 || abs(d.y) > fa.w * 1.2) continue;
            d = rot(fp.y) * d / fa.w;
            vec4 it = floater(fa.z, d, fp.z);
            col *= 1.0 - 0.3 * smoothstep(1.2, 0.85, length(d)) * (1.0 - it.a) * fp.x * lalpha;       // dunkler Saum
            col = mix(col, mix(it.rgb, gBody, 0.1) * lk, it.a * fp.x * lalpha * 0.96);
        }
    }
    // ---- Feuerzange quer über dem Rand, darauf der Zuckerhut
    float ty = uTong.x;
    float tyd = pe.y - ty;
    float halfLen = sqrt(max(0.04, sq(rimOut) - ty * ty)) + 0.05;
    col *= 1.0 - 0.38 * lalpha * smoothstep(0.13, 0.05, abs(tyd + 0.15)) * smoothstep(halfLen, halfLen - 0.3, abs(pe.x));
    float lx = pe.x / uTong.y;
    float lyS = q.y / R - ty * uSquash - 0.05;                    // Höhe über der Zange (Bild, in Kesselradien)
    float sugarS = 0.5 + 0.5 * uSugar;
    float lxs = lx / sugarS;
    float hh = mix(0.19, 0.06, clamp(lxs * 0.5 + 0.5, 0.0, 1.0)) * sugarS;
    if (abs(tyd) < 0.1 && abs(pe.x) < halfLen + 0.5) {
        float strip = smoothstep(0.085, 0.075, abs(tyd)) * smoothstep(halfLen, halfLen - 0.015, abs(pe.x));
        float hole = step(abs(fract(pe.x * 6.0 + 0.5) - 0.5), 0.3) * step(abs(tyd), 0.035) * step(abs(pe.x), 0.75);
        vec3 steel = vec3(0.30, 0.30, 0.33) * (0.8 + 0.4 * smoothstep(0.085, 0.0, abs(tyd)));
        steel += vec3(0.35) * smoothstep(0.014, 0.0, abs(abs(tyd) - 0.068));
        steel += vec3(0.4, 0.14, 0.04) * (0.35 + 0.6 * uBassS * live) + vec3(0.15, 0.3, 0.7) * (0.6 * flameK + 0.5 * jet);
        col = mix(col, steel, strip * (1.0 - hole));
        float grip = smoothstep(0.055, 0.045, abs(tyd)) * smoothstep(halfLen - 0.03, halfLen, pe.x) * smoothstep(halfLen + 0.45, halfLen + 0.43, pe.x);
        col = mix(col, vec3(0.42, 0.22, 0.1) * (0.8 + 0.25 * sin(pe.x * 70.0) + 0.3 * smoothstep(0.05, 0.0, abs(tyd - 0.015))), grip);
    }
    if (abs(lx) < 1.6 && lyS > -0.45 && lyS < 1.4) {
        float al = smoothstep(hh, hh - 0.025, abs(lyS)) * smoothstep(1.0, 0.96, abs(lxs));
        if (al > 0.001) {
            float ny = lyS / max(hh, 0.01);
            vec3 sc = mix(vec3(0.70, 0.75, 0.92), vec3(1.0, 0.99, 0.96), smoothstep(-1.0, 0.5, ny));
            sc *= 0.93 + 0.1 * hash12(floor(vec2(lxs * 60.0, lyS * 90.0)));                       // Zuckerkörner
            sc += vec3(0.4, 0.12, 0.04) * smoothstep(-0.2, -1.0, ny) * (0.4 + 0.6 * uBassS * live);   // Glut von unten
            float melt = clamp((1.0 - uSugar) / 0.45, 0.0, 1.0);
            // Karamell: läuft von oben in Nasen am Zuckerhut herunter, je länger er brennt, desto weiter
            float cn = noise(vec2(lxs * 9.0 + uSeed, 0.5));
            float run = 1.0 - 2.2 * melt * (0.25 + 0.75 * cn);
            sc = mix(sc, vec3(0.80, 0.47, 0.12) * (0.85 + 0.3 * cn), smoothstep(run - 0.12, run + 0.12, ny) * step(0.02, melt));
            sc = mix(sc, vec3(0.55, 0.75, 1.0), 0.22 * flameK);
            col = mix(col, sc, al);
        }
        // blaue Flamme auf dem Zuckerhut: züngelt nach oben, helle Kerne, gelbliche Spitzen
        if (flameK > 0.01) {
            float Hf = (0.32 + 0.5 * noise(vec2(lxs * 3.5 + uSeed, t * 4.0)) + 0.25 * uBassS * live) * flameK * smoothstep(1.25, 0.5, abs(lxs));
            float yy = (lyS - hh * 0.55) / max(Hf, 0.02);                              // 0 an der Oberkante des Zuckerhuts
            float lick = noise(vec2(lxs * 7.0, lyS * 6.0 - t * 5.0));
            float fi = smoothstep(1.0, 0.15, yy + (lick - 0.5) * 0.8) * smoothstep(1.25, 1.0, abs(lxs));
            fi *= mix(0.22 + 0.3 * lick, 1.0, smoothstep(-0.1, 0.12, yy)) * step(-hh * 1.6, lyS - hh * 0.55);   // auf dem Zucker nur ein Film
            vec3 fc = mix(vec3(0.04, 0.22, 1.0), vec3(0.4, 0.72, 1.0), smoothstep(0.55, 1.0, fi));
            fc += vec3(1.0, 0.6, 0.18) * smoothstep(0.5, 1.0, yy) * 0.5;
            col += fc * fi * flameK;
        }
    }
    // brennende Tropfen fallen von der Zange in den Kessel, wo sie landen, blitzt es blau
    if (flameK > 0.01 && abs(lx) < 1.4 && lyS < 0.1 && lyS > -0.6) {
        for (int k = 0; k < 5; k++) {
            float fk = float(k);
            float cyc = uFlameT.x / 0.8 + fk * 0.37;
            float dp = fract(cyc);
            float hx = hash12(vec2(fk, floor(cyc) + uSeed));
            vec2 dpos = vec2((hx - 0.5) * 1.5 * uTong.y, -0.1 - 0.3 * dp * dp);
            vec2 dd = vec2(pe.x - dpos.x, lyS - dpos.y);
            float drop = ex(-sq(dd.x * 45.0) - sq(dd.y * (dd.y > 0.0 ? 9.0 : 45.0)));               // Schweif nach oben
            col += vec3(0.3, 0.6, 1.0) * drop * flameK * 1.6 * step(dp, 0.93);
            col += vec3(0.25, 0.55, 1.0) * ex(-sq(dd.x * 14.0) - sq((lyS + 0.4) * 22.0)) * smoothstep(0.85, 1.0, dp) * flameK * lalpha;
        }
    }
    // ---- Stichflamme: schießt vom Zuckerhut nach oben, blau mit weißem Kern, flackert
    if (uJetT >= 0.0) {
        float yj = q.y - (ty * uSquash + 0.05) * R;
        float head = uJetT * 4.5;
        if (yj > -0.03 && yj < head + 0.1) {
            float wj = R * (0.10 + 0.22 * yj) * (1.0 + 0.1 * uBassS + 0.12 * uBeatPulse);
            float xj = (q.x + 0.02 * sin(yj * 16.0 - t * 13.0) * yj * 3.0) / wj;
            float fl = noise(vec2(xj * 2.5 + uSeed, yj * 7.0 - t * 10.0));
            float inj = ex(-sq(xj) * 1.6) * smoothstep(-0.03, 0.05, yj) * smoothstep(head, head - 0.35, yj) * (0.6 + 0.6 * fl);
            vec3 jc = mix(vec3(0.05, 0.25, 1.0), vec3(0.75, 0.9, 1.0), smoothstep(0.35, 0.95, inj));
            jc += vec3(1.0, 0.55, 0.15) * smoothstep(head - 0.5, head, yj) * 0.5;
            col += jc * inj * jet * 1.5;
        }
        col += vec3(0.08, 0.2, 0.6) * ex(-abs(q.x) * 5.0) * smoothstep(-0.2, 0.2, q.y) * jet * 0.35;
    }
    // ---- Geworfene Objekte im Flug (über allem, was im und auf dem Kessel liegt)
    for (int i = 0; i < 3; i++) col = throwFx(col, q, ql, so * R, Rl, t, i, live, lalpha, 1);
    // ---- Die ganze Crew als Karussell: Köpfe fliegen von außen an, drehen eine Runde um den Kessel (wippen im Beat,
    // lachen und zwinkern im Wechsel) und trudeln dann nach außen weg; die Bahn ist eine Lichterkette
    if (uCrewRide.x >= 0.0 && uCrewRide.y > 0.5) {
        float ct = uCrewRide.x, cn = uCrewRide.y, dur = uCrewRide.z;
        float cin = smoothstep(0.0, 1.3, ct);
        float cout = smoothstep(dur - 1.6, dur, ct);
        float crad = mix(1.6, ORBIT0 * 0.86, cin) + 1.5 * cout * cout;
        float cang = uCrewRide.w + TAU * ct / (dur - 1.6);
        float csz = 0.105 * mix(0.55, 1.0, cin) * (1.0 + 0.12 * uBeatPulse * live);
        float lane = ex(-sq((r - crad) * 30.0)) * cin * (1.0 - cout);
        if (lane > 0.003) {
            float bulb = smoothstep(0.55, 0.95, sin(a * 24.0 - ct * 2.0));
            float on = mod(floor(a * 24.0 / TAU - ct * 0.32) + uBeatStep, 2.0);
            col += mix(vec3(1.0, 0.75, 0.3), vec3(1.0, 0.25, 0.15), on) * lane * (0.1 + 0.9 * bulb) * 0.5;
        }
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
            col += vec3(1.0, 0.78, 0.4) * ex(-dot(d, d) * 1.3) * 0.25 * (1.0 - cout);                // Kerzenschein
            float pose = mod(fk + uBeatStep, 2.0) < 0.5 ? 1.0 : 3.0;                                // lacht / zwinkert
            vec4 hd = crewCell(pose + 4.0 * row, d);
            col = mix(col, hd.rgb * 1.04, hd.a * smoothstep(0.0, 0.25, cin) * (1.0 - smoothstep(0.7, 1.0, cout)));
        }
    }
    // ---- Dampf über dem Kessel: weiche Schwaden steigen auf und wehen mit dem Beat zur Seite (nur in der Säule)
    float sy = q.y + 0.25 * R * uSquash;
    if (sy > 0.0 && abs(q.x) < R * 3.2) {
        float hgt = sy / max(1.0 - cen.y + 0.25 * R, 0.2);
        float xs = q.x - uSteam.x * sy * sy * 1.3 - 0.03 * sin(sy * 9.0 + t * 0.7);
        float wdt = R * (0.8 + 1.3 * hgt);
        float m = smoothstep(1.0, 0.2, abs(xs) / wdt) * smoothstep(0.0, 0.14, sy) * smoothstep(1.3, 0.5, hgt);
        if (m > 0.004) {
            vec2 sp = vec2(xs * 5.5, sy * 3.2 - t * 0.5) + uSeed;
            float n1 = noise(sp);
            float n2 = noise(sp * 2.1 + vec2(n1 * 1.8, -t * 0.4));
            float dens = smoothstep(0.36, 0.82, n1 * 0.55 + n2 * 0.45 + 0.14 * uSteam.y);
            vec3 sc = mix(vec3(1.0, 0.80, 0.62), vec3(0.80, 0.84, 0.94), smoothstep(0.0, 0.55, hgt));
            sc = mix(sc, gLit, 0.12 * (1.0 - hgt)) * (0.8 + 0.2 * live + 0.3 * surge);
            sc = mix(sc, vec3(0.5, 0.72, 1.0), min(0.6 * blueL, 0.6));
            col = mix(col, sc, dens * m * (0.14 + 0.5 * uSteam.y) * (1.0 - 0.45 * lalpha));
        }
    }
    // ---- Gewürzregen: Nelken, Sternanis, Zimt und Orangenschale rieseln von oben in den Kessel, dazu Plätzchen und
    // Kugeln, die hineinplumpsen und in den Strudel kreisen
    if (uSpiceT >= 0.0) {
        float st = uSpiceT;
        if (st < 5.2 && abs(q.x) < 0.8 && q.y > -R * uSquash * 1.1) {
            for (int k = 0; k < 40; k++) {
                float fk = float(k);
                float h1 = hash12(vec2(fk, 1.0 + uSeed)), h2 = hash12(vec2(fk, 2.0)), h3 = hash12(vec2(fk, 3.0));
                float u = (st - h3 * 3.6) / 1.1;
                if (u < 0.0 || u > 1.3) continue;
                float rho = sqrt(h1) * 0.85, th = h2 * TAU;
                vec2 tg = vec2(rho * cos(th) * Rl, (rho * sin(th) * Rl + so.y * R) * uSquash);
                vec2 p0 = vec2(tg.x * 0.45 + (h2 - 0.5) * 0.35, 0.62 + 0.25 * h1);
                if (u > 1.0) {                                               // gelandet: kleiner Ring
                    float rg = (u - 1.0) * 0.12;
                    col = mix(col, gFoam, smoothstep(0.006, 0.0, abs(length((q - tg) / vec2(1.0, uSquash)) - rg)) * (1.3 - u) * 2.0 * lalpha);
                    continue;
                }
                vec2 p = mix(p0, tg, u * u) + vec2(0.015 * sin(u * 9.0 + fk), 0.0);
                vec2 d = rot(u * (5.0 + 9.0 * h2) + fk) * (q - p);
                float kind = mod(fk, 4.0);
                float sz = 0.011 + 0.006 * h3;
                if (abs(d.x) > sz * 1.6 || abs(d.y) > sz * 1.6) continue;
                float on;
                vec3 pc;
                if (kind < 0.5) {                                            // Nelke: Stiel mit Kopf
                    on = max(step(abs(d.x), sz * 1.2) * step(abs(d.y), sz * 0.22), step(length(d - vec2(sz * 1.1, 0.0)), sz * 0.45));
                    pc = vec3(0.36, 0.17, 0.07);
                } else if (kind < 1.5) {                                     // Sternanis
                    float ar = sq(cos(atan(d.y, d.x) * 4.0));
                    on = step(length(d), sz * (0.4 + 0.8 * ar));
                    pc = mix(vec3(0.34, 0.15, 0.05), vec3(0.7, 0.42, 0.18), ar);
                } else if (kind < 2.5) {                                     // Zimtsplitter
                    on = step(abs(d.x), sz * 1.3) * step(abs(d.y), sz * 0.35);
                    pc = vec3(0.66, 0.36, 0.14) * (0.8 + 0.3 * step(0.0, d.y));
                } else {                                                     // Orangenschale
                    on = step(abs(length(d - vec2(0.0, sz)) - sz * 1.1), sz * 0.3) * step(d.y, sz * 0.6);
                    pc = vec3(1.0, 0.55, 0.08);
                }
                col = mix(col, pc * (0.9 + 0.3 * h3), on);
            }
        }
        for (int k = 0; k < 14; k++) {
            float fk = float(k);
            float lt = st - 0.25 - fk * 0.16;                     // einer nach dem anderen
            if (lt < 0.0) continue;
            float h1 = hash12(vec2(fk, 11.0 + uSeed)), h2 = hash12(vec2(fk, 12.0));
            float p = clamp((lt - 0.9) / (16.0 + 6.0 * h2), 0.0, 1.0);
            float rad = Rl * mix(0.8 * (0.6 + 0.4 * h2), 0.13, pow(p, 0.8));
            float an = h1 * TAU + p * 6.0 + RIGID * uSpinT;
            vec2 orb = vec2(cos(an) * rad, (sin(an) * rad + so.y * R) * uSquash);
            float u = clamp(lt / 0.9, 0.0, 1.0);
            vec2 c = mix(vec2(orb.x * 0.4 + (h1 - 0.5) * 0.5, 0.7), orb, u * u);
            float sz = 0.042 * (1.0 - 0.6 * p) * (0.8 + 0.4 * h1) * mix(1.4, 1.0, u);
            vec2 v = q - c;
            if (abs(v.x) > sz * 1.5 || abs(v.y) > sz * 1.5) continue;
            vec2 d = rot(lt * (0.6 + 1.5 * h2) * (h1 < 0.5 ? -1.0 : 1.0) + 5.0 * (1.0 - u)) * v / sz;
            vec4 s = bitCell(floor(h1 * 16.0), d);
            float inl = u < 1.0 ? 1.0 : lalpha;
            col = mix(col, mix(s.rgb * 1.05, gLit, 0.5 * smoothstep(0.3, 1.0, p)), s.a * (1.0 - smoothstep(0.9, 1.0, p)) * inl);
        }
    }
    // ---- Der Kessel kocht über: Aufglühen, Knall, Druckring, Glühweinfontäne, Spritzer, es läuft über den Rand
    if (ejectT >= 0.0) {
        float bt = ejectT - 1.2;
        // es läuft über den Rand und rinnt außen am Kessel hinab
        float ov = smoothstep(0.7, 1.7, ejectT) * smoothstep(8.0, 5.5, ejectT);
        if (ov > 0.01 && rpe > 0.98 && rpe < 2.2 && pe.y < 0.6 && abs(pe.x) < rimOut) {
            float xr = clamp(pe.x / rimOut, -0.999, 0.999);
            float below = -sqrt(1.0 - xr * xr) * rimOut - pe.y;                 // > 0: unterhalb der Randkante
            float sn = noise(vec2(pe.x * 7.0 + uSeed, 3.0));
            float len = (0.1 + 0.75 * noise(vec2(pe.x * 2.6 + uSeed, 9.0))) * ov * (1.0 - 0.45 * abs(xr));
            float lip = smoothstep(rimOut + 0.03, rimOut - 0.02, rpe) * step(pe.y, 0.3);
            float stream = smoothstep(0.4, 0.56, sn) * smoothstep(len, len * 0.75, below) * step(-0.03, below);
            float om = max(lip * ov, stream);
            if (om > 0.001) {
                float fl = noise(vec2(pe.x * 16.0, below * 6.0 - t * 2.5));
                vec3 oc = mix(gBody, gLit, 0.3 + 0.5 * fl) * 0.9;
                oc = mix(oc, gFoam, smoothstep(0.55, 0.85, fl) * 0.7 + lip * 0.3);
                oc += vec3(1.0, 0.9, 0.8) * smoothstep(0.5, 0.56, sn) * smoothstep(0.62, 0.56, sn) * 0.25;
                col = mix(col, oc, om * 0.92);
            }
        }
        if (bt < 0.0) {
            col += gLit * smoothstep(1.4, 0.3, rpe) * surge * 0.3;
        } else {
            col += vec3(1.0, 0.85, 0.7) * ex(-bt * 4.0) * ex(-r * 2.2) * 1.4;
            float pd = r - R - bt * 0.8;
            float pr = ex(-sq(pd * 12.0)) * ex(-bt * 1.1);
            col += plate * pr * 1.1 + gLit * pr * 0.3;
            // Fontäne: eine Säule Bowle schießt hoch, bricht oben auf und fällt in sich zusammen
            float colEnv = smoothstep(0.0, 0.2, bt) * smoothstep(3.4, 1.9, bt);
            if (colEnv > 0.01) {
                float top = (0.2 + 0.95 * smoothstep(0.0, 0.35, bt)) * (1.0 - 0.8 * smoothstep(1.9, 3.4, bt));
                float yy = q.y;
                float hk = clamp(yy / max(top, 0.05), 0.0, 1.0);
                float wc = R * (0.5 - 0.3 * hk + 0.25 * sq(hk) * hk) * (1.0 + 0.06 * sin(t * 23.0 + yy * 20.0));
                float xx = (q.x + 0.015 * sin(yy * 17.0 - t * 11.0)) / wc;
                float inb = smoothstep(1.0, 0.7, abs(xx)) * smoothstep(-0.06, 0.03, yy) * smoothstep(top, top - 0.14, yy);
                if (inb > 0.001) {
                    float sn = noise(vec2(xx * 3.0 + uSeed, yy * 7.0 - t * 9.0));
                    vec3 cc = mix(gBody * 0.9, gLit, sn);
                    cc = mix(cc, gFoam, smoothstep(0.6, 0.9, sn) * 0.8 + smoothstep(0.55, 1.0, abs(xx)) * 0.35 + 0.5 * smoothstep(0.75, 1.0, hk));
                    cc += vec3(1.0, 0.9, 0.8) * ex(-sq((xx + 0.35) * 5.0)) * 0.3;
                    col = mix(col, cc, inb * colEnv * 0.95);
                }
            }
            // Tropfen und Plätzchen fliegen aus der Fontäne im Bogen davon
            if (bt < 4.2) {
                for (int k = 0; k < 30; k++) {
                    float fk = float(k);
                    float h1 = hash12(vec2(fk, 3.0 + uSeed)), h2 = hash12(vec2(fk, 5.0)), h3 = hash12(vec2(fk, 7.0));
                    float lt = bt - h3 * 0.7;
                    if (lt < 0.0) continue;
                    vec2 vel = vec2((h1 - 0.5) * 1.5, 0.95 + 0.85 * h2 - 1.5 * lt);
                    vec2 p = vec2((h1 - 0.5) * 1.5 * lt, 0.1 + (0.95 + 0.85 * h2) * lt - 0.75 * lt * lt);
                    vec2 v = q - p;
                    if (k < 8) {                                             // Plätzchen, Kugeln, Sterne
                        float sz = 0.035 + 0.025 * h3;
                        vec2 d = rot(lt * (h2 - 0.5) * 12.0) * v / sz;
                        if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
                            vec4 s = bitCell(floor(h2 * 16.0), d);
                            col = mix(col, s.rgb * 1.1, s.a);
                        }
                    } else {                                                 // Tropfen, in Flugrichtung gestreckt
                        float sz = 0.008 + 0.012 * h3;
                        if (abs(v.x) > sz * 3.0 || abs(v.y) > sz * 3.0) continue;
                        vec2 dir = vel / max(length(vel), 0.01);
                        vec2 d = vec2(dot(v, dir) / (sz * (1.0 + 0.9 * length(vel))), dot(v, vec2(-dir.y, dir.x)) / sz);
                        float on = smoothstep(1.0, 0.75, length(d));
                        vec3 dc = mix(gBody, gLit, 0.5 + 0.5 * d.y) + vec3(1.0) * smoothstep(0.35, 0.1, length(d - vec2(0.2, 0.35))) * 0.6;
                        col = mix(col, dc, on * 0.95);
                    }
                }
            }
            // Spritzer: zwei Lagen fallender Tropfen im Raster, dazu Kleckse auf der Linse, die langsam herunterlaufen
            vec2 qs = (vUv - 0.5) * vec2(aspect, 1.0);
            float rain = smoothstep(0.9, 2.0, bt) * smoothstep(6.8, 5.0, bt);
            if (rain > 0.001) {
                for (int L = 0; L < 2; L++) {
                    float fl = float(L);
                    float n = 8.0 + 5.0 * fl;
                    vec2 g = qs * n;
                    float cx = floor(g.x);
                    float hc = hash12(vec2(cx, 40.0 + fl * 9.0 + uSeed));
                    g.y += bt * (3.4 + 2.4 * hc + fl) + hc * 20.0;
                    float cy = floor(g.y);
                    float h = hash12(vec2(cx, cy) + fl * 31.0);
                    if (h > 0.4) continue;
                    vec2 f = fract(g) - 0.5 - (vec2(hash12(vec2(cy, cx)), hash12(vec2(cy + 5.0, cx))) - 0.5) * 0.4;
                    vec2 d = f / vec2(0.09 + 0.1 * h, 0.2 + 0.3 * h);
                    d.y *= d.y > 0.0 ? 0.6 : 1.3;                                     // Tropfenform: oben spitz
                    float on = smoothstep(1.0, 0.7, length(d));
                    vec3 dc = mix(gBody, gLit, 0.4 + 0.4 * d.x) + vec3(1.0) * smoothstep(0.3, 0.05, length(d - vec2(-0.25, -0.3))) * 0.5;
                    col = mix(col, dc * (1.0 - 0.15 * fl), on * rain * 0.9);
                }
            }
            float lens = smoothstep(0.5, 0.9, bt) * smoothstep(6.6, 4.5, bt);
            if (lens > 0.001) {
                for (int k = 0; k < 5; k++) {
                    float fk = float(k);
                    float h1 = hash12(vec2(fk, 81.0 + uSeed)), h2 = hash12(vec2(fk, 82.0 + uSeed));
                    float at = bt - 0.5 - 0.35 * fk;
                    if (at < 0.0) continue;
                    vec2 c = vec2((h1 - 0.5) * aspect * 0.85, (h2 - 0.5) * 0.7 - 0.02 * at);
                    vec2 v = qs - c;
                    float rb = (0.05 + 0.04 * h1) * min(1.0, at * 9.0);
                    v.y = v.y > 0.0 ? v.y : v.y / (1.0 + 2.5 * min(at, 2.0) * step(abs(v.x), rb * 0.5));   // Nase läuft herunter
                    float rr = length(v) / rb;
                    if (rr > 1.3) continue;
                    float eg = 1.0 + 0.2 * noise(vec2(atan(v.y, v.x) * 2.5 + fk * 7.0, fk));
                    float on = smoothstep(eg, eg - 0.12, rr);
                    vec3 dc = mix(gBody, gLit, 0.5 * rr) * 0.9 + vec3(1.0, 0.95, 0.9) * smoothstep(0.3, 0.1, length(v / rb - vec2(-0.3, 0.3))) * 0.5;
                    col = mix(col, dc, on * lens * 0.72);
                }
            }
        }
    }
    // ---- Drop-Blitz, Stille, Vignette
    col += vec3(0.55, 0.75, 1.0) * uFlash * 0.28 * ex(-r * 2.0);
    col *= 0.8 + 0.2 * live;
    col *= 1.0 - 0.25 * pow(length(vUv - 0.5) * 1.3, 2.5);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
