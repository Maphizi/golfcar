#version 140
// Der Weihnachtsmann: Werkstatt-Wohnzimmer (uSceneTex) mit EINEM Weihnachtsmann in 32 Gesten (uHeadTex 8x4 à 256x288,
// Kopf und Schultern, gleiche Lage in jeder Zelle) bei uFrame (x, y, Breite); Geste uHeadA -> uHeadB mit uHeadMix,
// Hüpfer uHeadPop. Feste Figur: er sitzt im Sessel, die Schultern laufen unten weich aus, ein Schatten setzt ihn hinein.
// Alles in Kopf-Einheiten (d = -1..1 über die Zelle): Nase uNose glüht mit der Energie, Brille uGlasses (x, y, halber
// Glasabstand, Glasradius) blitzt mit den Höhen, Bommel uPompom (x, y, Radius) schwingt nach jedem Beat, der Bart
// unter uMouth wackelt beim Lachen. Mütze/Verkleidung uMaskTex (8x2 à 256) fällt von oben (uMaskP = Index, Einblendung,
// Alter; uMaskFit = dx, dy, Größe), statt dessen auch ein Gesicht der Crew aus uCrewTex als Oval zwischen Mützenrand
// und Bart (uCrewP/uCrewQ/uCrewFit); uFaceOff = Gesicht verdeckt. Wackeln/Nicken uWobble (Mütze, Beat-Nicken, Puls).
// Raum: Girlande aus Tannengrün mit Lichterkette (uGarland = y, Durchhang, zeichnen) als Lauflicht Rot/Grün/Gold/Blau
// (uStep, uStepPhase), daran acht Christbaumkugeln aus Glas an Fäden (uBaubles = x erste, x letzte, Fadenlänge,
// Radius; uBaubleGap = freie Mitte) = Spektrum (uBands0/1: Größe, Pendeln), zerspringen in Scherben und wachsen nach
// (uPopT). Vier Kerzen (uCandleA/B = x, y je zwei; uCandleWax = Kerze zeichnen) geben warmes Licht, Kaminglimmen
// uFire (x, y, Reichweite) bleibt auch im Schlaf (uAwake: Raum dunkel, Kerzen aus). Feiner Schnee rieselt.
// Einlagen: HO HO HO uHohoT (goldene HO hüpfen aus dem Mund, Glöckchen, Bild wackelt mit dem Bass), Küsschen uKissT
// (goldene Sterne und Herzen), das goldene Buch uBook (Alter, Dauer, Urteil +1 grün / -1 rot) bei uBookFit (x, y,
// halbe Breite), zu viele Plätzchen: uCookie (x, y, Zelle, Größe) fliegt in den Mund, uQueasy = grüne Backen, dann
// Lametta-Schwall in Gold, Rot und Grün als Bogen aus dem Mund solange uBurpT >= 0 (Seite uBurpDir) mit Teilchen
// uGarb0..15 (x, y, Zelle aus uGarbTex 8x2 à 128, Drehung; Hüllrechteck uGarbBox). Lametta- und Sternenregen uBurstT.
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uSceneTex, uHeadTex, uMaskTex, uGarbTex, uCrewTex;
uniform vec2 uSceneSize, uHeadSize, uMaskSize, uGarbSize, uCrewSize, uMouth, uNose;
uniform vec3 uFrame, uMaskFit, uWobble, uCrewFit, uGarland, uFire, uPompom, uBook, uBookFit;
uniform vec4 uMaskP, uBaubles, uBands0, uBands1, uGarbBox, uCrewP, uCrewQ, uGlasses, uCandleA, uCandleB, uCookie;
uniform vec4 uGarb0, uGarb1, uGarb2, uGarb3, uGarb4, uGarb5, uGarb6, uGarb7, uGarb8, uGarb9, uGarb10, uGarb11, uGarb12, uGarb13, uGarb14, uGarb15;
uniform float uSeed, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uStep, uStepPhase, uFlash, uBurstT, uPopT, uAwake;
uniform float uHeadA, uHeadB, uHeadMix, uHeadPop, uHohoT, uKissT, uFast, uZoom, uBurpT, uBurpDir, uNGarb;
uniform float uBaubleGap, uCandleWax, uQueasy, uFaceOff;
const float PI = 3.14159265;
const vec2 HCELL = vec2(256.0, 288.0);   // Gesten-Zelle
const float HOHO_LEN = 6.0;              // wie HOHO_SECONDS im Controller
const float BURST_LEN = 5.0;             // wie BURST_SECONDS
const vec3 GOLD = vec3(1.0, 0.8, 0.28);
const vec3 XRED = vec3(0.93, 0.12, 0.1);
const vec3 XGREEN = vec3(0.12, 0.66, 0.26);

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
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
float segDist(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)); }
// Die vier Farben der Lichterkette und der Kugeln: Rot, Grün, Gold, Blau
vec3 xmas4(float i) {
    float m = mod(i, 4.0);
    return m < 0.5 ? vec3(1.0, 0.14, 0.1) : (m < 1.5 ? vec3(0.16, 0.85, 0.3) : (m < 2.5 ? vec3(1.0, 0.76, 0.2) : vec3(0.22, 0.5, 1.0)));
}
// Lametta: Gold, Rot, Grün
vec3 lam3(float i) { float m = mod(i, 3.0); return m < 0.5 ? GOLD : (m < 1.5 ? XRED : XGREEN); }
// Herz: q um die Mitte, etwa -1..1; > 0 innen
float heart(vec2 q) {
    q.y += 0.25;
    float a = atan(q.x, q.y) / PI, r = length(q), h = abs(a);
    float d = (13.0 * h - 22.0 * h * h + 10.0 * h * h * h) / (6.0 - 5.0 * h);
    return smoothstep(-0.06, 0.06, d - r);
}
// Fünfzackiger Stern: q etwa -1..1, Spitze oben; grow > 0 bläht ihn auf (für den Rand)
float star5(vec2 q, float grow) {
    float a = atan(q.x, q.y), r = length(q);
    float seg = 2.0 * PI / 5.0;
    float aa = abs(mod(a + seg * 0.5, seg) - seg * 0.5);                // auf einen halben Zacken gefaltet
    vec2 p = r * vec2(cos(aa), sin(aa));
    float dd = dot(p - vec2(1.0, 0.0), vec2(0.3503, 0.9366)) - grow;    // Kante Spitze (1, 0) -> Kehle (Radius 0.42)
    return smoothstep(0.05, -0.05, dd);
}
// Die Buchstaben HO: q etwa -1..1 über beide Buchstaben; liefert den Abstand zur Strichmitte
float glyphHO(vec2 q) {
    float h = min(min(segDist(q, vec2(-0.86, -0.6), vec2(-0.86, 0.6)), segDist(q, vec2(-0.24, -0.6), vec2(-0.24, 0.6))),
                  segDist(q, vec2(-0.86, 0.0), vec2(-0.24, 0.0)));
    vec2 oq = (q - vec2(0.5, 0.0)) / vec2(0.36, 0.6);
    float o = abs(length(oq) - 1.0) * 0.42;
    return min(h, o);
}
// Glöckchen: q etwa -1..1, Öse oben, Klöppel unten
float bell(vec2 q) {
    float wdt = 0.26 + 0.42 * smoothstep(0.7, -0.45, q.y) + 0.2 * smoothstep(-0.25, -0.5, q.y);
    float body = smoothstep(wdt, wdt - 0.08, abs(q.x)) * step(-0.5, q.y) * smoothstep(0.78, 0.66, q.y);
    float clap = smoothstep(0.17, 0.11, length(q - vec2(0.0, -0.62)));
    float loop_ = smoothstep(0.06, 0.02, abs(length(q - vec2(0.0, 0.82)) - 0.1));
    return max(body, max(clap, loop_));
}
// Feiner Schnee: eine Lage; g = Lage im Bild (Höhen-Einheiten), sc = Zellen je Bildhöhe, sp = Fallgeschwindigkeit
float snowLayer(vec2 g, float sc, float sp, float seed, float t) {
    g = g * sc + vec2(0.4 * sin(t * 0.31 + g.y * 2.6 + seed), t * sp);
    vec2 c = floor(g);
    float h = hash12(c + seed);
    if (h > 0.17) return 0.0;
    vec2 o = vec2(hash12(c + seed + 3.1), hash12(c + seed + 7.7)) * 0.6 + 0.2;
    return smoothstep(0.1 + 0.4 * h, 0.0, length(fract(g) - o));
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    vec2 fr = uFrame.xy;
    float night = 1.0 - uAwake;                                         // Schlaf: Raum dunkel
    float hoho = uHohoT >= 0.0 ? min(1.0, uHohoT * 3.0) * smoothstep(HOHO_LEN, HOHO_LEN - 0.9, uHohoT) : 0.0;
    float lach = hoho * abs(sin(t * 15.7));                             // Lachstöße, 5 je Sekunde wie der Lach-Zyklus
    vec2 uv = mix(vUv, fr + vec2(0.0, 0.03) + (vUv - fr - vec2(0.0, 0.03)) / 1.9, uZoom);
    uv += vec2(0.0012 * sin(t * 0.27), 0.0008 * cos(t * 0.19));
    uv += vec2(sin(t * 41.0), cos(t * 33.0)) * 0.003 * hoho * (0.35 + uBassS);   // HO HO HO: das Bild wackelt mit dem Bass
    vec2 pa = uv * vec2(aspect, 1.0);                                   // Bildpunkt in Höhen-Einheiten
    vec3 plate = scene(uv);
    vec3 col = plate * mix(vec3(1.0), vec3(0.15, 0.16, 0.3), night * 0.9);
    // ---- Kaminglimmen links: bleibt auch im Schlaf, pulst mit dem Bass, holt nachts das Zimmer um sich aus dem Dunkel
    float fireG = 0.0;
    float flick = 0.78 + 0.13 * sin(t * 7.3 + uSeed) + 0.09 * sin(t * 13.1 + 1.7);
    if (uFire.z > 0.0) {
        float fdist = length((uv - uFire.xy) * vec2(aspect, 0.8));
        if (fdist < uFire.z) {
            fireG = sq(1.0 - fdist / uFire.z);
            col += vec3(1.0, 0.4, 0.1) * fireG * flick * (0.2 + 0.2 * uBassS * live + 0.1 * night);
            col += plate * vec3(1.0, 0.5, 0.22) * fireG * flick * night * 0.85;
            col += vec3(1.0, 0.72, 0.3) * sq(sq(fireG)) * flick * 0.3;
        }
    }
    // ---- Girlande aus Tannengrün mit Lichterkette: fünf Bögen à sechs Birnen, Lauflicht je Beat eine Farbe weiter
    float gy = uGarland.x, gsag = uGarland.y;
    if (uGarland.z > 0.5 && abs(uv.y - gy + gsag * 0.5 + 0.02) < gsag * 0.5 + 0.075) {
        float gx = uv.x * 5.0;
        float gu = fract(gx);
        float wy = gy - gsag * 4.0 * gu * (1.0 - gu);
        float nd = noise(vec2(uv.x * 260.0, uv.y * 120.0));
        float fir = smoothstep(0.011 + 0.009 * nd, 0.004 + 0.006 * nd, abs(uv.y - wy));
        vec3 firC = mix(vec3(0.03, 0.17, 0.08), vec3(0.12, 0.42, 0.18), nd) * (1.0 - 0.75 * night);
        col = mix(col, firC, fir * 0.95);
        float gi0 = floor(uv.x * 30.0);
        for (int n = -1; n <= 1; n++) {                                                   // die Birne der Zelle und ihre Nachbarn (Lichthof)
            float gi = gi0 + float(n);
            float bu = (mod(gi, 6.0) + 0.5) / 6.0;
            vec2 bp = vec2((gi + 0.5) / 30.0, gy - gsag * 4.0 * bu * (1.0 - bu) - 0.016);
            float bd = length((uv - bp) * vec2(aspect, 1.3 - 0.3 * step(uv.y, bp.y)));   // Birne: unten etwas länger
            float on = (mod(gi + uStep, 4.0) < 1.0 ? 1.0 - 0.45 * uStepPhase : 0.0);
            float lvl = (0.22 + 0.78 * on + 0.5 * uFlash + 0.2 * uBassS) * (0.3 + 0.7 * live) * (1.0 - 0.75 * night);
            vec3 bc = xmas4(gi);
            if (n == 0) {
                vec3 bulb = bc * (0.35 + 0.9 * lvl) + vec3(0.6) * smoothstep(0.005, 0.0, length((uv - bp - vec2(-0.002, 0.003)) * vec2(aspect, 1.0)));
                col = mix(col, bulb, smoothstep(0.0105, 0.0085, bd));
            }
            col += bc * sq(max(0.0, 1.0 - bd / 0.055)) * lvl * 0.55;
        }
    }
    // ---- Acht Christbaumkugeln = Spektrum: hängen an Fäden von der Girlande, Größe und Pendeln mit dem Band,
    //      zerspringen beim Drop in Scherben (uPopT) und wachsen nach
    if (uv.y > gy - gsag - uBaubles.z * 1.35 - uBaubles.w * 3.6 - 0.04 && abs(uv.x - 0.5) > uBaubleGap * 0.5 - 0.12) {
        for (int i = 0; i < 8; i++) {
            float fi = float(i);
            float bx = i < 4 ? mix(uBaubles.x, 0.5 - uBaubleGap * 0.5, fi / 3.0) : mix(0.5 + uBaubleGap * 0.5, uBaubles.y, (fi - 4.0) / 3.0);
            if (abs(uv.x - bx) * aspect > 0.32) continue;
            float band = bandAt(i);
            float grow = 1.0, popK = 0.0, ti = -1.0;
            if (uPopT >= 0.0) {
                ti = uPopT - 0.07 * fi;
                if (ti >= 0.0) { grow = smoothstep(1.1, 2.9, ti); popK = 1.0; }
            }
            float gu = fract(bx * 5.0);
            vec2 hang = vec2(bx * aspect, gy - gsag * 4.0 * gu * (1.0 - gu) - 0.006);
            float L = uBaubles.z * (0.5 + 0.45 * hash12(vec2(fi, 5.0)) + 0.35 * abs(fi - 3.5) / 3.5);   // außen länger
            float kick = (mod(fi + uStep, 2.0) < 1.0 ? 1.0 : -1.0) * uBeatPulse * sin(uStepPhase * 9.0) * 0.1;
            float th = sin(t * (1.5 + 0.13 * fi) + fi * 1.9 + uSeed) * (0.04 + 0.2 * band) + kick;
            vec2 up = vec2(-sin(th), cos(th)), rt = vec2(cos(th), sin(th));
            float R = uBaubles.w * (0.7 + 0.95 * band) * (0.2 + 0.8 * grow);
            vec2 c = hang - up * (L + R);
            vec3 bc = xmas4(fi + floor(fi / 4.0));                                         // Rot Grün Gold Blau | Grün Gold Blau Rot
            vec2 q = pa - c;
            float thr = segDist(pa, hang, c + up * R);                                     // Faden
            col = mix(col, vec3(0.95, 0.9, 0.75) * (1.0 - 0.7 * night), smoothstep(0.0022, 0.0008, thr) * 0.7);
            float ql = length(q);
            if (ql < R * 1.6 && grow > 0.02) {
                vec2 e = vec2(dot(q, rt), dot(q, up)) / R;
                float r = length(e);
                vec2 kq = e - vec2(0.0, 1.06);                                             // goldene Kappe mit Öse
                float cap = step(abs(kq.x), 0.22) * step(abs(kq.y), 0.14);
                float eye = smoothstep(0.05, 0.02, abs(length(e - vec2(0.0, 1.3)) - 0.1));
                col = mix(col, GOLD * (0.55 + 0.45 * smoothstep(0.22, -0.1, kq.x)) * (1.0 - 0.7 * night), max(cap, eye));
                if (r < 1.0) {
                    float z = sqrt(1.0 - r * r);
                    vec3 sh = bc * (0.28 + 0.72 * z);                                      // Glas: zur Kante dunkler
                    sh += bc * 0.55 * smoothstep(0.72, 1.0, r);                            // ... und am Rand wieder hell
                    float lon = asin(clamp(e.x, -1.0, 1.0));
                    float zz = abs(fract(lon * 1.9 + fi * 0.37) - 0.5) * 0.36 - 0.09;      // Zickzack-Zierband um den Bauch
                    float deco = smoothstep(0.05, 0.025, abs(e.y + 0.08 - zz - 0.12 * (1.0 - z)));
                    sh = mix(sh, mix(GOLD, vec3(1.0), 0.35 * step(1.5, mod(fi, 4.0)) * step(mod(fi, 4.0), 2.5)) * (0.45 + 0.55 * z), deco * 0.85);
                    sh *= 1.0 - 0.72 * night;
                    vec2 wq = (e - vec2(-0.36, 0.38)) / vec2(0.2, 0.25);                   // Spiegelung: das Fenster (vier Scheiben)
                    wq.x += 0.3 * wq.y * wq.y;
                    float win = step(abs(wq.x), 1.0) * step(abs(wq.y), 1.0) * step(0.14, abs(wq.x)) * step(0.11, abs(wq.y));
                    sh += vec3(0.85, 0.93, 1.0) * win * (0.7 - 0.45 * night);
                    sh += vec3(1.0, 0.5, 0.14) * smoothstep(0.15, -0.85, e.y) * smoothstep(1.0, 0.45, r) * (0.3 + 0.15 * flick);   // Kaminglut unten
                    sh += vec3(1.0) * smoothstep(0.15, 0.0, length(e - vec2(0.44, -0.46))) * 0.3 * uAwake;
                    sh *= 1.0 + 0.6 * band * uBeatPulse + 0.3 * uFlash;
                    col = mix(col, sh, smoothstep(1.0, 0.94, r) * 0.95);
                } else {
                    col += bc * smoothstep(1.6, 1.0, r) * 0.3 * band * live * uAwake;      // Lichthof in der Kugelfarbe
                }
            }
            if (popK > 0.0 && ti < 1.1) {                                                  // Zerspringen: Blitz und Scherben
                float flashK = exp(max(-ti * 14.0, -60.0));
                col += mix(bc, vec3(1.0), 0.5) * smoothstep(uBaubles.w * 2.6, 0.0, ql) * flashK * 1.6;
                if (ql < 0.05 + ti * 0.5) {
                    for (int k = 0; k < 7; k++) {
                        float fk = float(k);
                        float h = hash12(vec2(fk, fi + 3.0));
                        float a = fk * 0.9 + fi * 1.3 + h;
                        vec2 sp = vec2(cos(a), sin(a) * 0.8 + 0.45) * (0.16 + 0.24 * h) * ti - vec2(0.0, 0.6 * ti * ti);
                        vec2 s2 = q - sp;
                        if (abs(s2.x) > 0.03 || abs(s2.y) > 0.03) continue;
                        s2 = rot(ti * (6.0 + 5.0 * h) + fk) * s2 / (0.011 + 0.012 * h);
                        float tri = step(-0.6, s2.y) * step(s2.y, 0.95 - 1.7 * abs(s2.x));
                        float glint = 0.55 + 0.45 * abs(cos(ti * 11.0 + fk * 2.0));
                        col = mix(col, mix(bc, vec3(1.0), 0.25 + 0.5 * step(0.8, glint)) * glint, tri * (1.0 - ti / 1.1));
                    }
                }
            }
        }
    }
    // ---- Kerzenschein statt Scheinwerfern: vier Kerzen, die des Beat-Schritts flackert auf; im Schlaf sind sie aus
    for (int j = 0; j < 4; j++) {
        float fj = float(j);
        vec2 cp = j == 0 ? uCandleA.xy : (j == 1 ? uCandleA.zw : (j == 2 ? uCandleB.xy : uCandleB.zw));
        if (cp.x < 0.0) continue;
        vec2 cq = (uv - cp) * vec2(aspect, 1.0);
        float cd = length(cq - vec2(0.0, 0.02));
        if (cd > 0.36) continue;
        float fl = 0.8 + 0.12 * sin(t * 9.0 + fj * 2.1 + uSeed) + 0.08 * sin(t * 17.3 + fj * 5.0);
        float on = (fj == mod(uStep, 4.0) ? 1.0 - 0.7 * uStepPhase : 0.0);
        float lvl = (0.4 + 0.25 * uBassS + 0.55 * on + 0.3 * uFlash + 0.2 * uFast * uBeatPulse) * (0.35 + 0.65 * live) * uAwake * fl;
        col += vec3(1.0, 0.6, 0.24) * sq(1.0 - cd / 0.36) * lvl * 0.5;
        if (uCandleWax > 0.5 && abs(cq.x) < 0.05 && cq.y > -0.06 && cq.y < 0.08) {
            float wax = smoothstep(0.0075, 0.006, abs(cq.x)) * step(cq.y, 0.0) * step(-0.05, cq.y);
            col = mix(col, vec3(1.0, 0.93, 0.78) * (0.7 + 0.45 * smoothstep(-0.05, 0.0, cq.y) * uAwake) * (1.0 - 0.8 * night), wax);
            vec2 fq = cq - vec2(0.0025 * sin(t * 11.0 + fj * 3.0) * smoothstep(0.0, 0.03, cq.y), 0.024);
            float fh = fq.y / (0.02 * (1.0 + 0.3 * on + 0.5 * (fl - 0.8)));
            fq.x *= 1.0 + 1.3 * smoothstep(-0.4, 1.0, fh);                                 // Tropfenform: oben spitz
            float flame = smoothstep(1.0, 0.6, length(vec2(fq.x / 0.0075, fh))) * uAwake;
            col += vec3(1.0, 0.7, 0.3) * smoothstep(0.05, 0.0, length(cq - vec2(0.0, 0.024))) * 0.5 * uAwake * fl;
            col = mix(col, mix(vec3(1.0, 0.6, 0.12), vec3(1.0, 0.97, 0.8), smoothstep(1.0, 0.1, length(vec2(fq.x / 0.006, fh + 0.3)))) * 1.25, flame);
        }
    }
    // ---- Schnee rieselt durch den Raum (hintere Lage), funkelt mit den Höhen
    col += vec3(0.92, 0.96, 1.0) * snowLayer(pa, 30.0, 0.55, uSeed, t) * (0.2 + 0.25 * uHighS) * (1.0 - 0.6 * night);

    // ---- Kopf-Raum: d = -1..1 über die Zelle; atmen (Bass), nicken (Beat), Hüpfer beim Gestenwechsel, Lachen, Schlaf
    float breathe = 1.0 + 0.04 * uBassS * live + 0.02 * uBeatPulse + 0.07 * uHeadPop + 0.02 * sin(t * 1.3) * night + 0.03 * lach;
    float w = uFrame.z * aspect * 0.5 * breathe;
    vec2 wh = vec2(w, w * HCELL.y / HCELL.x);
    vec2 d = (uv - fr) * vec2(aspect, 1.0) / wh;
    d.y -= (breathe - 1.0) * 0.9;                                       // wächst nach oben, der Sitz bleibt
    d.y += 0.012 * sin(t * 1.1) + 0.05 * uWobble.y * uAwake - 0.06 * uHeadPop - 0.04 * lach + 0.035 * night;
    float nodDir = mod(uStep, 2.0) < 1.0 ? 1.0 : -1.0;                  // Nicken: je Beat zur anderen Seite geneigt
    d = rot(0.035 * sin(t * 0.9 + uSeed) * (0.3 + uMidS) * uAwake + 0.035 * uWobble.y * nodDir * uAwake + 0.05 * night) * d;
    float wob = uWobble.x;
    if (wob > 0.001) {
        d += vec2(0.035 * sin(t * 31.0), 0.02 * cos(t * 23.0)) * wob;
        d = rot(0.1 * wob * sin(t * 19.0)) * d;
    }
    vec2 dHead = d;
    // ---- Warmer Schein hinter ihm (Bass) und sein Schatten auf dem Sessel
    {
        float r = length(d * vec2(1.0, 0.9) - vec2(0.0, 0.05));
        if (r < 1.6) {
            col += vec3(1.0, 0.74, 0.38) * smoothstep(1.6, 0.25, r) * (0.07 + 0.22 * uBassS + 0.25 * uFlash + 0.12 * hoho) * uAwake * live;
            col *= 1.0 - 0.3 * smoothstep(1.15, 0.35, length((d - vec2(0.05, -0.12)) * vec2(1.0, 0.85)));
        }
    }
    // ---- Der Weihnachtsmann: feste Figur. Bommel schwingt, Bart wackelt, Backen werden grün, unten läuft er weich aus
    if (abs(d.x) < 1.0 && abs(d.y) < 1.0) {
        vec2 ds = d;
        vec2 pq = d - uPompom.xy;
        float pr = length(pq);
        if (pr < uPompom.z * 1.7) {                                     // Bommel: Pendel, das nach jedem Beat ausschwingt
            float swing = (0.45 * sin(t * 2.3 + uSeed) * (0.2 + uMidS) + uBeatPulse * sin(uStepPhase * 14.0)) * uAwake + hoho * sin(t * 15.7);
            float wgt = smoothstep(uPompom.z * 1.7, uPompom.z * 0.5, pr);
            ds.x -= 0.075 * swing * wgt;
            ds.y -= 0.025 * abs(swing) * wgt;
        }
        float beardK = smoothstep(uMouth.y + 0.06, uMouth.y - 0.2, d.y) * smoothstep(uMouth.y - 0.85, uMouth.y - 0.5, d.y) * smoothstep(0.8, 0.3, abs(d.x - uMouth.x));
        if (beardK > 0.0) {                                             // Bart wackelt beim Lachen, zuckt leicht im Beat
            float jig = hoho + 0.3 * uBeatPulse * uAwake;
            ds.x += 0.022 * sin(d.y * 17.0 - t * 22.0) * beardK * jig;
            ds.y += 0.03 * sin(t * 31.4) * beardK * hoho;
        }
        vec4 hm = headPair(ds);
        if (hm.a > 0.003) {
            float hl = max(hm.r, max(hm.g, hm.b));
            float hs = hl - min(hm.r, min(hm.g, hm.b));
            if (uQueasy > 0.01) {                                       // ihm ist übel: Haut kippt ins Grünliche
                float face = smoothstep(0.55, 0.25, length((d - uNose) * vec2(1.0, 1.15)))        // nur das Gesicht:
                           * smoothstep(uGlasses.y + uGlasses.w + 0.14, uGlasses.y + uGlasses.w, d.y);   // Mütze bleibt rot
                float skin = smoothstep(0.08, 0.3, hs) * smoothstep(0.62, 0.45, hs);              // Haut, nicht Nase/Mütze
                hm.rgb = mix(hm.rgb, hm.rgb.grb * vec3(0.8, 0.95, 0.75), uQueasy * face * skin * 0.7);
            }
            hm.rgb *= mix(vec3(1.0), vec3(1.05, 1.0, 0.92), uAwake);    // Kerzenlicht
            hm.rgb = mix(hm.rgb, hm.rgb * vec3(0.3, 0.33, 0.56), night * 0.82);            // Schlaf: im Dunkeln
            float side = uFire.x < fr.x ? 1.0 : -1.0;                   // Kaminlicht streift ihn von der Kaminseite
            hm.rgb += hm.rgb * vec3(1.0, 0.5, 0.2) * smoothstep(0.35, -1.0, d.x * side) * (0.15 + 0.75 * night) * flick * step(0.001, uFire.z);
            hm.rgb += hm.rgb * (0.25 * uFlash + 0.08 * uBeatPulse * uAwake);
            float fade = smoothstep(-1.0, -0.56, d.y + 0.05 * noise(vec2(d.x * 5.0, 3.7))) * smoothstep(1.0, 0.9, abs(d.x));
            col = mix(col, hm.rgb, hm.a * fade);
        }
    }
    if (uQueasy > 0.01 && uFaceOff < 0.5) {                             // grüne Backen links und rechts der Nase
        vec2 cq = dHead - uNose;
        cq.x = abs(cq.x) - 0.24;
        col = mix(col, vec3(0.35, 0.72, 0.25), smoothstep(0.2, 0.02, length(cq * vec2(1.0, 1.25) + vec2(0.0, 0.04))) * 0.5 * uQueasy);
    }
    // ---- Mütze / Verkleidung: fällt von oben auf, wackelt je Beat
    if (uMaskP.y > 0.01) {
        float k = uMaskP.y;
        vec2 md = (d - uMaskFit.xy - vec2(0.0, (1.0 - k) * 0.9)) / uMaskFit.z;
        md = rot(0.12 * uWobble.z * sin(uMaskP.x * 3.0 + floor(t * 2.0))) * md;          // schief je Beat
        md.y -= 0.06 * uWobble.z;
        vec4 mk = maskCell(uMaskP.x, md);
        float settle = exp(max(-uMaskP.z * 2.5, -60.0));                                 // beim Aufsetzen aufblitzen
        mk.rgb *= 1.0 + 0.7 * settle + 0.15 * uBeatPulse;
        mk.rgb = mix(mk.rgb, mk.rgb * vec3(0.3, 0.33, 0.56), night * 0.82);
        col = mix(col, mk.rgb, mk.a * smoothstep(0.0, 0.6, k));
        if (settle > 0.05) {                                                             // Sternchen stieben beim Aufsetzen
            float rr = length(md);
            float spark = step(0.9, hash12(floor(md * 14.0) + floor(t * 14.0))) * smoothstep(1.5, 0.9, rr) * smoothstep(0.5, 0.9, rr);
            col += GOLD * spark * settle * 0.9;
        }
    }
    // ---- Nase glüht mit der Energie (auch unter der Clownsnase), im Schlaf ganz leise im Atemtakt
    {
        vec2 nq = dHead - uNose;
        float nr = length(nq);
        float nk = (0.12 + 0.9 * uEnergy + 0.25 * uBeatPulse + 0.4 * hoho) * uAwake * live + 0.14 * night * (0.5 + 0.5 * sin(t * 1.3));
        nk = min(1.4, nk) * (1.0 - uFaceOff);
        float R = 0.12 + 0.1 * min(1.0, nk);
        if (nr < R * 2.6 && nk > 0.0) {
            col = mix(col, vec3(1.0, 0.13, 0.08), smoothstep(R * 1.25, R * 0.2, nr) * min(0.8, 0.75 * nk));
            col += vec3(1.0, 0.1, 0.05) * sq(1.0 - nr / (R * 2.6)) * 0.4 * nk;
            col += vec3(1.0, 0.7, 0.6) * smoothstep(R * 0.22, 0.0, length(nq - vec2(-0.03, 0.035))) * 0.5 * min(1.0, nk);   // Glanzpunkt
        }
    }
    // ---- Brillengläser blitzen mit den Höhen: ein Lichtstreifen zieht durch, oben links ein Sternblitz
    if (uFaceOff < 0.99 && abs(dHead.y - uGlasses.y) < uGlasses.w * 2.2) {
        for (int s = 0; s < 2; s++) {
            float fs = s == 0 ? -1.0 : 1.0;
            vec2 gq = (dHead - uGlasses.xy - vec2(fs * uGlasses.z, 0.0)) / max(uGlasses.w, 0.001);
            float gr = length(gq);
            if (gr > 2.0) continue;
            float lens = smoothstep(1.0, 0.85, gr);
            float sweep = fract(t * 0.21 + 0.06 * fs + uSeed) * 9.0 - 4.5;
            float streak = smoothstep(0.3, 0.0, abs(gq.x + gq.y * 0.6 - sweep)) + 0.5 * smoothstep(0.12, 0.0, abs(gq.x + gq.y * 0.6 - sweep - 0.55));
            float sheen = smoothstep(0.55, 0.0, length(gq - vec2(-0.35, 0.4))) * 0.25;
            vec2 sq_ = gq - vec2(-0.5, 0.55);
            float tw = smoothstep(0.25, 0.7, uHighS) * (0.55 + 0.45 * sin(t * 23.0 + fs * 2.0));
            float star = smoothstep(1.3, 0.0, length(sq_)) * max(0.0, 1.0 - 12.0 * abs(sq_.x * sq_.y)) + smoothstep(0.35, 0.0, length(sq_));
            col += vec3(1.0, 0.97, 0.86) * (lens * (streak * (0.2 + 0.9 * uHighS) + sheen * (0.4 + uHighS)) + star * tw * 1.1) * uAwake * live * (1.0 - uFaceOff);
        }
    }
    // ---- Crew: der Weihnachtsmann hat das Gesicht eines Kumpels (uCrewP = Zelle A, Zelle B, Mischung, Einblendung;
    //      uCrewQ = Reihen, Alter seit dem Wechsel, Reihe, Alter seit dem Aufsetzen; uCrewFit = dx, dy, halbe Breite).
    //      Als weiches Oval: Mützenrand oben und Bart unten bleiben sichtbar. Pop und goldener Ring bei jedem Wechsel.
    if (uCrewP.w > 0.01) {
        float k = uCrewP.w;
        float popc = exp(max(-uCrewQ.y * 6.0, -60.0));
        vec2 md = d - uCrewFit.xy - vec2(0.0, (1.0 - k) * 0.9);
        md.y *= HCELL.y / HCELL.x;                                                       // Zelle ist quadratisch
        md /= uCrewFit.z * (1.0 + 0.16 * popc + 0.03 * uBeatPulse);
        md = rot(0.08 * uWobble.z * sin(uCrewQ.z * 3.0 + floor(t * 2.0))) * md;          // schief je Beat
        md.y -= 0.04 * uWobble.z;
        if (abs(md.x) < 1.0 && abs(md.y) < 1.0) {
            vec4 mk = crewCell(uCrewP.y, md);
            if (uCrewP.z < 0.999 && uCrewP.x != uCrewP.y) mk = mix(crewCell(uCrewP.x, md), mk, uCrewP.z);
            if (mk.a > 0.003) {
                float oval = smoothstep(1.0, 0.8, length(md / vec2(0.82, 0.94)));         // Haare und Kinn fallen weg
                mk.rgb *= 1.0 + 0.4 * popc + 0.1 * uBeatPulse + 0.2 * uFlash;
                mk.rgb = mix(mk.rgb, mk.rgb.grb * vec3(0.8, 0.95, 0.75), uQueasy * 0.45);
                mk.rgb = mix(mk.rgb, mk.rgb * vec3(0.3, 0.33, 0.56), night * 0.82);
                col = mix(col, mk.rgb, smoothstep(0.05, 0.75, mk.a) * oval * smoothstep(0.0, 0.6, k));
            }
        }
        float rr = length(md);
        if (popc > 0.02 && rr < 2.4) {                                                   // goldener Ring beim Wechsel
            float ring = smoothstep(0.22, 0.0, abs(rr - (0.8 + 1.3 * (1.0 - popc))));
            col += GOLD * ring * popc * 0.6 * k;
        }
    }
    // ---- Das goldene Buch: klappt vor der Brust auf, die Seiten leuchten ihn von unten an (Urteil: grün / rot)
    if (uBook.x >= 0.0) {
        float bk = smoothstep(0.0, 0.45, uBook.x) * smoothstep(uBook.y, uBook.y - 0.45, uBook.x);
        float hw = max(uBookFit.z, 0.01);
        vec2 bq = (dHead - uBookFit.xy + vec2(0.0, (1.0 - bk) * 0.7)) / hw;                // -1..1 über die Buchbreite
        vec3 verd = uBook.z > 0.5 ? vec3(0.45, 1.0, 0.45) : (uBook.z < -0.5 ? vec3(1.0, 0.32, 0.22) : vec3(1.0, 0.85, 0.45));
        float pulse = 0.75 + 0.25 * sin(t * 6.0);
        float gl = length(bq - vec2(0.0, 0.25));
        if (gl < 2.6) col += verd * sq(1.0 - gl / 2.6) * (0.22 + 0.2 * abs(uBook.z)) * pulse * bk * step(-0.2, bq.y);   // Schein nach oben
        if (abs(bq.x) < 1.1 && abs(bq.y) < 0.6) {
            float ax = abs(bq.x);
            float topY = 0.3 + 0.1 * sin(min(ax, 1.0) * PI) - 0.06 * ax;                   // Seiten wölben sich
            float cover = step(ax, 1.04) * step(bq.y, topY - 0.04) * step(-0.44, bq.y);
            float page = step(ax, 0.96) * step(bq.y, topY) * step(-0.36, bq.y) * step(0.015, ax);
            vec3 cc = mix(vec3(0.72, 0.5, 0.12), GOLD, 0.5 + 0.5 * sin(bq.x * 9.0 + t * 2.0)) * (0.8 + 0.2 * pulse);
            col = mix(col, cc, cover * bk);
            vec3 pc = mix(vec3(1.0, 0.96, 0.84), vec3(0.8, 0.72, 0.55), smoothstep(0.5, 0.0, ax) * 0.55);   // Falz dunkler
            float lines = step(0.5, fract((bq.y - topY) * 9.0)) * step(0.12, ax) * step(ax, 0.86) * step(bq.y, topY - 0.08);
            pc = mix(pc, vec3(0.45, 0.36, 0.3), lines * 0.45 * step(hash12(vec2(floor((bq.y - topY) * 9.0), sign(bq.x) + floor(uBook.x * 1.2))), 0.8));
            pc = mix(pc, verd, 0.3 * abs(uBook.z) * pulse);
            pc *= 1.0 + 0.5 * smoothstep(0.5, 0.0, uBook.x);                               // gleißt beim Aufklappen
            col = mix(col, pc, page * bk);
            col = mix(col, XRED, step(abs(bq.x - 0.3), 0.03) * step(bq.y, -0.3) * step(-0.56, bq.y) * bk);   // Lesebändchen
        }
        for (int k = 0; k < 6; k++) {                                                      // Goldstaub steigt aus den Seiten
            float fk = float(k);
            float h1 = hash12(vec2(fk, 41.0)), h2 = hash12(vec2(fk, 43.0));
            float life = fract(uBook.x * (0.5 + 0.3 * h2) + h1);
            vec2 sp = bq - vec2((h1 - 0.5) * 1.6 + 0.1 * sin(life * 6.0 + fk), 0.3 + 1.1 * life);
            col += verd * smoothstep(0.07, 0.0, length(sp)) * sin(life * PI) * bk * 0.9;
        }
    }
    // ---- Zu viele Plätzchen: Lametta-Schwall in Gold, Rot und Grün als Bogen aus dem Mund (zwei Lagen Bänder/Fäden)
    if (uBurpT >= 0.0) {
        vec2 rel = dHead - uMouth;
        if (rel.y < 0.8 && rel.x * uBurpDir > -0.6 && rel.x * uBurpDir < 2.4) {
            float len = min(1.7, uBurpT * 1.9);
            float s0 = max(0.0, (uBurpT - 2.6) * 2.4);                                    // am Ende löst er sich vom Mund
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
                float thick = (0.07 + 0.24 * bs) * (1.0 + 0.08 * sin(bs * 14.0 - t * 16.0));
                float capK = (bs <= s0 + 0.001 || bs >= len - 0.001) ? length(vec2(sd, al)) : abs(sd);
                if (capK < thick * 2.2) {
                    float inside = smoothstep(thick, thick * 0.86, capK);
                    float u = sd / thick * 0.5 + 0.5;                                      // 0..1 quer über den Schwall
                    float bsc = clamp(bs + al / max(0.3, length(vec2(0.95, 0.8 - 2.6 * bs))), s0, len);   // stufenlos entlang des Bogens
                    float run = bsc * 40.0 - t * 15.0;                                     // Glitzer läuft den Bogen entlang
                    float f1 = u * 5.0 + 0.5 * sin(bsc * 7.0 - t * 9.0);                   // breite Bänder, wogen
                    float i1 = floor(f1);
                    float m1 = smoothstep(0.46, 0.34, abs(fract(f1) - 0.5));
                    vec3 c1 = lam3(i1 + 1.0) * (0.5 + 0.5 * sin(fract(f1) * PI));
                    float g1 = max(0.0, sin(run + i1 * 2.4));                              // Lichtreflexe wandern als Striche
                    c1 += vec3(1.0, 0.95, 0.8) * g1 * g1 * g1 * g1 * 0.6;
                    float f2 = u * 11.0 + 0.9 * sin(bsc * 12.0 + t * 6.0 + 1.7);           // feine Fäden darüber, gegenläufig
                    float i2 = floor(f2);
                    float m2 = smoothstep(0.2, 0.08, abs(fract(f2) - 0.5));
                    float g2 = smoothstep(0.55, 0.95, sin(run * 1.7 + i2 * 1.9 + t * 4.0));
                    vec3 c2 = mix(lam3(i2), vec3(1.0, 0.97, 0.85), 0.25 + 0.75 * g2);
                    col = mix(col, vec3(0.25, 0.05, 0.03), inside * 0.45);                 // Schatten zwischen den Bändern
                    col = mix(col, c1, m1 * inside * 0.96);
                    col = mix(col, c2, m2 * inside);
                    col += GOLD * smoothstep(thick * 2.2, thick, capK) * 0.16 * (1.0 - inside);
                }
                vec2 tip = uMouth + vec2(uBurpDir * 0.95 * len, 0.8 * len - 1.3 * len * len);   // Glitzerwolke an der Spitze
                float puff = smoothstep(0.42, 0.0, length(dHead - tip)) * step(uBurpT, 1.0);
                col += vec3(1.0, 0.9, 0.6) * puff * (0.25 + 0.75 * step(0.8, hash12(floor(dHead * 40.0) + floor(t * 20.0))));
            }
        }
    }
    // ---- Plätzchen, Geschenkband, Sterne aus dem Mund (Teilchen mit Schwerkraft, nur im Hüllrechteck)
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
    // ---- Das Plätzchen, das ihm in den Mund fliegt (mit Krümeln am Schluss)
    if (uCookie.w > 0.001) {
        vec2 kd = dHead - uCookie.xy;
        if (abs(kd.x) < uCookie.w * 1.5 && abs(kd.y) < uCookie.w * 1.5) {
            vec4 kc = garbCell(uCookie.z, rot(-t * 5.0) * kd / uCookie.w);
            col = mix(col, kc.rgb * 1.08, kc.a);
            float crumb = step(0.93, hash12(floor(kd * 60.0) + floor(t * 16.0))) * step(uCookie.w, 0.17) * smoothstep(0.26, 0.05, length(kd));
            col = mix(col, vec3(0.86, 0.62, 0.3), crumb);
        }
    }
    // ---- HO HO HO: goldene HO hüpfen aus dem Mund, Glöckchen bimmeln um ihn herum
    if (uHohoT >= 0.0 && hoho > 0.0) {
        for (int k = 0; k < 7; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 81.0)), h2 = hash12(vec2(fk, 83.0));
            float ph = uHohoT * (0.42 + 0.08 * h2) + fk / 7.0;
            if (ph < 1.0 && fk > 0.5) continue;                                                   // zu Beginn kommen sie nacheinander
            float life = fract(ph);
            float side = (mod(fk, 2.0) < 1.0 ? -1.0 : 1.0);
            float hop = abs(sin(life * PI * 3.0)) * 0.28 * (1.0 - 0.6 * life);                    // drei Hüpfer, werden flacher
            vec2 p = uMouth + vec2(side * (0.2 + (0.95 + 0.9 * h1) * life) * smoothstep(0.0, 0.12, life),      // zur Seite weg,
                                   0.02 + 0.75 * life * (0.25 + 0.75 * h2) + hop);                                 // das Gesicht bleibt frei
            float sz = (0.1 + 0.22 * life) * (1.0 + 0.2 * uBeatPulse + 0.12 * lach);
            vec2 q = rot(0.25 * side * sin(life * 9.0 + fk)) * (dHead - p) / sz;
            if (abs(q.x) > 1.4 || abs(q.y) > 1.2) continue;
            float a = smoothstep(0.0, 0.08, life) * smoothstep(1.0, 0.86, life) * hoho;
            float gd = glyphHO(q);
            col = mix(col, vec3(0.3, 0.06, 0.03), smoothstep(0.24, 0.19, gd) * a * 0.9);         // dunkelroter Rand
            vec3 gc = mix(vec3(1.0, 0.62, 0.12), vec3(1.0, 0.93, 0.5), smoothstep(-0.6, 0.6, q.y));
            gc += vec3(1.0) * smoothstep(0.1, 0.0, abs(q.y - 0.25 + 0.3 * q.x - 0.8 * sin(t * 2.0 + fk))) * 0.5;   // Glanz zieht durch
            col = mix(col, gc, smoothstep(0.15, 0.11, gd) * a);
        }
        for (int k = 0; k < 6; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 87.0)), h2 = hash12(vec2(fk, 89.0));
            float ang = fk / 6.0 * 2.0 * PI + 0.5 + 0.3 * sin(t * 0.7 + fk);
            vec2 p = vec2(cos(ang) * (1.1 + 0.2 * h1), 0.2 + sin(ang) * (0.75 + 0.15 * h2)) + vec2(0.0, 0.05 * sin(t * 3.0 + fk * 2.0));
            vec2 q = dHead - p;
            if (abs(q.x) > 0.3 || abs(q.y) > 0.3) continue;
            float ring = sin(t * 15.7 + fk * 1.3) * (0.35 + 0.3 * uBassS);                        // bimmelt im Lachtakt
            vec2 bq = rot(ring) * (q - vec2(0.0, 0.1)) / (0.1 + 0.03 * h2) + vec2(0.0, 0.8);      // dreht um die Öse
            float bl = bell(bq);
            vec3 bcol = mix(vec3(0.85, 0.52, 0.1), vec3(1.0, 0.9, 0.45), smoothstep(0.45, -0.3, bq.x + 0.3 * bq.y));
            col = mix(col, bcol, bl * hoho);
            vec2 sq_ = (q - vec2(0.13 * sin(fk * 5.0), 0.12)) / 0.12;                             // Glitzerstern am Glöckchen
            float tw = max(0.0, sin(t * 9.0 + fk * 2.4));
            col += vec3(1.0, 0.95, 0.75) * (smoothstep(1.0, 0.0, length(sq_)) * max(0.0, 1.0 - 10.0 * abs(sq_.x * sq_.y))) * tw * hoho * (0.5 + uHighS);
        }
    }
    // ---- Küsschen: goldene Sterne und rote Herzen fliegen vom Mund auf den Betrachter zu
    if (uKissT >= 0.0) {
        for (int k = 0; k < 8; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 91.0)), h2 = hash12(vec2(fk, 93.0));
            float life = (uKissT - 0.11 * fk) / 1.5;
            if (life < 0.0 || life > 1.0) continue;
            vec2 p = uMouth + vec2((h1 - 0.5) * 3.2 * life, (0.2 + 1.25 * h2) * life + 0.15 * sin(life * 5.0 + fk));
            float sz = (0.06 + 0.3 * life * (0.6 + 0.6 * h2)) * (mod(fk, 2.0) < 1.0 ? 0.62 : 1.0);   // Sternspitzen reichen weiter als das Herz
            vec2 q = rot(0.5 * (h1 - 0.5) + (mod(fk, 2.0) < 1.0 ? life * 2.5 : 0.0)) * (dHead - p) / sz;
            if (abs(q.x) > 1.3 || abs(q.y) > 1.3) continue;
            float a = smoothstep(1.0, 0.6, life) * smoothstep(0.0, 0.1, life);
            if (mod(fk, 2.0) < 1.0) {                                                     // Stern, golden
                col = mix(col, vec3(1.0, 0.98, 0.85), star5(q, 0.14) * a * 0.85);
                vec3 sc = mix(vec3(1.0, 0.68, 0.14), vec3(1.0, 0.92, 0.5), smoothstep(-0.5, 0.6, q.y));
                col = mix(col, sc, star5(q, 0.0) * a);
            } else {                                                                      // Herz, weihnachtsrot
                vec3 hc = mix(vec3(0.93, 0.1, 0.12), vec3(1.0, 0.35, 0.3), h2);
                hc += vec3(1.0) * smoothstep(0.3, 0.0, length(q - vec2(-0.3, 0.3))) * 0.6;
                col = mix(col, vec3(1.0, 0.9, 0.6), heart(q * 0.88) * a * 0.85);
                col = mix(col, hc, heart(q) * a);
            }
        }
    }
    // ---- Lametta- und Sternenregen von der Decke (Drop, Einlage, Ende von WER BIN ICH)
    if (uBurstT >= 0.0) {
        float bt = uBurstT;
        float fadeB = smoothstep(BURST_LEN, BURST_LEN - 1.0, bt);
        for (int k = 0; k < 38; k++) {
            float fk = float(k);
            float h1 = hash12(vec2(fk, 11.0)), h2 = hash12(vec2(fk, 13.0)), h3 = hash12(vec2(fk, 17.0));
            float fall = bt * (0.38 + 0.4 * h2) - 0.4 * h3;
            if (fall < 0.0) continue;
            vec2 p = vec2((0.02 + 0.96 * h1) * aspect + 0.03 * sin(bt * 2.6 + fk), 1.08 - fall);
            vec2 q = pa - p;
            if (abs(q.x) > 0.045 || abs(q.y) > 0.07) continue;
            if (k < 11) {                                                                 // Sterne trudeln
                vec2 sq_ = rot(bt * (1.5 + 2.0 * h3) + fk) * q / (0.017 + 0.014 * h3);
                col += GOLD * smoothstep(2.2, 0.6, length(sq_)) * 0.25 * fadeB;
                col = mix(col, mix(vec3(1.0, 0.7, 0.16), vec3(1.0, 0.96, 0.6), 0.5 + 0.5 * sin(bt * 7.0 + fk)), star5(sq_, 0.0) * fadeB);
            } else {                                                                      // Lamettafäden flattern
                float lenS = 0.03 + 0.03 * h3;
                float off = 0.007 * sin(q.y * 80.0 + bt * (6.0 + 4.0 * h1) + fk) * (0.4 + 0.6 * smoothstep(lenS, -lenS, q.y));
                float strand = smoothstep(0.0032, 0.0012, abs(q.x - off)) * step(abs(q.y), lenS);
                float gl = 0.55 + 0.45 * step(0.5, fract(q.y * 38.0 - bt * 5.0 + h1));
                vec3 sc = mix(lam3(fk), vec3(1.0, 0.97, 0.88), 0.2 + 0.6 * step(0.5, fract(q.y * 38.0 - bt * 5.0 + h1 + 0.25)) * step(h2, 0.5));
                col = mix(col, sc * gl, strand * fadeB);
            }
        }
    }
    // ---- Schnee vorn: wenige größere Flocken
    col += vec3(1.0) * snowLayer(pa, 13.0, 0.3, uSeed + 19.0, t) * (0.16 + 0.2 * uHighS) * (1.0 - 0.5 * night);
    col += vec3(1.0, 0.9, 0.7) * uFlash * 0.16;
    col *= 0.78 + 0.22 * max(live, 0.4);
    col *= 1.0 - 0.3 * sq(length(vUv - 0.5) * 1.3) * sqrt(length(vUv - 0.5) * 1.3);
    col = col / (1.0 + col * 0.12);
    fragColor = vec4(col, 1.0);
}
