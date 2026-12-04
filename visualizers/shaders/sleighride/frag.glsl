#version 140
// Schlittenfahrt: die Bahn ist NICHT im Bild, sie wird hier gerechnet (Pseudo-3D wie ein Arcade-Rennspiel).
// Welt: Kamera 1 Einheit über der Bahn, Tiefe z voraus. Bahnmitte in der Tiefe z: X(z) = uCurve.x z² + uCurve.y z³
// (Kurve jetzt und voraus), Höhe Y(z) = uHill z² (bergauf > 0, Kuppe < 0). Bildpunkt (Höheneinheiten, x mittig):
// x = (X(z) + lat - uCamX) / z, y = H + uHill z - c / z für eine Ebene c unter der Kamera (planeZ löst das je Pixel:
// c = 1 die Bahn, c = 1 - LIGHT_H die Lichterkette, c = 1 + LIGHT_H ihr Spiegelbild im Eis).
// Bahn: blauweißes Spiegeleis (Farbe uIce, spiegelt die Platte), Kufenspuren, Querrillen, Glitzer mit den Höhen,
// Beat-Welle als Lichtschein (uBeatAge), Zuckerstangen-Bande, Schneebanden, Lichterkette an beiden Rändern (Birnen alle
// GAP Einheiten in Rot/Grün/Gold/Blau, Lauflicht uChase rückt je Beat, Bass lässt sie glühen, Schein auf Schnee und Eis).
// Krampus: zwischen uDark.x und uDark.y (z von/bis) sind alle Lichter aus und alles ist nachtblau; uDarkK = wir sind
// mittendrin (Himmel, Gespann), uRelight = (Alter, Front): die Lichter gehen als Welle wieder an.
// Hintergrund: Platte des Winterreichs (uSceneTex, schwenkt mit uPan, hebt/senkt sich mit uHill), Schneewolken darunter,
// Polarlicht am Himmel (uAurora). Schneesturm uStorm = (Stärke, Windrichtung): Nebel nach Tiefe, Flocken quer.
// Sprites auf der Bahn uSpr[i] = (Art*100 + Zelle, lat, z, Seed), von fern nach nah sortiert: Art 0 Verkehr, 1 Bahnrand,
// 2 Schätze/Hindernisse, 3 Krampus, 4 Crew-Fan am Bahnrand, 5 Crew auf dem Rodel (beide uCrewTex: 4 Spalten x
// uCrewRows Reihen à 256x384, Fußpunkt unten). Flieger uFly[i] = (Zelle, x, y, Fortschritt). Kranz-Tor uWreathZ. Die
// ganze Welt dreht um den Horizontpunkt (uRoll: Schräglage, Salto, Welt steht kopf); das Rentiergespann (uRiderTex,
// uRider = Zelle, Größe; rote Nase uNose = x, y, Radius in der Zelle) bleibt unten in der Mitte. Darüber: Schneewolken-Tor
// (uGateT), Schnee im Fahrtwind (uSnow = Flugphase, Menge), Geschenkeregen (uRainK), Schneekanone (uCannonT), Glöckchen
// (uBellK), Einsammel-Funken (uCollect), Rumms (uStumbleT).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uRiderTex, uTrafficTex, uSideTex, uItemsTex, uFlyTex, uWreathTex, uBitsTex, uKrampusTex;
uniform vec2 uSceneSize, uRiderSize, uTrafficSize, uSideSize, uItemsSize, uFlySize, uWreathSize, uBitsSize, uKrampusSize;
uniform float uSeed, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uBeatAge, uChase;
uniform float uSpeed, uDist, uGallop, uRiding, uHill, uPan, uCamX, uLaneVel, uRoll, uHorizon, uPlateH, uNight;
uniform vec2 uCurve, uRider, uCollect, uDark, uRelight, uStorm, uSnow;
uniform vec3 uHaze, uIce, uNose, uKrEyes;
uniform float uStumbleT, uBoostK, uBellK, uAurora, uRainK, uStarsK, uCannonT, uWreathZ, uWreathFlash, uDarkK, uKrSize;
uniform float uGateT, uGateLen;
uniform sampler2D uCrewTex;
uniform vec2 uCrewSize;
uniform float uCrewRows;
uniform vec4 uSpr[20];
uniform vec4 uFly[4];
const float PI = 3.14159265;
const float ROAD_W = 1.35;            // halbe Bahnbreite (wie im Controller)
const float RAIL_W = 0.17;            // Zuckerstangen-Bande am Rand der Bahn
const float BANK_MAX = 1.8;           // so weit reicht die Schneebande höchstens nach außen
const float GAP = 2.0;                // Abstand der Birnen (wie BULB_GAP im Controller)
const float LIGHT_LAT = 1.47;         // Querlage der Lichterkette (über der Schneebande)
const float LIGHT_H = 0.36;           // Höhe der Lichterkette über der Bahn
const float BULB_R = 0.085;           // Radius einer Birne
const float Z_MAX = 62.0;             // dahinter ist Dunst

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; } return v; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
vec4 bilin(sampler2D tex, vec2 px, vec2 size, vec2 lo, vec2 hi) {
    vec2 p = clamp(px - 0.5, lo, hi);
    vec2 i = floor(p), f = fract(p);
    vec2 i1 = min(i + 1.0, hi);
    vec4 a = texture(tex, (i + 0.5) / size), b = texture(tex, (vec2(i1.x, i.y) + 0.5) / size);
    vec4 c = texture(tex, (vec2(i.x, i1.y) + 0.5) / size), d = texture(tex, (i1 + 0.5) / size);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
// Zelle eines Bogens (cols x rows, Zellgröße cs in Pixeln), d = -1..1 in der Zelle; außerhalb nichts (Hüllrechteck)
vec4 cell(sampler2D tex, vec2 size, float idx, float cols, float rows, vec2 cs, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0 || size.x < 8.0) return vec4(0.0);
    float ci = mod(idx, cols), ri = floor(idx / cols);
    vec2 lo = vec2(ci * cs.x, (rows - 1.0 - ri) * cs.y);
    return bilin(tex, lo + (d * 0.5 + 0.5) * cs, size, lo, lo + cs - 1.0);
}
// Platte des Winterreichs: waagerecht gespiegelt fortgesetzt (schwenkt endlos), senkrecht geklemmt
vec2 plateUv(vec2 uv) { return vec2(1.0 - abs(mod(uv.x, 2.0) - 1.0), clamp(uv.y, 0.0, 1.0)); }
vec3 plate(vec2 uv) { return bilin(uSceneTex, plateUv(uv) * uSceneSize, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb; }
float curveX(float z) { return uCurve.x * z * z + uCurve.y * z * z * z; }
// Tiefe z, in der der Sehstrahl die Ebene camh unter der Kamera trifft (folgt Kuppe und Senke); -1 = trifft nicht
float planeZ(float dy, float camh) {
    float D = dy * dy + 4.0 * uHill * camh;
    if (D < 0.0) return -1.0;
    float den = sqrt(D) - dy;
    return den > 0.0005 ? 2.0 * camh / den : -1.0;
}
// Stern mit vier Strahlen (Glitzer)
float star(vec2 d, float r) {
    float l = length(d);
    float core = exp(max(-sq(l / r) * 3.0, -60.0));
    float rays = exp(max(-abs(d.x) / (r * 0.12), -60.0)) * exp(max(-abs(d.y) / (r * 1.6), -60.0))
               + exp(max(-abs(d.y) / (r * 0.12), -60.0)) * exp(max(-abs(d.x) / (r * 1.6), -60.0));
    return core + rays * 0.8;
}
// Krampus-Stück: 1 = hier sind die Lichter aus
float darkAt(float z) {
    if (uDark.y <= 0.0) return 0.0;
    return smoothstep(uDark.x - 1.2, uDark.x + 0.3, z) * smoothstep(uDark.y + 0.3, uDark.y - 1.2, z);
}
vec3 nightBlue(vec3 c, float k) { return mix(c, vec3(luma(c)) * vec3(0.1, 0.17, 0.38) + vec3(0.0, 0.004, 0.02), k * 0.94); }
// Schneesturm: Nebel nach Tiefe (die Sicht schrumpft auf wenige Einheiten)
float fogAt(float z) {
    float v = mix(34.0, 6.5, uStorm.x);
    return uStorm.x * (1.0 - exp(max(-z * z / (v * v), -60.0)));
}
// Lichterkette: Farbe der Birne n (fest: Rot, Grün, Gold, Blau) und ihre Helligkeit in der Tiefe zb
vec3 bulbColor(float n) {
    float k = mod(n, 4.0);
    return k < 0.5 ? vec3(1.0, 0.15, 0.1) : (k < 1.5 ? vec3(0.18, 1.0, 0.3) : (k < 2.5 ? vec3(1.0, 0.7, 0.16) : vec3(0.22, 0.48, 1.0)));
}
float bulbLit(float n, float zb) {
    float ph = abs(mod(n - uChase + 2.0, 4.0) - 2.0);                 // 0 = die Birne, bei der das Lauflicht gerade ist
    float lit = 0.4 + 0.95 * smoothstep(1.0, 0.0, ph) + 0.6 * uBassS;
    lit *= 1.0 - darkAt(zb);
    if (uRelight.x >= 0.0 && zb < uRelight.y)                          // Lichtstoß: die Welle zündet Birne um Birne
        lit += 2.4 * exp(max(-(uRelight.y - zb) * 0.07, -60.0)) * exp(-uRelight.x * 1.6);
    return lit;
}
// Die Birnen selbst (camh = 1 - LIGHT_H) bzw. ihr Spiegelbild im Eis (camh = 1 + LIGHT_H, soft > 1 = verwaschen).
// rgb = Lichtschein (additiv), a = Deckkraft von Glaskörper und Kabel, deren Farbe in glass
vec4 lights(vec2 w, float camh, float soft, out vec3 glass) {
    glass = vec3(0.0);
    float z = planeZ(w.y, camh);
    if (z <= 0.0 || z > Z_MAX) return vec4(0.0);
    float lat = w.x * z - curveX(z) + uCamX;
    float dl = abs(lat) - LIGHT_LAT;
    float R = BULB_R * soft;
    if (abs(dl) > R * 4.5) return vec4(0.0);
    float s = uDist + z;
    float n = floor(s / GAP + 0.5);
    float zb = max(n * GAP - uDist, 0.3);                              // die Birne selbst: Ort auf dem Schirm, dort ist sie rund
    vec2 bp = vec2((curveX(zb) + sign(lat) * LIGHT_LAT - uCamX) / zb, uHill * zb - camh / zb);
    vec2 bd = (w - bp) * vec2(1.0, soft > 1.5 ? 0.4 : 1.0);            // Spiegelbild: im Eis zum Streifen gezogen
    float d2 = dot(bd, bd) * zb * zb / (R * R);
    float lit = bulbLit(n, zb);
    vec3 bc = bulbColor(n);
    float vis = (1.0 - smoothstep(Z_MAX * 0.5, Z_MAX, z)) * smoothstep(0.6, 1.6, z) * (1.0 - 0.75 * fogAt(z));
    float px = z / iResolution.y;
    float body = smoothstep(1.0 + 2.0 * px / R, 0.75, d2);             // Glaskörper: farbig, auch wenn er aus ist
    float wire = smoothstep(0.016 + 1.5 * px, 0.004, abs(dl + 0.02 * sq(2.0 * (s - n * GAP) / GAP) - 0.02)) * 0.75;   // Kabel hängt leicht durch
    glass = mix(vec3(0.03, 0.1, 0.06), bc * (0.16 + 0.62 * min(lit, 1.5)) + vec3(1.0, 0.95, 0.85) * 0.3 * min(lit, 2.0) * exp(max(-d2 * 5.0, -60.0)), body);
    vec3 glow = bc * (exp(max(-d2 * 1.6, -60.0)) * 0.45 + exp(max(-d2 * 0.28, -60.0)) * 0.4) * lit;
    return vec4(glow * vis, max(body, wire) * vis);
}
// Polarlicht: zwei wogende Vorhänge, unten grün, nach oben violett, Strahlen ziehen durch
vec3 aurora(vec2 w, float t) {
    vec3 acc = vec3(0.0);
    for (int k = 0; k < 2; k++) {
        float fk = float(k);
        float base = 0.11 + 0.14 * fk + 0.05 * sin(w.x * 1.7 + t * 0.35 + fk * 2.0 + uSeed) + 0.025 * sin(w.x * 4.3 - t * 0.5 + fk);
        float h = w.y - base;
        if (h > 0.0) {
            float rays = 0.45 + 0.55 * noise(vec2(w.x * 13.0 + t * 0.9 * (fk * 2.0 - 1.0) + fk * 7.0, t * 0.35 + fk));
            float body = smoothstep(0.0, 0.012, h) * exp(max(-h / (0.1 + 0.16 * rays), -60.0));
            acc += mix(vec3(0.15, 1.0, 0.45), vec3(0.62, 0.22, 1.0), smoothstep(0.0, 0.26, h)) * body * (0.35 + 0.65 * rays);
        }
    }
    return acc;
}
// Fallender Kleinkram (Geschenkeregen): Raster in Spalten, jede Spalte eigenes Falltempo, je Feld ein Teil aus xmas_bits
vec4 giftLayer(vec2 q, float t, float cols, float speed, float seed, float amount) {
    float gx = q.x * cols;
    float col = floor(gx);
    float gy = (q.y + t * speed * (0.7 + 0.6 * hash12(vec2(col, seed)))) * cols + hash12(vec2(col, seed + 3.0)) * 7.0;
    vec2 id = vec2(col, floor(gy));
    float h = hash12(id + seed);
    if (h > amount) return vec4(0.0);
    vec2 f = vec2(fract(gx), fract(gy)) - 0.5;
    f -= (vec2(hash12(id + 7.1), hash12(id + 9.3)) - 0.5) * 0.35;
    vec2 d = rot(sin(t * (1.5 + 3.0 * h) + h * 40.0) * 0.7) * f / 0.28;            // pendelt wie am Fallschirm
    return cell(uBitsTex, uBitsSize, floor(hash12(id + 2.2) * 16.0), 8.0, 2.0, vec2(128.0), d);
}
// Schnee im Fahrtwind: Sektoren um den Fluchtpunkt, in jedem läuft eine Flocke von innen nach außen, wird dabei
// größer und mit dem Tempo zum Streifen (stretch)
float flyFlakes(float a, float r, float sectors, float seed, float phase, float stretch) {
    float u = (a / (2.0 * PI) + 0.5) * sectors;
    float si = floor(u);
    float h = hash12(vec2(si, seed));
    float ph = fract(h * 13.0 + phase * (0.6 + 0.2 * floor(hash12(vec2(seed + 5.0, si)) * 5.0)));
    float rr = 0.02 + ph * ph * 1.35;
    float size = 0.0022 + 0.0075 * ph;
    float da = (fract(u) - 0.5 - (h - 0.5) * 0.6) * (2.0 * PI / sectors) * r;
    float len = size + stretch * rr;
    float m = exp(max(-sq(da / size), -60.0)) * exp(max(-sq((r - rr) / len), -60.0));
    return m * smoothstep(0.02, 0.2, ph) * smoothstep(1.0, 0.9, ph) * (size / len * 0.55 + 0.45);
}
// Schnee im Stand: rieselt in zwei Lagen und pendelt
float fallFlakes(vec2 q, float t, float cols, float speed, float seed) {
    float gx = (q.x + 0.012 * sin(q.y * 9.0 + t * 0.9 + seed * 3.0)) * cols;
    float col = floor(gx);
    float gy = (q.y + t * speed * (0.7 + 0.6 * hash12(vec2(col, seed)))) * cols + hash12(vec2(col, seed + 3.0)) * 7.0;
    vec2 id = vec2(col, floor(gy));
    float h = hash12(id + seed);
    if (h > 0.4) return 0.0;
    vec2 f = vec2(fract(gx), fract(gy)) - 0.5 - (vec2(hash12(id + 7.1), hash12(id + 9.3)) - 0.5) * 0.6;
    return exp(max(-dot(f, f) / sq(0.07 + 0.09 * h), -60.0));
}
// Schneesturm: Flocken jagen als kurze Streifen quer durchs Bild
float stormFlakes(vec2 q, float t, float cols, float speed, float seed, float dir) {
    vec2 p = vec2(q.x * dir + t * speed, q.y + q.x * dir * 0.2);
    float gy = p.y * cols;
    float row = floor(gy);
    float gx = p.x * (0.7 + 0.6 * hash12(vec2(row, seed))) * cols * 0.3 + hash12(vec2(row, seed + 3.0)) * 9.0;
    vec2 id = vec2(floor(gx), row);
    float h = hash12(id + seed);
    if (h > 0.6) return 0.0;
    vec2 f = vec2(fract(gx), fract(gy)) - 0.5;
    f.y -= (hash12(id + 5.1) - 0.5) * 0.6;
    return exp(max(-sq(f.x / 0.3), -60.0)) * exp(max(-sq(f.y / 0.13), -60.0));
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    vec2 q = vec2((vUv.x - 0.5) * aspect, vUv.y);                     // Höheneinheiten, x mittig
    float H = uHorizon;
    float stumble = uStumbleT >= 0.0 ? exp(-uStumbleT * 3.0) : 0.0;
    float hop = uBeatPulse * uBeatPulse * uLive * uRiding;
    float storm = uStorm.x;
    // ---- Welt: dreht um den Horizontpunkt (Schräglage, Salto, kopfüber), Booster zieht das Bild auseinander,
    // Hufschlag (Bass) und Trab wippen, Rumms rüttelt, der Sturm zerrt am Schlitten
    vec2 w = q - vec2(0.0, H);
    w = rot(uRoll + 0.05 * stumble * sin(uStumbleT * 30.0) + 0.014 * storm * sin(t * 2.3) * sin(t * 0.7)) * w;
    w *= 1.0 - 0.1 * uBoostK;
    w.y += 0.006 * sin(uGallop * 2.0) * uSpeed + 0.012 * hop + 0.004 * uBassS * sin(t * 31.0) * uRiding
         + 0.02 * stumble * sin(uStumbleT * 45.0) + 0.004 * storm * sin(t * 19.0);
    float dy = w.y;                                                    // Höhe über dem Horizont
    float wr = length(w), wa = atan(w.y, w.x);
    // Farbe des Schneetreibens (nur im Sturm: Böen ziehen durch)
    vec3 fogc = vec3(0.86, 0.9, 0.96) * (1.0 - 0.38 * uNight);
    if (storm > 0.005) fogc *= 0.8 + 0.34 * fbm(vec2(q.x * 2.2 - t * uStorm.y * 1.7, q.y * 3.0 + t * 0.4));
    // ---- Hintergrund: Platte schwenkt mit der Kurve, hebt/senkt sich gegen die Kuppe
    float pz = 1.14;
    vec2 puv = vec2(0.5 + w.x / (aspect * pz) + uPan * 0.6, uPlateH + (dy + uHill * 9.0) / pz);
    vec3 col = plate(puv);
    if (uSceneSize.x < 8.0)                                            // Platte fehlt: Winterhimmel als Verlauf
        col = mix(uHaze, mix(vec3(0.32, 0.5, 0.86), vec3(0.03, 0.05, 0.16), uNight), smoothstep(-0.15, 0.5, dy));
    // Schneewolken tief unter der Bahn: Fetzen ziehen mit der Strecke vorbei (Tempogefühl neben der Bahn)
    if (dy < -0.01) {
        float z2 = 5.0 / -dy;
        float lat2 = w.x * z2 - curveX(min(z2, 40.0)) * 0.25 + uCamX;
        vec2 cp = vec2(lat2 * 0.1, (uDist + z2) * 0.1);
        float cl = noise(cp) * 0.64 + noise(cp * 2.3 + 4.1) * 0.36;
        float wisps = smoothstep(0.5, 0.8, cl) * smoothstep(0.0, 0.12, -dy) * smoothstep(90.0, 30.0, z2);
        col = mix(col, mix(vec3(1.0), uHaze, 0.4) * (1.0 - 0.5 * uNight), wisps * 0.4);
    }
    // Himmel: Sterne funkeln mit den Höhen (nachts mehr), Polarlicht, Sternschnuppen beim Ereignis
    if (dy > 0.02) {
        vec2 sg = w * 30.0;
        vec2 sp = floor(sg);
        float tw = step(0.93 - 0.05 * uNight, hash12(sp + 3.0)) * (0.5 + 0.5 * sin(t * (3.0 + 6.0 * hash12(sp)) + hash12(sp + 9.0) * 6.28));
        vec2 sd = fract(sg) - 0.5 - (vec2(hash12(sp + 1.3), hash12(sp + 4.1)) - 0.5) * 0.6;
        col += vec3(0.9, 0.96, 1.0) * star(sd, 0.11) * tw * (0.08 + 0.5 * uNight + 0.8 * uHighS) * smoothstep(0.02, 0.2, dy);
        if (uAurora > 0.01) col += aurora(w, t) * uAurora * (0.75 + 0.35 * uBassS) * smoothstep(0.02, 0.1, dy);
        if (uStarsK > 0.01) {
            for (int k = 0; k < 3; k++) {
                float fk = float(k);
                float ph = t * 0.55 + fk * 0.37 + uSeed;
                float n = floor(ph), fr = fract(ph);
                vec2 p0 = vec2((hash12(vec2(n, fk)) - 0.3) * aspect, 0.25 + 0.3 * hash12(vec2(fk, n)));
                vec2 dir = normalize(vec2(-1.0, -0.45));
                vec2 rel = w - (p0 + dir * fr * 1.2);
                float along = dot(rel, -dir), across = abs(dot(rel, vec2(-dir.y, dir.x)));
                float streak = smoothstep(0.35, 0.0, along) * step(0.0, along) * exp(max(-across * 260.0, -60.0));
                float head = exp(max(-dot(rel, rel) * 5000.0, -60.0));
                col += (vec3(1.0, 0.9, 0.6) * streak * 0.9 + vec3(1.0) * head * 1.5) * uStarsK * sin(fr * PI);
            }
        }
    }
    // ---- Flieger am Himmel: kommen klein aus der Ferne, ziehen größer werdend nach außen oben vorbei
    for (int i = 0; i < 4; i++) {
        vec4 fl = uFly[i];
        if (fl.w < 0.0) continue;
        float k = fl.w;
        vec2 pos = vec2(fl.y * (0.25 + 1.5 * k * k), fl.z * (0.5 + 2.2 * k * k) + 0.012 * sin(t * 1.3 + fl.y * 9.0));
        float sz = 0.035 + 0.26 * k * k;
        vec2 d = (w - pos) / sz;
        vec4 s = cell(uFlyTex, uFlySize, fl.x, 8.0, 2.0, vec2(192.0), d);
        s.rgb = mix(s.rgb, uHaze, 0.45 * (1.0 - k)) * (1.0 - 0.35 * uNight);
        col = mix(col, s.rgb, s.a * smoothstep(0.0, 0.08, k) * smoothstep(1.0, 0.85, k));
    }
    // Alles Ferne: beim Krampus nachtblau, im Schneesturm weiß
    col = nightBlue(col, uDarkK);
    col = mix(col, fogc, storm * 0.96);
    // ---- Die Bahn: z und Querlage aus dem Bildpunkt (geschlossen gelöst, Kuppe versteckt die Bahn dahinter)
    float z = planeZ(dy, 1.0);
    float iceA = 0.0;                                                  // hier ist blankes Eis (für das Spiegelbild der Lichterkette)
    if (z > 0.0 && z < Z_MAX) {
        float lat = w.x * z - curveX(z) + uCamX;
        float al = abs(lat);
        if (al < ROAD_W + BANK_MAX) {
            float px = z / iResolution.y;                              // Breite eines Pixels in der Tiefe z
            float pxs = z * px;                                        // Länge eines Pixels in Fahrtrichtung
            float far = smoothstep(Z_MAX * 0.45, Z_MAX, z);
            float s = uDist + z;
            float dk = darkAt(z), fg = fogAt(z);
            float amb = 1.0 - 0.4 * uNight;                            // nachts leuchtet nur die Lichterkette
            // Schein der nächsten Birne auf Schnee, Bande und Eis
            float bn = floor(s / GAP + 0.5);
            float bds = s - bn * GAP;
            vec3 pool = bulbColor(bn) * bulbLit(bn, bn * GAP - uDist) * exp(max(-(sq(al - LIGHT_LAT) * 2.2 + bds * bds * 3.2), -60.0));
            // Glitzer mit den Höhen (Eiskristalle auf Eis und Schnee)
            vec2 gg = vec2(lat * 5.0, s * 2.5);
            vec2 gc = floor(gg);
            float gl = step(0.8 - 0.15 * uHighS, hash12(gc)) * (0.5 + 0.5 * sin(t * 9.0 + hash12(gc + 5.0) * 6.28));
            vec2 gd = fract(gg) - 0.5 - (vec2(hash12(gc + 2.7), hash12(gc + 6.3)) - 0.5) * 0.6;
            vec3 glit = vec3(0.85, 0.95, 1.0) * star(gd, 0.13) * gl * (0.25 + 0.9 * uHighS) * smoothstep(34.0, 3.0, z);
            vec3 hz = mix(uHaze, vec3(1.0), 0.25);
            if (al > ROAD_W - px) {
                // Schneebande: wellige Außenkante, weiche Buckel, bläuliche Schatten
                float e = al - ROAD_W;
                float bw = 1.15 + 0.6 * noise(vec2(s * 0.3, sign(lat) * 7.0 + 3.0));
                float bankA = smoothstep(bw, bw - 0.14 - 2.0 * px, e) * (1.0 - far * far);
                float lump = noise(vec2(lat * 2.6, s * 0.7));
                vec3 snow = mix(vec3(0.74, 0.83, 0.98), vec3(1.0), 0.25 + 0.75 * lump) * amb;
                snow *= mix(vec3(1.0), vec3(0.72, 0.8, 0.95), smoothstep(bw - 0.45, bw, e));   // die Außenkante fällt ab (blauer Schatten)
                snow *= 0.84 + 0.16 * smoothstep(0.0, 0.22, e);        // Kehle an der Bande
                snow = snow * (1.0 - 0.25 * min(1.0, luma(pool))) + pool * 0.5 + glit * 0.7;
                snow = nightBlue(snow, dk);
                snow = mix(mix(snow, fogc, fg), hz, far * 0.75);
                col = mix(col, snow, bankA);
            }
            if (al < ROAD_W + 2.0 * px) {
                float roadA = smoothstep(ROAD_W + px, ROAD_W - px, al) * (1.0 - far * far);
                float inner = ROAD_W - RAIL_W;
                // Eis: in der Mitte blank und tief, zum Rand und in Flecken bereift; spiegelt Himmel und Land
                float frost = clamp(smoothstep(0.35, 1.0, al / inner) * 0.6 + 0.5 * noise(vec2(lat * 1.7, s * 0.45)), 0.0, 1.0);
                vec3 rc = mix(uIce * vec3(0.3, 0.5, 0.8), mix(uIce, vec3(1.0), 0.5), frost * 0.8) * amb;
                vec2 ruv = vec2(puv.x + 0.004 * sin(s * 1.3 + lat * 5.0), uPlateH + (uHill * 9.0 - dy * 0.85) / pz);
                vec3 refl = texture(uSceneTex, plateUv(ruv)).rgb;
                if (uSceneSize.x < 8.0) refl = uHaze;
                refl += vec3(0.1, 0.7, 0.35) * uAurora * 0.35;
                rc = mix(rc, refl * mix(vec3(1.0), uIce, 0.35), (0.2 + 0.5 * smoothstep(2.0, 30.0, z)) * (1.0 - 0.55 * frost));
                // Kufenspuren: feine Doppelrillen längs, leicht geschlängelt
                float u = (lat + 0.07 * sin(s * 0.13 + floor(lat / 0.46 + 0.5) * 2.1)) / 0.46;
                float lw = 0.035 + 3.0 * px / 0.46;
                float scr = smoothstep(lw, 0.0, abs(fract(u) - 0.5)) + smoothstep(lw, 0.0, abs(fract(u + 0.13) - 0.5));
                rc += vec3(0.9, 0.96, 1.0) * scr * 0.16 * smoothstep(30.0, 4.0, z);
                // Querrillen alle 4 Einheiten (dunkle Fuge, helle Kante dahinter), feine alle 1: daran sieht man das Tempo
                float g4 = abs(fract(s / 4.0) - 0.5) * 4.0;
                float gv = smoothstep(2.5, 0.6, pxs);
                rc *= 1.0 - 0.34 * smoothstep(0.07 + pxs, 0.02, g4) * gv;
                rc += vec3(1.0) * smoothstep(0.1 + pxs, 0.0, abs(g4 - 0.13)) * 0.22 * gv;
                rc *= 1.0 - 0.1 * smoothstep(0.03 + pxs, 0.0, abs(fract(s) - 0.5)) * smoothstep(0.5, 0.1, pxs);
                rc *= mix(0.9, 1.0, smoothstep(0.0, 0.08, abs(fract(s / 8.0) - 0.5) - 0.25 + 0.04));
                // Spiegelglanz zur Mitte und in die Ferne, Glitzer
                rc += vec3(1.0) * sq(max(0.0, 1.0 - al / inner)) * smoothstep(3.0, 28.0, z) * 0.2 * amb;
                rc += glit;
                // Beat-Welle: ein Lichtschein läuft über das Eis nach vorn
                float wz = 2.0 + uBeatAge * 46.0;
                rc += mix(uIce, vec3(1.0), 0.5) * exp(max(-sq((z - wz) / (1.2 + 0.08 * wz)), -60.0)) * 0.32 * uLive * max(0.0, 1.0 - uBeatAge * 1.4);
                if (uRelight.x >= 0.0)                                 // Lichtstoß nach dem Krampus: goldene Welle
                    rc += vec3(1.0, 0.8, 0.4) * exp(max(-sq((z - uRelight.y) / 3.0), -60.0)) * 0.7 * exp(-uRelight.x * 1.5);
                rc += pool * (0.35 + 0.25 * frost);
                iceA = roadA * smoothstep(inner + px, inner - px, al) * (1.0 - 0.6 * frost) * (1.0 - fg);
                // Bande: Zuckerstange, rot-weiß gedreht, rund und glänzend
                float rail = smoothstep(inner - px, inner + px, al);
                if (rail > 0.0) {
                    float v = clamp((al - inner) / RAIL_W, 0.0, 1.0);
                    float st = fract(s / 1.4 + v * 0.55);
                    float aa = pxs / 1.4 + 0.02;
                    float red = smoothstep(0.0, aa, st) * smoothstep(0.5 + aa, 0.5, st);
                    red = mix(red, 0.5, smoothstep(0.12, 0.45, aa));
                    vec3 cane = mix(vec3(1.0, 0.97, 0.95), vec3(0.9, 0.07, 0.1), red) * (0.6 + 0.5 * sin(v * PI)) * amb;
                    cane += vec3(1.0) * smoothstep(0.12, 0.0, abs(v - 0.36)) * 0.35 * amb + pool * 0.3;
                    rc = mix(rc, cane, rail);
                }
                rc = nightBlue(rc, dk);
                rc = mix(mix(rc, fogc, fg), hz, far * 0.75);
                col = mix(col, rc, roadA);
            }
        }
    }
    // ---- Lichterkette über beiden Schneebanden und ihr Spiegelbild im Eis
    vec3 glass;
    if (iceA > 0.01) {
        vec4 lm = lights(w, 1.0 + LIGHT_H, 2.0, glass);
        col += lm.rgb * iceA * 1.1;
    }
    vec4 lt = lights(w, 1.0 - LIGHT_H, 1.0, glass);
    col = mix(col, glass, lt.a) + lt.rgb;
    // ---- Sprites auf und an der Bahn (von fern nach nah). Kuppe (uHill < 0): ab crestZ fällt die Bahn weg
    float crestZ = uHill < -0.00001 ? 1.0 / sqrt(-uHill) : 1000.0;
    float crestY = uHill < -0.00001 ? -2.0 * sqrt(-uHill) : -10.0;
    for (int i = 0; i < 20; i++) {
        vec4 sp = uSpr[i];
        float sz = sp.z;
        if (sz <= 0.0) continue;
        float kind = floor(sp.x / 100.0 + 0.001), ci = sp.x - kind * 100.0;
        float hgt = kind < 0.5 ? 1.25 : (kind < 1.5 ? 2.7 + 0.9 * sp.w : (kind < 2.5 ? 0.62 : (kind < 3.5 ? uKrSize : (kind < 4.5 ? 1.95 : 1.6))));   // Höhe in Welteinheiten
        float asp = kind > 2.5 ? 256.0 / 384.0 : 1.0;
        float lift = 0.0;
        bool treasure = kind > 1.5 && kind < 2.5 && ci < 8.0;
        if (treasure) lift = 0.38 + 0.1 * sin(t * 3.0 + sp.w * 6.28);                                  // Schätze schweben
        if (kind < 0.5) lift = 0.03 * abs(sin(t * 7.0 + sp.w * 6.28));                                 // Verkehr ruckelt übers Eis
        if (kind > 3.5 && kind < 4.5) lift = 0.16 * uBeatPulse * (0.6 + 0.4 * sp.w);                   // Fans springen im Takt
        if (kind > 4.5) lift = 0.04 * abs(sin(t * 9.0 + sp.w * 6.28));                                 // Rodel holpert
        vec2 foot = vec2((curveX(sz) + sp.y - uCamX) / sz, uHill * sz - (1.0 - lift) / sz);
        float hs = hgt / sz;                                             // Höhe auf dem Schirm
        vec2 d = vec2((w.x - foot.x) / (hs * 0.5 * asp), (w.y - foot.y) / hs * 2.0 - 1.0);
        if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) continue;
        if (sz > crestZ && w.y < crestY) continue;                      // hinter der Kuppe: nur was darüber ragt
        vec4 s;
        if (kind < 0.5) s = cell(uTrafficTex, uTrafficSize, ci, 8.0, 2.0, vec2(192.0), d);
        else if (kind < 1.5) s = cell(uSideTex, uSideSize, ci, 8.0, 2.0, vec2(256.0), d);
        else if (kind < 2.5) {
            if (treasure) d = rot(0.25 * sin(t * 2.0 + sp.w * 9.0)) * d;
            s = cell(uItemsTex, uItemsSize, ci, 8.0, 2.0, vec2(128.0), d);
        } else if (kind < 3.5) s = cell(uKrampusTex, uKrampusSize, ci, 4.0, 2.0, vec2(256.0, 384.0), d);
        else {
            if (kind < 4.5) d.x += 0.07 * sin(t * 4.0 + sp.w * 6.28) * (d.y * 0.5 + 0.5);              // Fans wiegen sich (Füße stehen)
            else d = rot(0.06 * sin(t * 2.3 + sp.w * 6.28)) * (d + vec2(0.0, 1.0)) - vec2(0.0, 1.0);   // Rodler legt sich in die Kurve
            s = cell(uCrewTex, uCrewSize, ci, 4.0, max(1.0, uCrewRows), vec2(256.0, 384.0), d);
        }
        float sdk = darkAt(sz);
        float a = s.a * smoothstep(46.0, 38.0, sz) * smoothstep(0.9, 1.5, sz);
        vec3 sc = s.rgb * (1.0 - 0.25 * uNight * (treasure ? 0.0 : 1.0));
        if (treasure) sc += sc * (0.25 + 0.5 * uBeatPulse);                                            // Schätze glühen im Takt
        if (kind > 1.5 && kind < 2.5 && !treasure) sc += vec3(1.0, 0.3, 0.2) * smoothstep(12.0, 3.0, sz) * (0.5 + 0.5 * sin(t * 16.0)) * 0.3;
        sc = nightBlue(sc, sdk * (treasure ? 0.8 : 1.0));                                              // Krampus-Stück: nur Schatten
        sc = mix(mix(sc, uHaze, 0.5 * smoothstep(20.0, 46.0, sz)), fogc, fogAt(sz));
        col = mix(col, sc, a);
        float edge = smoothstep(1.0, 0.55, max(abs(d.x), abs(d.y)));     // Lichthof/Aura laufen zum Hüllrand auf null
        if (treasure) {                                                                                 // Lichthof
            float halo = exp(max(-dot(d, d) * 2.2, -60.0)) * edge * smoothstep(46.0, 30.0, sz);
            col += vec3(1.0, 0.85, 0.45) * halo * (0.12 + 0.25 * uBeatPulse) * (1.0 - s.a) * (1.0 - 0.8 * sdk) * (1.0 - fogAt(sz));
        }
        if (kind > 2.5 && kind < 3.5) {                                                                 // Krampus: Finsternis um ihn, rote Augen
            float aura = exp(max(-dot(d, d) * 1.2, -60.0)) * edge;
            col = nightBlue(col, aura * 0.75 * (1.0 - s.a));
            vec2 dd = d - (uKrEyes.xy * 2.0 - 1.0);
            dd.y *= 1.5;                                                                                // Zelle ist 256x384
            float e2 = (sq(abs(dd.x) - uKrEyes.z * 2.0) + dd.y * dd.y) / sq(0.03);
            float flick = 0.8 + 0.2 * sin(t * 23.0 + sp.w * 9.0);
            col += (vec3(1.0, 0.1, 0.04) * (exp(max(-e2 * 0.8, -60.0)) * 1.5 + exp(max(-e2 * 0.07, -60.0)) * 0.45)
                  + vec3(1.0, 0.75, 0.5) * exp(max(-e2 * 4.0, -60.0)) * 0.8) * edge * flick * smoothstep(46.0, 34.0, sz) * step(0.02, s.a + aura);
        }
    }
    // ---- Kranz-Tor: der Adventskranz steht mitten auf der Bahn, das Loch wird größer als das Bild
    if (uWreathZ > 0.0) {
        float dz = uWreathZ;
        vec2 c = vec2((curveX(dz) - uCamX * 0.4) / dz, uHill * dz + 0.6 / dz);
        float r = 4.2 / dz;
        vec2 d = (w - c) / r;
        vec4 s = cell(uWreathTex, uWreathSize, 0.0, 1.0, 1.0, uWreathSize, d);
        s.rgb = mix(s.rgb, uHaze, 0.5 * smoothstep(20.0, 46.0, dz)) * (1.0 + 0.25 * uBeatPulse) * (1.0 - 0.15 * uNight);
        s.rgb = mix(nightBlue(s.rgb, darkAt(dz)), fogc, fogAt(dz));
        col = mix(col, s.rgb, s.a * smoothstep(46.0, 36.0, dz) * smoothstep(0.25, 0.9, dz));
    }
    if (uWreathFlash >= 0.0) {                                          // hindurch: Tannennadeln und Goldkugeln fliegen nach außen
        float seg = floor(wa * 11.0 / PI);
        float ring = exp(max(-sq((wr - 0.25 - uWreathFlash * 1.1) / 0.09), -60.0));
        float on = step(0.5, fract(wa * 11.0 / PI + hash12(vec2(seg, 1.0))));
        vec3 rc = mix(vec3(0.25, 0.85, 0.35), mix(vec3(1.0, 0.8, 0.3), vec3(1.0, 0.2, 0.15), step(0.5, hash12(vec2(seg, 4.0)))), step(0.45, hash12(vec2(seg, 2.0))));
        col += rc * ring * on * (1.0 - uWreathFlash / 1.5) * 1.2;
        col += vec3(1.0, 0.85, 0.55) * exp(-uWreathFlash * 6.0) * 0.5;
    }
    // ---- Booster: der Rand des Bilds zieht hell nach außen (die Streifen kommen vom Schnee im Fahrtwind)
    if (uBoostK > 0.01) col = mix(col, col * 1.14 + vec3(0.02, 0.06, 0.05), uBoostK * smoothstep(0.2, 0.9, wr));
    // ---- Schneewolken-Tor: die Bahn taucht in eine Schneewolke (vom Fluchtpunkt her), in der Mitte ist alles Wolke,
    // dann reißt es auf
    if (uGateT >= 0.0) {
        float k = uGateT / uGateLen;
        float r = length(w * vec2(0.8, 1.25));
        vec2 gd = w / max(wr, 1e-4);                                   // Richtung statt Winkel: keine Naht bei 180 Grad
        float n = fbm(gd * 1.7 + vec2(uSeed, r * 3.0 - t * 2.4));
        float m;
        if (k < 0.5) m = smoothstep(-0.12, 0.12, smoothstep(0.0, 0.44, k) * 1.9 + n * 0.5 - 0.25 - r);          // wächst von innen
        else m = smoothstep(-0.12, 0.12, r + n * 0.5 - 0.25 - smoothstep(0.56, 1.0, k) * 1.9);                  // reißt von innen auf
        float streak = fbm(gd * 5.5 + vec2(3.7, r * 1.5 - t * 6.0 * (0.5 + uSpeed)));
        vec3 cc = mix(vec3(0.9, 0.93, 1.0), mix(uHaze, vec3(0.5, 0.58, 0.8), 0.5), 0.25 + 0.5 * streak) * (0.66 + 0.4 * n);
        cc *= 1.0 - 0.3 * uNight * step(0.5, k);
        cc += vec3(1.0) * smoothstep(0.62, 0.9, streak) * 0.2;                                                  // Schneefahnen
        col = mix(col, cc, m);
    }
    // ---- Das Rentiergespann von hinten: unten in der Mitte, wippt im Trab, lehnt sich in den Spurwechsel
    {
        float hR = uRider.y;
        float bob = (0.012 * abs(sin(uGallop)) * (0.4 + uSpeed) + 0.03 * hop) * uRiding - 0.02 * stumble * abs(sin(uStumbleT * 20.0));
        vec2 base = vec2(clamp(uLaneVel, -1.5, 1.5) * 0.02, -0.03 + bob);
        vec2 d = (q - base) / (hR * 0.5);
        d.y -= 1.0;
        vec2 dl = rot(-clamp(uLaneVel, -1.5, 1.5) * 0.05 + 0.012 * sin(uGallop) * uSpeed) * (d + vec2(0.0, 1.0)) - vec2(0.0, 1.0);
        vec4 s = cell(uRiderTex, uRiderSize, uRider.x, 4.0, 1.0, vec2(512.0), dl);
        if (s.a > 0.003) {
            vec3 rc = s.rgb * (1.0 - 0.3 * uNight) * (0.96 + 0.1 * uBassS);
            rc = mix(nightBlue(rc, uDarkK * 0.92), fogc, storm * 0.25);
            rc += vec3(1.0, 0.4, 0.4) * stumble * 0.25;
            col = mix(col, rc, s.a);
        }
        // Schneestaub stiebt links und rechts von den Kufen weg
        float sx = abs(q.x - base.x);
        if (q.y < 0.2 && sx > 0.12 && sx < 0.8 && uSpeed > 0.05) {
            float m = smoothstep(0.12, 0.3, sx) * smoothstep(0.8, 0.4, sx) * smoothstep(0.2, 0.0, q.y);
            float dust = noise(vec2(sx * 20.0 - t * 15.0 * (0.4 + uSpeed), q.y * 26.0 - t * 7.0 + sign(q.x) * 5.0));
            col = mix(col, mix(vec3(1.0), vec3(0.3, 0.42, 0.75), uDarkK), smoothstep(0.55, 0.95, dust) * m * min(1.0, uSpeed * 1.2 + 0.5 * uBoostK) * 0.75);
        }
        // Die rote Nase des Leittiers glüht mit dem Bass (auf dem Krampus-Stück das einzige Licht)
        if (uRiderSize.x >= 8.0 && abs(dl.x) < 1.0 && abs(dl.y) < 1.0) {
            vec2 nd = dl - (uNose.xy * 2.0 - 1.0);
            float n2 = dot(nd, nd) / sq(uNose.z * 2.0);
            if (n2 < 60.0) {
                float glow = 0.4 + 1.3 * uBassS + 0.4 * uBeatPulse * uLive + 0.7 * uDarkK;
                col += (vec3(1.0, 0.1, 0.05) * (exp(max(-n2 * 1.1, -60.0)) * 0.9 + exp(max(-n2 * 0.1, -60.0)) * 0.3)
                      + vec3(1.0, 0.7, 0.5) * exp(max(-n2 * 5.0, -60.0)) * 0.5) * glow * smoothstep(60.0, 30.0, n2);
            }
        }
        // Glöckchen-Booster: goldene Klangringe vom Geschirr
        if (uBellK > 0.01) {
            float br = length((q - vec2(base.x, hR * 0.4)) * vec2(1.0, 1.3));
            for (int k = 0; k < 2; k++) {
                float ph = fract(t * 2.6 + float(k) * 0.5);
                col += vec3(1.0, 0.82, 0.35) * exp(max(-sq((br - ph * 0.7) / 0.014), -60.0)) * (1.0 - ph) * uBellK * 0.8;
            }
        }
        // Funken beim Einsammeln: acht Sterne fliegen vom Gespann weg (Gold, Rot, Grün, Weiß)
        if (uCollect.x >= 0.0) {
            float age = uCollect.x;
            vec2 c0 = vec2(base.x, hR * 0.46);
            for (int k = 0; k < 8; k++) {
                float a = float(k) * PI / 4.0 + uCollect.y;
                vec2 p = c0 + vec2(cos(a), sin(a) * 0.8 + 0.3 * age) * age * 0.34;
                int m4 = k - 4 * (k / 4);
                vec3 fc = m4 == 0 ? vec3(1.0, 0.8, 0.3) : (m4 == 1 ? vec3(1.0, 0.25, 0.2) : (m4 == 2 ? vec3(0.3, 1.0, 0.4) : vec3(1.0)));
                col += fc * star(q - p, 0.022 * (1.0 - age)) * (1.0 - age / 0.8) * 0.9;
            }
        }
    }
    // ---- Schnee: im Fahrtwind als Streifen aus dem Fluchtpunkt, im Stand rieselnd, im Sturm quer
    {
        float flyW = smoothstep(0.03, 0.22, uSpeed), fallW = 1.0 - smoothstep(0.05, 0.3, uSpeed);
        float fl = 0.0;
        if (flyW > 0.01) {
            float stretch = 0.012 + 0.13 * uSpeed * uSpeed + 0.1 * uBoostK;
            fl += (flyFlakes(wa, wr, 46.0, 1.0, uSnow.x, stretch) * 0.95 + flyFlakes(wa, wr, 78.0, 2.0, uSnow.x * 0.8 + 0.37, stretch) * 0.75) * flyW;
        }
        if (fallW > 0.01) fl += (fallFlakes(q, t, 13.0, 0.07, 1.0) * 0.9 + fallFlakes(q + 2.3, t, 23.0, 0.05, 2.0) * 0.6) * fallW;
        if (storm > 0.01)
            fl += (stormFlakes(q, t, 26.0, 1.5, 1.0, uStorm.y) + stormFlakes(q + 1.7, t, 15.0, 2.3, 2.0, uStorm.y)) * storm;
        col = mix(col, mix(vec3(1.0), vec3(0.3, 0.45, 0.85), uDarkK * 0.8) * (1.0 - 0.12 * uNight), clamp(fl * uSnow.y, 0.0, 1.0));
    }
    // ---- Geschenkeregen (zwei Lagen) und Schneekanone (Flocken und Goldsterne schießen hoch und rieseln)
    if (uRainK > 0.01) {
        vec4 c1 = giftLayer(q, t, 7.0, 0.3, 1.0, 0.32 * uRainK);
        col = mix(col, c1.rgb, c1.a * 0.95);
        vec4 c2 = giftLayer(q + 3.7, t, 4.5, 0.46, 5.0, 0.26 * uRainK);
        col = mix(col, c2.rgb, c2.a);
    }
    if (uCannonT >= 0.0) {
        float age = uCannonT;
        float env = smoothstep(0.0, 0.15, age) * smoothstep(5.0, 3.2, age);
        float rise = 1.7 * age - 0.55 * age * age;                      // Front steigt, dann fällt alles
        for (int L = 0; L < 2; L++) {
            float fl = float(L);
            float cols = 15.0 + 9.0 * fl;
            float gx = q.x * cols;
            float cx = floor(gx);
            float gy = (q.y - rise * (0.75 + 0.5 * hash12(vec2(cx, fl))) + 1.2) * cols + hash12(vec2(cx, 7.0 + fl)) * 5.0;
            vec2 id = vec2(cx, floor(gy));
            float h = hash12(id + fl * 13.0);
            if (h < 0.46 && vUv.y < rise * 0.9 + 0.25) {
                vec2 f = vec2(fract(gx), fract(gy)) - 0.5;
                f.x += sin(t * 4.0 + h * 40.0) * 0.12;
                if (h < 0.09) col += vec3(1.0, 0.82, 0.35) * star(rot(t * 2.0 + h * 60.0) * f, 0.2) * env;       // Goldstern
                else col = mix(col, vec3(0.95, 0.98, 1.0), exp(max(-dot(f, f) / sq(0.1 + 0.3 * h), -60.0)) * env);   // Schneeball
            }
        }
        col += vec3(0.85, 0.93, 1.0) * exp(-age * 7.0) * smoothstep(0.5, 0.0, length(q)) * 0.8;                 // Mündungswolke
    }
    // ---- Lichter wieder an: kurzer goldener Schein; Rumms: roter Rand
    if (uRelight.x >= 0.0) col += vec3(1.0, 0.8, 0.45) * exp(-uRelight.x * 5.0) * 0.3;
    col = mix(col, vec3(1.0, 0.25, 0.3), stumble * 0.35 * smoothstep(0.25, 0.75, length(vUv - 0.5)));
    // ---- Stillstand: etwas ruhiger; Rand leicht abgedunkelt
    col *= 0.88 + 0.12 * uRiding;
    col *= 1.0 - 0.2 * pow(length(vUv - 0.5) * 1.25, 2.5);
    fragColor = vec4(col, 1.0);
}
