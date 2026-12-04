#version 140
// Regenbogenrutsche: die Bahn ist NICHT im Bild, sie wird hier gerechnet (Pseudo-3D wie ein Arcade-Rennspiel).
// Welt: Kamera 1 Einheit über der Bahn, Tiefe z voraus. Bahnmitte in der Tiefe z: X(z) = uCurve.x z² + uCurve.y z³
// (Kurve jetzt und voraus), Höhe Y(z) = uHill z² (bergauf > 0, Kuppe < 0). Bildpunkt (Höheneinheiten, x mittig):
// x = (X(z) + lat - uCamX) / z, y = H + uHill z - 1 / z. Daraus je Pixel geschlossen z und die Querlage lat.
// Bahn: sieben Farbstreifen (rücken je Beat: uStripe), Querbänder und Marken laufen mit uDist, Glitzerkante,
// Wolkenpolster unter dem Rand, Beat-Welle läuft die Bahn entlang (uBeatAge), Graustück des Farbdiebs (uGrey).
// Hintergrund: Platte des Wolkenreichs (uSceneTex, schwenkt mit uPan, hebt/senkt sich mit uHill), Wolkenboden darunter.
// Sprites auf der Bahn uSpr[i] = (Art*100 + Zelle, lat, z, Seed), von fern nach nah sortiert: Art 0 Verkehr, 1 Bahnrand,
// 2 Schätze/Hindernisse, 3 Farbdieb, 4 Crew-Fan am Bahnrand, 5 Crew auf dem Hüpf-Einhorn (beide uCrewTex: 4 Spalten x
// uCrewRows Reihen à 256x384, Fußpunkt unten). Flieger uFly[i] = (Zelle, x, y, Fortschritt). Donut-Tor uDonutZ. Die ganze Welt
// dreht um den Horizontpunkt (uRoll: Schräglage, Looping, Welt steht kopf); das Einhorn (uRiderTex, uRider = Zelle,
// Größe) bleibt unten in der Mitte. Darüber: Wolkentor (uGateT), Bonbonregen (uCandyK), Konfetti (uConfT),
// Booster-Strahlen (uBoostK), Einsammel-Funken (uCollect), Stolpern (uStumbleT).
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uRiderTex, uTrafficTex, uSideTex, uItemsTex, uFlyTex, uDonutTex, uBitsTex, uThiefTex;
uniform vec2 uSceneSize, uRiderSize, uTrafficSize, uSideSize, uItemsSize, uFlySize, uDonutSize, uBitsSize, uThiefSize;
uniform float uSeed, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uBeatAge, uStripe, uHue;
uniform float uSpeed, uDist, uGallop, uRiding, uHill, uPan, uCamX, uLaneVel, uRoll, uHorizon, uPlateH, uNight;
uniform vec2 uCurve, uRider, uCollect, uGrey;
uniform vec3 uHaze;
uniform float uStumbleT, uBoostK, uCandyK, uStarsK, uConfT, uDonutZ, uDonutFlash, uGreyK, uGateT, uGateLen;
uniform sampler2D uCrewTex;
uniform vec2 uCrewSize;
uniform float uCrewRows;
uniform vec4 uSpr[20];
uniform vec4 uFly[4];
const float PI = 3.14159265;
const float ROAD_W = 1.35;            // halbe Bahnbreite (wie im Controller)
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
vec3 hsv(float h, float s, float v) { vec3 k = clamp(abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, 0.0, 1.0); return v * mix(vec3(1.0), k, s); }
vec3 hueShift(vec3 c, float a) { const vec3 k = vec3(0.57735); float cs = cos(a), sn = sin(a); return c * cs + cross(k, c) * sn + k * dot(k, c) * (1.0 - cs); }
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
// Platte des Wolkenreichs: waagerecht gespiegelt fortgesetzt (schwenkt endlos), senkrecht geklemmt
vec3 plate(vec2 uv) {
    float u = abs(mod(uv.x, 2.0) - 1.0);
    u = 1.0 - u;
    vec2 p = vec2(u, clamp(uv.y, 0.0, 1.0)) * uSceneSize;
    return bilin(uSceneTex, p, uSceneSize, vec2(0.0), uSceneSize - 1.0).rgb;
}
float curveX(float z) { return uCurve.x * z * z + uCurve.y * z * z * z; }
// Stern mit vier Strahlen (Glitzer)
float star(vec2 d, float r) {
    float l = length(d);
    float core = exp(max(-sq(l / r) * 3.0, -60.0));
    float rays = exp(max(-abs(d.x) / (r * 0.12), -60.0)) * exp(max(-abs(d.y) / (r * 1.6), -60.0))
               + exp(max(-abs(d.y) / (r * 0.12), -60.0)) * exp(max(-abs(d.x) / (r * 1.6), -60.0));
    return core + rays * 0.8;
}
// Fallende Bonbons: Raster in Spalten, jede Spalte eigenes Falltempo, je Feld ein Bonbon aus candy_bits (8x2 à 128)
vec4 candyLayer(vec2 q, float t, float cols, float speed, float seed, float amount) {
    float gx = q.x * cols;
    float col = floor(gx);
    float gy = (q.y + t * speed * (0.7 + 0.6 * hash12(vec2(col, seed)))) * cols + hash12(vec2(col, seed + 3.0)) * 7.0;
    vec2 id = vec2(col, floor(gy));
    float h = hash12(id + seed);
    if (h > amount) return vec4(0.0);
    vec2 f = vec2(fract(gx), fract(gy)) - 0.5;
    f -= (vec2(hash12(id + 7.1), hash12(id + 9.3)) - 0.5) * 0.35;
    vec2 d = rot(t * (h - 0.5 * amount) * 6.0 + h * 40.0) * f / 0.26;
    return cell(uBitsTex, uBitsSize, floor(hash12(id + 2.2) * 16.0), 8.0, 2.0, vec2(128.0), d);
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    vec2 q = vec2((vUv.x - 0.5) * aspect, vUv.y);                     // Höheneinheiten, x mittig
    float H = uHorizon;
    float stumble = uStumbleT >= 0.0 ? exp(-uStumbleT * 3.0) : 0.0;
    float hop = uBeatPulse * uBeatPulse * uLive * uRiding;
    // ---- Welt: dreht um den Horizontpunkt (Schräglage, Looping, kopfüber), Booster zieht das Bild auseinander,
    // Hufschlag (Bass) und Galopp wippen, Stolpern rüttelt
    vec2 w = q - vec2(0.0, H);
    w = rot(uRoll + 0.05 * stumble * sin(uStumbleT * 30.0)) * w;
    w *= 1.0 - 0.1 * uBoostK;
    w.y += 0.006 * sin(uGallop * 2.0) * uSpeed + 0.012 * hop + 0.004 * uBassS * sin(t * 31.0) * uRiding
         + 0.02 * stumble * sin(uStumbleT * 45.0);
    float dy = w.y;                                                    // Höhe über dem Horizont
    // ---- Hintergrund: Platte schwenkt mit der Kurve, hebt/senkt sich gegen die Kuppe
    float pz = 1.14;
    vec2 puv = vec2(0.5 + w.x / (aspect * pz) + uPan * 0.6, uPlateH + (dy + uHill * 9.0) / pz);
    vec3 col = plate(puv);
    if (uSceneSize.x < 8.0) col = mix(uHaze, vec3(0.5, 0.72, 1.0), smoothstep(-0.15, 0.5, dy));   // Platte fehlt: Himmelsverlauf
    // Wolkenboden tief unter der Bahn: Schleier ziehen mit der Strecke vorbei (Tempogefühl neben der Bahn)
    if (dy < -0.01) {
        float z2 = 5.0 / -dy;
        float lat2 = w.x * z2 - curveX(min(z2, 40.0)) * 0.25 + uCamX;
        float cl = fbm(vec2(lat2 * 0.1, (uDist + z2) * 0.1));
        float wisps = smoothstep(0.48, 0.78, cl) * smoothstep(0.0, 0.12, -dy) * smoothstep(90.0, 30.0, z2);
        col = mix(col, mix(vec3(1.0), uHaze, 0.35) * (1.0 - 0.45 * uNight), wisps * 0.42);
    }
    // Himmel: Glitzern mit den Höhen (nachts mehr), Sternschnuppen beim Ereignis
    if (dy > 0.02) {
        vec2 sg = w * 30.0;
        vec2 sp = floor(sg);
        float tw = step(0.93 - 0.05 * uNight, hash12(sp + 3.0)) * (0.5 + 0.5 * sin(t * (3.0 + 6.0 * hash12(sp)) + hash12(sp + 9.0) * 6.28));
        vec2 sd = fract(sg) - 0.5 - (vec2(hash12(sp + 1.3), hash12(sp + 4.1)) - 0.5) * 0.6;
        col += vec3(1.0, 0.97, 0.85) * star(sd, 0.11) * tw * (0.12 + 0.5 * uNight + 0.9 * uHighS) * smoothstep(0.02, 0.2, dy);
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
                col += (vec3(1.0, 0.95, 0.7) * streak * 0.9 + vec3(1.0) * head * 1.5) * uStarsK * sin(fr * PI);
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
    // ---- Die Bahn: z und Querlage aus dem Bildpunkt (geschlossen gelöst, Kuppe versteckt die Bahn dahinter)
    float D = dy * dy + 4.0 * uHill;
    float z = -1.0;
    if (D >= 0.0) {
        float den = sqrt(D) - dy;
        if (den > 0.0005) z = 2.0 / den;
    }
    float roadA = 0.0;
    if (z > 0.0 && z < Z_MAX) {
        float lat = w.x * z - curveX(z) + uCamX;
        float al = abs(lat);
        float px = z / iResolution.y;                                  // Breite eines Pixels in der Tiefe z
        float far = smoothstep(Z_MAX * 0.45, Z_MAX, z);
        float s = uDist + z;
        if (al < ROAD_W + 1.0) {
            // Wolkenpolster unter dem Rand
            float puff = (1.0 - smoothstep(ROAD_W, ROAD_W + 1.0, al)) * smoothstep(0.3, 0.7, fbm(vec2(lat * 1.4, s * 0.4)) + 0.25 * (1.0 - (al - ROAD_W)));
            vec3 pc = mix(vec3(1.0), uHaze, 0.3) * (0.92 - 0.35 * uNight + 0.08 * sin(s * 0.8));
            if (al > ROAD_W) col = mix(col, pc, puff * 0.9 * (1.0 - far));
        }
        if (al < ROAD_W + 2.0 * px) {
            roadA = smoothstep(ROAD_W + px, ROAD_W - px, al) * (1.0 - far * far);
            float fl = (lat / ROAD_W * 0.5 + 0.5) * 7.0;
            float idx = clamp(floor(fl), 0.0, 6.0);
            vec3 rc = hsv((idx + uStripe) / 7.0, 0.72, 1.0);
            // Querbänder (hell/dunkel alle 4 Einheiten) und weiße Marken zwischen den Streifen: daran sieht man das Tempo
            float band = smoothstep(0.0, 0.08, abs(fract(s / 4.0) - 0.5) - 0.25 + 0.04);
            rc *= mix(0.84, 1.0, band);
            float ff = fract(fl);
            float seam = smoothstep(0.07 + 6.0 * px, 0.03, min(ff, 1.0 - ff));
            float dash = step(fract(s / 2.0 + 0.25 * idx), 0.5);
            rc = mix(rc, vec3(1.0), seam * (0.25 + 0.55 * dash));
            // Glanz zur Mitte und in die Ferne, Glitzer mit den Höhen
            rc += vec3(1.0) * sq(max(0.0, 1.0 - al / ROAD_W)) * smoothstep(3.0, 28.0, z) * 0.22;
            vec2 gg = vec2(lat * 5.0, s * 2.5);
            vec2 gc = floor(gg);
            float gl = step(0.8 - 0.15 * uHighS, hash12(gc)) * (0.5 + 0.5 * sin(t * 9.0 + hash12(gc + 5.0) * 6.28));
            vec2 gd = fract(gg) - 0.5 - (vec2(hash12(gc + 2.7), hash12(gc + 6.3)) - 0.5) * 0.6;
            rc += vec3(1.0, 1.0, 0.9) * star(gd, 0.13) * gl * (0.3 + 0.9 * uHighS) * smoothstep(34.0, 3.0, z);
            // Beat-Welle läuft die Bahn entlang nach vorn
            float wz = 2.0 + uBeatAge * 46.0;
            rc += vec3(1.0, 0.95, 0.9) * exp(max(-sq((z - wz) / (1.2 + 0.08 * wz)), -60.0)) * 0.28 * uLive * max(0.0, 1.0 - uBeatAge * 1.4);
            // Glitzerkante: goldene und weiße Blöcke im Wechsel
            float rim = smoothstep(ROAD_W - 0.13, ROAD_W - 0.11, al);
            vec3 rimc = mix(vec3(1.0, 0.82, 0.3), vec3(1.0), step(0.5, fract(s / 2.0))) * (0.95 + 0.4 * uBassS);
            rimc += vec3(1.0) * step(0.9, hash12(floor(vec2(sign(lat) * 3.0, s * 6.0)))) * (0.4 + uHighS);
            rc = mix(rc, rimc, rim);
            // Nacht: die Bahn leuchtet selbst
            rc *= 1.0 + 0.12 * uNight;
            // Farbdieb: ein Stück Bahn ist grau und stumpf
            if (uGrey.y > 0.0) {
                float gk = smoothstep(uGrey.x - 2.0, uGrey.x + 1.0, z) * smoothstep(uGrey.y + 2.0, uGrey.y - 1.0, z);
                float flick = 0.9 + 0.1 * sin(t * 13.0 + s);
                rc = mix(rc, vec3(luma(rc)) * vec3(0.62, 0.63, 0.66) * flick, gk * 0.95);
            }
            rc = mix(rc, mix(uHaze, vec3(1.0), 0.3), far * 0.75);
            col = mix(col, rc, roadA);
        }
    }
    // ---- Sprites auf und an der Bahn (von fern nach nah). Kuppe (uHill < 0): ab crestZ fällt die Bahn weg
    float crestZ = uHill < -0.00001 ? 1.0 / sqrt(-uHill) : 1000.0;
    float crestY = uHill < -0.00001 ? -2.0 * sqrt(-uHill) : -10.0;
    for (int i = 0; i < 20; i++) {
        vec4 sp = uSpr[i];
        float sz = sp.z;
        if (sz <= 0.0) continue;
        float kind = floor(sp.x / 100.0 + 0.001), ci = sp.x - kind * 100.0;
        float hgt = kind < 0.5 ? 1.25 : (kind < 1.5 ? 2.7 + 0.9 * sp.w : (kind < 2.5 ? 0.62 : (kind < 3.5 ? 3.0 : (kind < 4.5 ? 1.95 : 1.6))));   // Höhe in Welteinheiten
        float asp = kind > 2.5 ? 256.0 / 384.0 : 1.0;
        float lift = 0.0;
        bool treasure = kind > 1.5 && kind < 2.5 && ci < 8.0;
        if (treasure) lift = 0.38 + 0.1 * sin(t * 3.0 + sp.w * 6.28);                                  // Schätze schweben
        if (kind < 0.5) lift = 0.05 * abs(sin(t * 7.0 + sp.w * 6.28));                                 // Verkehr hüpft
        if (kind > 3.5 && kind < 4.5) lift = 0.16 * uBeatPulse * (0.6 + 0.4 * sp.w);                   // Fans springen im Takt
        if (kind > 4.5) lift = 0.22 * abs(sin(t * 5.0 + sp.w * 6.28));                                 // Hüpf-Einhorn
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
        } else if (kind < 3.5) s = cell(uThiefTex, uThiefSize, ci, 4.0, 2.0, vec2(256.0, 384.0), d);
        else {
            if (kind < 4.5) d.x += 0.07 * sin(t * 4.0 + sp.w * 6.28) * (d.y * 0.5 + 0.5);              // Fans wiegen sich (Füße stehen)
            s = cell(uCrewTex, uCrewSize, ci, 4.0, max(1.0, uCrewRows), vec2(256.0, 384.0), d);
        }
        float a = s.a * smoothstep(46.0, 38.0, sz) * smoothstep(0.9, 1.5, sz);
        vec3 sc = s.rgb * (1.0 - 0.25 * uNight * (treasure ? 0.0 : 1.0));
        if (treasure) sc += sc * (0.25 + 0.5 * uBeatPulse);                                            // Schätze glühen im Takt
        if (kind > 1.5 && kind < 2.5 && !treasure) sc += vec3(1.0, 0.3, 0.2) * smoothstep(12.0, 3.0, sz) * (0.5 + 0.5 * sin(t * 16.0)) * 0.3;
        sc = mix(sc, uHaze, 0.5 * smoothstep(20.0, 46.0, sz));
        col = mix(col, sc, a);
        float edge = smoothstep(1.0, 0.55, max(abs(d.x), abs(d.y)));     // Lichthof/Aura laufen zum Hüllrand auf null
        if (treasure) {                                                                                 // Lichthof
            float halo = exp(max(-dot(d, d) * 2.2, -60.0)) * edge * smoothstep(46.0, 30.0, sz);
            col += vec3(1.0, 0.9, 0.5) * halo * (0.12 + 0.25 * uBeatPulse) * (1.0 - s.a);
        }
        if (kind > 2.5 && kind < 3.5) {                                                                 // Farbdieb: graue Aura
            float aura = exp(max(-dot(d, d) * 1.2, -60.0)) * edge;
            col = mix(col, vec3(luma(col)) * 0.8, aura * 0.6 * (1.0 - s.a));
        }
    }
    // ---- Donut-Tor: steht mitten auf der Bahn, das Loch wird größer als das Bild
    if (uDonutZ > 0.0) {
        float dz = uDonutZ;
        vec2 c = vec2((curveX(dz) - uCamX * 0.4) / dz, uHill * dz + 0.6 / dz);
        float r = 4.2 / dz;
        vec2 d = (w - c) / r;
        vec4 s = cell(uDonutTex, uDonutSize, 0.0, 1.0, 1.0, uDonutSize, d);
        s.rgb = mix(s.rgb, uHaze, 0.5 * smoothstep(20.0, 46.0, dz)) * (1.0 + 0.2 * uBeatPulse);
        col = mix(col, s.rgb, s.a * smoothstep(46.0, 36.0, dz) * smoothstep(0.25, 0.9, dz));
    }
    if (uDonutFlash >= 0.0) {                                           // hindurch: Streuselring fliegt nach außen
        float r = length(w), a = atan(w.y, w.x);
        float ring = exp(max(-sq((r - 0.25 - uDonutFlash * 1.1) / 0.09), -60.0));
        float seg = step(0.55, fract(a * 9.0 / PI + hash12(vec2(floor(a * 9.0 / PI), 1.0))));
        col += hsv(a / (2.0 * PI) + uDonutFlash, 0.7, 1.0) * ring * seg * (1.0 - uDonutFlash / 1.5) * 1.2;
        col += vec3(1.0, 0.8, 0.9) * exp(-uDonutFlash * 6.0) * 0.5;
    }
    // ---- Booster: Regenbogenstrahlen aus dem Fluchtpunkt
    if (uBoostK > 0.01) {
        float a = atan(w.y, w.x), r = length(w);
        float seg = floor(a * 28.0 / PI);
        float ray = step(0.55, hash12(vec2(seg, floor(t * 14.0 + hash12(vec2(seg, 3.0)) * 5.0))));
        ray *= smoothstep(0.12, 0.55, r) * smoothstep(0.0, 0.25, abs(fract(a * 28.0 / PI) - 0.5) * 2.0 + 0.2);
        col += hsv(seg / 14.0 + t * 0.3, 0.6, 1.0) * ray * uBoostK * 0.38;
        col = mix(col, col * 1.12 + vec3(0.04, 0.02, 0.06), uBoostK * smoothstep(0.2, 0.9, r));
    }
    // ---- Wolkentor: die Bahn taucht in eine Wolke (vom Fluchtpunkt her), in der Mitte ist alles Wolke, dann reißt es auf
    if (uGateT >= 0.0) {
        float k = uGateT / uGateLen;
        float r = length(w * vec2(0.8, 1.25));
        float a = atan(w.y, w.x);
        float n = fbm(vec2(a * 2.2 + uSeed, r * 3.0 - t * 2.4)) ;
        float m;
        if (k < 0.5) m = smoothstep(-0.12, 0.12, smoothstep(0.0, 0.44, k) * 1.9 + n * 0.5 - 0.25 - r);          // wächst von innen
        else m = smoothstep(-0.12, 0.12, r + n * 0.5 - 0.25 - smoothstep(0.56, 1.0, k) * 1.9);                  // reißt von innen auf
        float streak = fbm(vec2(a * 7.0, r * 1.5 - t * 6.0 * (0.5 + uSpeed)));
        vec3 cc = mix(vec3(1.0), uHaze, 0.25 + 0.3 * streak) * (0.82 + 0.22 * n) * (1.0 - 0.3 * uNight * step(0.5, k));
        cc += hsv(a / (2.0 * PI) + t * 0.1, 0.5, 1.0) * smoothstep(0.55, 0.9, streak) * 0.18;                  // Regenbogenschimmer
        col = mix(col, cc, m);
    }
    // ---- Das Einhorn von hinten: unten in der Mitte, wippt im Galopp, lehnt sich in den Spurwechsel
    {
        float hR = uRider.y;
        float bob = (0.012 * abs(sin(uGallop)) * (0.4 + uSpeed) + 0.03 * hop) * uRiding - 0.02 * stumble * abs(sin(uStumbleT * 20.0));
        vec2 base = vec2(clamp(uLaneVel, -1.5, 1.5) * 0.02, -0.035 + bob);
        vec2 d = (q - base) / (hR * 0.5);
        d.y -= 1.0;
        vec2 dl = rot(-clamp(uLaneVel, -1.5, 1.5) * 0.07 + 0.02 * sin(uGallop) * uSpeed) * (d + vec2(0.0, 1.0)) - vec2(0.0, 1.0);
        // Mähne weht: Welle, die nach oben stärker wird (der Hals unten bleibt ruhig)
        float up = smoothstep(-1.0, 0.1, dl.y);
        dl.x += sin(dl.y * 7.0 - uGallop * 1.5 - t * 3.0) * 0.012 * up * (0.4 + uSpeed + uBoostK);
        vec4 s = cell(uRiderTex, uRiderSize, uRider.x, 4.0, 1.0, vec2(512.0), dl);
        if (s.a > 0.003) {
            float mx = max(s.r, max(s.g, s.b)), mn = min(s.r, min(s.g, s.b));
            float sat = smoothstep(0.18, 0.45, (mx - mn) / max(mx, 0.05));
            vec3 rc = mix(s.rgb, hueShift(s.rgb, uHue * 2.0 * PI), sat);                 // nur die Mähne wechselt die Farbe
            rc *= (0.92 + 0.18 * uBassS * sat) * (1.0 - 0.3 * uNight * (1.0 - sat));
            rc = mix(rc, vec3(luma(rc)) * 0.75, uGreyK * 0.55);
            rc += vec3(1.0, 0.4, 0.4) * stumble * 0.25;
            col = mix(col, rc, s.a);
        }
        // Funken beim Einsammeln: acht Sterne fliegen vom Kopf weg
        if (uCollect.x >= 0.0) {
            float age = uCollect.x;
            vec2 c0 = vec2(base.x, hR * 0.46);
            for (int k = 0; k < 8; k++) {
                float a = float(k) * PI / 4.0 + uCollect.y;
                vec2 p = c0 + vec2(cos(a), sin(a) * 0.8 + 0.3 * age) * age * 0.34;
                col += hsv(float(k) / 8.0 + uCollect.y * 0.13, 0.55, 1.0) * star(q - p, 0.022 * (1.0 - age)) * (1.0 - age / 0.8) * 0.9;
            }
        }
    }
    // ---- Bonbonregen (zwei Lagen) und Konfettikanone (Rechtecke, schießen hoch und rieseln)
    if (uCandyK > 0.01) {
        vec4 c1 = candyLayer(q, t, 7.0, 0.42, 1.0, 0.32 * uCandyK);
        col = mix(col, c1.rgb, c1.a * 0.95);
        vec4 c2 = candyLayer(q + 3.7, t, 4.5, 0.62, 5.0, 0.26 * uCandyK);
        col = mix(col, c2.rgb, c2.a);
    }
    if (uConfT >= 0.0) {
        float age = uConfT;
        float env = smoothstep(0.0, 0.15, age) * smoothstep(5.0, 3.2, age);
        float rise = 1.7 * age - 0.55 * age * age;                      // Front steigt, dann fällt alles
        for (int L = 0; L < 2; L++) {
            float fl = float(L);
            float cols = 16.0 + 9.0 * fl;
            float gx = q.x * cols;
            float cx = floor(gx);
            float gy = (q.y - rise * (0.75 + 0.5 * hash12(vec2(cx, fl))) + 1.2) * cols + hash12(vec2(cx, 7.0 + fl)) * 5.0;
            vec2 id = vec2(cx, floor(gy));
            float h = hash12(id + fl * 13.0);
            if (h < 0.42 && vUv.y < rise * 0.9 + 0.25) {
                vec2 f = vec2(fract(gx), fract(gy)) - 0.5;
                f.x += sin(t * 5.0 + h * 40.0) * 0.12;
                vec2 d = rot(t * (4.0 + 8.0 * h) + h * 30.0) * f;
                float flat_ = 0.25 + 0.75 * abs(cos(t * (5.0 + 7.0 * h) + h * 9.0));     // Blättchen dreht sich
                float m = step(abs(d.x), 0.22) * step(abs(d.y), 0.11 * flat_);
                col = mix(col, hsv(h * 2.4 + fl * 0.3, 0.75, 1.0), m * env);
            }
        }
        col += vec3(1.0, 0.9, 0.7) * exp(-age * 7.0) * smoothstep(0.5, 0.0, length(q - vec2(0.0, 0.0))) * 0.8;   // Mündungsblitz
    }
    // ---- Stolpern: roter Rand
    col = mix(col, vec3(1.0, 0.25, 0.3), stumble * 0.35 * smoothstep(0.25, 0.75, length(vUv - 0.5)));
    // ---- Stillstand: etwas ruhiger; Rand leicht abgedunkelt
    col *= 0.88 + 0.12 * uRiding;
    col *= 1.0 - 0.18 * pow(length(vUv - 0.5) * 1.25, 2.5);
    fragColor = vec4(col, 1.0);
}
