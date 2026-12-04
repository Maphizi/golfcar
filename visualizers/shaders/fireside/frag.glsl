#version 140
// Kaminzimmer (Weihnachten, Taste 6): dasselbe Wohnzimmer in vier Lichtstimmungen (uDay0Tex Nachmittag, uDay1Tex
// Dämmerung, uDay2Tex Heiligabend, uDay3Tex Nacht), gezeigt wird uDayA, weich überblendet nach uDayB (uDayMix).
// Alles Lebendige zeichnet der Shader in vier Zonen des Bilds (Anteile 0..1, y von unten):
//   uFire = Kaminöffnung (Mitte x, Unterkante y, Breite, Höhe): Flammenzungen, Glutbett, Funken; uFireK = (Stufe 0..1,
//           Auflodern mit dem Bass, Wind -1..1, Goldglitzer im Kamin), uFireT = Feuerzeit; Feuerschein im ganzen Raum
//           (Stärke je Stimmung uLight.x), Funkenstoß uBurst = (Alter oder -1, Seed, Stärke).
//   uTree = Baum (Spitze x, y; Fuß y; halbe Breite am Fuß): Lichterkette in acht Reihen = uBands0/1, uTreeK = (an 0..1,
//           Wuchs 0..1 von unten, Programm 0 bunt / 1 warmweiß / 2 rot-grün / 3 Lauflicht, Schritt), uTreeK2 =
//           (Sekunden seit dem Schritt, Aufheller beim Drop, Stern 0..1, Alter der Sternzündung oder -1).
//   uWin  = Fenster (x0, y0, x1, y1), uWinGrid = (Scheiben quer, hoch, Sprossenbreite): Schnee uSnow = (Fallzeit, Drift,
//           Dichte, Wind), Eisblumen am Rand, Gäste uS0/uS1 im Licht von draußen uOut.
//   uSprBox: Figuren im Zimmer uS2..15 aus uThingTex (8x3 à 192) = (x, y, Zelle, halbe Höhe), uSP = (Drehung,
//           Spiegel/Stauchung, Deckkraft, Art: 0 Zimmer, 1 hinter dem Baum, 2 draußen, 3 Weihnachtsmann, 4 Laterne,
//           5 Himmel), von hinten nach vorn; uFront = Vordergrund (Sofa) verdeckt sie. Dampf uPuff0..3 = (x, y, Alter
//           0..1, Größe), Glitzer-Plopp uPlop = (x, y, Alter, Seed), Goldglitzer um uSanta = (x, y, Stärke, halbe Höhe).
// Kerzen uCan0..2 (je zwei Punkte), uCanK = (Anzahl, die ersten zwei an, die übrigen an), nur in uCanBox.
// Crew (uCrewTex, 4 Spalten x uCrewRows Reihen, Zelle 2:3, Fußpunkt unten): uC0..2 = (x, Fuß y, Zelle, Zellenhöhe),
// uCP0..2 = (Neigung, Spiegel, Deckkraft, Hüpfhöhe), nur in uCrewBox. uZoom = näher ans Feuer. uCal = Zonen als Umrisse.
// Je Bildpunkt höchstens zwei Stimmungsbilder; alles andere nur in seiner Zone. Weich: kein Blitz, kein Stroboskop.
in vec2 vUv;
out vec4 fragColor;
uniform float iTime;
uniform vec2 iResolution;
uniform float uRms, uBass, uMid, uHigh, uBeat, uSilent;
uniform sampler2D uAudioTex;
uniform sampler2D uDay0Tex, uDay1Tex, uDay2Tex, uDay3Tex, uThingTex, uCrewTex;
uniform vec2 uDay0Size, uDay1Size, uDay2Size, uDay3Size, uThingSize, uCrewSize, uLight;
uniform float uCrewRows;
uniform float uSeed, uDayA, uDayB, uDayMix, uBassS, uMidS, uHighS, uEnergy, uLive, uBeatPulse, uZoom, uGlow, uCal, uFireT, uEmber;
uniform vec3 uAmb, uOut, uSofa, uWinGrid, uSeats;
uniform vec4 uFire, uWin, uTree, uTrack, uFront, uGifts, uFireK, uBurst, uTreeK, uTreeK2, uBands0, uBands1, uSnow;
uniform vec4 uSprBox, uPlop, uSanta, uCan0, uCan1, uCan2, uCanK, uCanBox, uCrewBox, uCalA, uCalB;
uniform vec4 uS0, uS1, uS2, uS3, uS4, uS5, uS6, uS7, uS8, uS9, uS10, uS11, uS12, uS13, uS14, uS15;
uniform vec4 uSP0, uSP1, uSP2, uSP3, uSP4, uSP5, uSP6, uSP7, uSP8, uSP9, uSP10, uSP11, uSP12, uSP13, uSP14, uSP15;
uniform vec4 uPuff0, uPuff1, uPuff2, uPuff3;
uniform vec4 uC0, uC1, uC2, uCP0, uCP1, uCP2;
const float PI = 3.14159265;
const float ROW0 = 0.08, ROWSTEP = 0.114, ROWTILT = 0.034;     // Lichterkette: unterste Reihe, Abstand, Schräge (Anteile der Baumhöhe)
const vec3 WARM = vec3(1.0, 0.56, 0.22);
const vec3 GOLD = vec3(1.0, 0.84, 0.46);

float sq(float x) { return x * x; }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float gauss(float d2, float r2) { return exp(max(-d2 / r2, -60.0)); }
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
vec4 thing(float idx, vec2 d) {
    if (abs(d.x) >= 1.0 || abs(d.y) >= 1.0) return vec4(0.0);
    float ci = mod(idx, 8.0), ri = floor(idx / 8.0);
    vec2 lo = vec2(ci * 192.0, (2.0 - ri) * 192.0);
    return bilin(uThingTex, lo + (d * 0.5 + 0.5) * 192.0, uThingSize, lo, lo + 191.0);
}
// Figur im Zimmer: s = (x, y, Zelle, halbe Höhe), p = (Drehung, Spiegel/Stauchung, Deckkraft, Art); weicher Schatten am Fuß
void spr(inout vec3 col, vec4 s, vec4 p, vec2 uv, float aspect, float hide, float treeM) {
    if (s.w <= 0.0 || p.z <= 0.0) return;
    vec2 d = (uv - s.xy) * vec2(aspect, 1.0) / s.w;
    if (abs(d.x) >= 1.45 || abs(d.y) >= 1.45) return;
    float vis = p.z * hide;
    if (p.w > 0.5 && p.w < 1.5) vis *= 1.0 - treeM;                         // hinter dem Baum
    if (vis <= 0.003) return;
    col *= 1.0 - 0.32 * vis * gauss(d.x * d.x / 0.55 + sq(d.y + 0.7) / 0.012, 1.0);
    d = rot(p.x) * d;
    d.x *= p.y;
    vec4 c = thing(s.z, d);
    vec3 lit = c.rgb * (p.w > 2.5 ? max(uAmb, vec3(0.7, 0.58, 0.48)) : uAmb);  // der Weihnachtsmann bringt sein eigenes Licht mit
    col = mix(col, lit, c.a * vis);
}
// Gast vor dem Fenster: im Licht von draußen; Laterne (Art 4) und Himmelsgäste (Art 5) leuchten selbst
void wspr(inout vec3 col, vec4 s, vec4 p, vec2 uv, float aspect) {
    if (s.w <= 0.0 || p.z <= 0.0) return;
    vec2 d = (uv - s.xy) * vec2(aspect, 1.0) / s.w;
    if (p.w > 3.5) col += (p.w < 4.5 ? vec3(1.0, 0.62, 0.22) * 0.42 : vec3(0.75, 0.82, 1.0) * 0.16) * gauss(dot(d, d), 1.1) * p.z;
    if (abs(d.x) >= 1.45 || abs(d.y) >= 1.45) return;
    d = rot(p.x) * d;
    d.x *= p.y;
    vec4 c = thing(s.z, d);
    col = mix(col, c.rgb * (p.w > 3.5 ? mix(uOut, vec3(1.0), 0.8) : uOut), c.a * p.z);
}
// Dampfwölkchen der Lok: pf = (x, y, Alter 0..1, Größe)
void puff(inout vec3 col, vec4 pf, vec2 uv, float aspect) {
    if (pf.z < 0.0 || pf.z >= 1.0 || pf.w <= 0.0) return;
    vec2 d = (uv - pf.xy) * vec2(aspect, 1.0);
    float r = pf.w * (0.55 + 1.5 * pf.z);
    float g = dot(d, d) / (r * r);
    if (g > 4.0) return;
    float lump = 0.72 + 0.28 * noise(uv * vec2(aspect, 1.0) * 70.0 + pf.z * 2.0);
    float a = exp(-g * 1.7) * sq(1.0 - pf.z) * 0.8 * lump;
    col = mix(col, vec3(0.93, 0.94, 0.97) * max(uAmb, vec3(0.5)), a);
}
// Crew-Figur: s = (x, Fuß y, Zelle, Zellenhöhe), p = (Neigung, Spiegel, Deckkraft, Hüpfhöhe)
void crewSpr(inout vec3 col, inout float cov, vec4 s, vec4 p, vec2 uv, float aspect) {
    if (s.w <= 0.0 || p.z <= 0.0) return;
    vec2 g = (uv - s.xy) * vec2(aspect, 1.0) / s.w;                         // Fuß = Ursprung, Zellenhöhe = 1
    if (abs(g.x) >= 0.8 || g.y <= -0.14 || g.y >= 1.2 + p.w / s.w) return;
    float lift = clamp(p.w / s.w * 4.0, 0.0, 0.6);
    float sh = gauss(g.x * g.x / 0.075 + g.y * g.y / 0.0032, 1.0 / (1.0 + 2.0 * lift));
    col *= 1.0 - 0.3 * sh * p.z * (1.0 - lift);                             // Schatten auf dem Polster
    vec2 d = rot(p.x) * (g - vec2(0.0, p.w / s.w));
    d.x *= p.y;
    vec2 c = vec2(d.x * 1.5 + 0.5, d.y);                                    // Zelle 2:3
    if (c.x <= 0.0 || c.x >= 1.0 || c.y <= 0.0 || c.y >= 1.0) return;
    vec2 cell = uCrewSize / vec2(4.0, max(1.0, uCrewRows));
    float ci = mod(s.z, 4.0), ri = floor(s.z / 4.0);
    vec2 lo = vec2(ci, uCrewRows - 1.0 - ri) * cell;
    vec4 t = bilin(uCrewTex, lo + c * cell, uCrewSize, lo, lo + cell - 1.0);
    col = mix(col, t.rgb * uAmb, t.a * p.z);
    cov = max(cov, t.a * p.z);
}
// Schneeflocken einer Tiefenebene: q in Bildhöhen, sc = Zellen je Bildhöhe, sp = Tempo, sd = Seed
float snow(vec2 q, float sc, float sp, float sd) {
    vec2 p = q * sc;
    p.y += uSnow.x * sp * sc;
    p.x -= uSnow.y * sp * sc;
    p.x += 0.35 * sin(p.y * 0.9 + sd * 2.0);
    vec2 id = floor(p), f = fract(p) - 0.5;
    float h = hash12(id + sd * 17.0);
    if (h > uSnow.z) return 0.0;
    vec2 o = (hash22(id + sd * 31.0) - 0.5) * 0.6;
    float r = 0.075 + 0.085 * fract(h * 37.0);
    return smoothstep(r, r * 0.35, length(f - o));
}
vec3 pal4(float i) {
    float k = mod(i, 4.0);
    return k < 0.5 ? vec3(1.0, 0.16, 0.12) : (k < 1.5 ? vec3(0.2, 0.95, 0.3) : (k < 2.5 ? vec3(1.0, 0.72, 0.18) : vec3(0.25, 0.5, 1.0)));
}
// Farbe und Helligkeit einer Birne: gi = Platz an der Kette, h = Zufall der Birne, band = Pegel ihrer Reihe
vec4 bulb(float gi, float h, float band) {
    float prog = uTreeK.z, st = uTreeK.w, ph = smoothstep(0.0, 0.22, uTreeK2.x);
    vec3 c;
    float b = band;
    if (prog < 0.5) {                                                       // BUNT: die Farben rücken je Beat einen Platz weiter
        c = mix(pal4(gi + st - 1.0), pal4(gi + st), ph);
    } else if (prog < 1.5) {                                                // WARMWEISS: jede funkelt für sich, je Beat blitzt ein Drittel auf
        c = vec3(1.0, 0.8, 0.46);
        b *= 0.62 + 0.38 * sin(iTime * (1.2 + 2.5 * h) + h * 40.0);
        b += 0.55 * step(0.66, fract(h * 9.7 + st * 0.618)) * (1.0 - smoothstep(0.0, 0.5, uTreeK2.x));
    } else if (prog < 2.5) {                                                // ROT-GRÜN: tauschen je Beat
        float k = step(0.5, mod(gi + st, 2.0));
        c = mix(mix(vec3(1.0, 0.16, 0.12), vec3(0.2, 0.95, 0.3), 1.0 - k), mix(vec3(1.0, 0.16, 0.12), vec3(0.2, 0.95, 0.3), k), ph);
    } else {                                                                // LAUFLICHT: jede vierte hell, läuft die Kette hinauf
        float cur = 1.0 - step(0.5, mod(gi - st, 4.0)), prev = 1.0 - step(0.5, mod(gi - st + 1.0, 4.0));
        float e = mix(prev, cur, ph);
        c = mix(pal4(gi), vec3(1.0, 0.92, 0.65), e);
        b *= 0.2 + 0.95 * e;
    }
    return vec4(c, b);
}
float rowBand(float r) {
    return r < 3.5 ? (r < 0.5 ? uBands0.x : (r < 1.5 ? uBands0.y : (r < 2.5 ? uBands0.z : uBands0.w)))
                   : (r < 4.5 ? uBands1.x : (r < 5.5 ? uBands1.y : (r < 6.5 ? uBands1.z : uBands1.w)));
}
float frame(vec2 uv, vec4 r, float e, float aspect) {                      // Umriss eines Rechtecks (Einmessen)
    vec2 a = step(r.xy, uv) * step(uv, r.zw);
    vec2 ee = vec2(e / aspect, e);
    vec2 b = step(r.xy + ee, uv) * step(uv, r.zw - ee);
    return a.x * a.y - b.x * b.y;
}
float cross2(vec2 uv, vec2 c, float aspect) {                              // Kreuz an einem Punkt (Einmessen)
    vec2 d = abs((uv - c) * vec2(aspect, 1.0));
    return step(max(d.x, d.y), 0.02) * step(min(d.x, d.y), 0.0025);
}

// Goldstaub: runde Pünktchen, die langsam sinken und funkeln (p in Zellen, dens = Anteil besetzter Zellen)
float dust(vec2 p, float dens, float tt) {
    p.y += tt * 1.1;
    float h = hash12(floor(p));
    vec2 o = (vec2(fract(h * 17.3), fract(h * 31.7)) - 0.5) * 0.5;
    float tw = 0.5 + 0.5 * sin(tt * (4.0 + 8.0 * h) + h * 40.0);
    return step(1.0 - dens, h) * smoothstep(0.3, 0.05, length(fract(p) - 0.5 - o)) * tw * tw;
}

void main() {
    float aspect = iResolution.x / iResolution.y;
    float t = iTime;
    float live = uLive;
    float lvl = uFireK.x, flare = uFireK.y;
    // ---- Kamera: näher ans Feuer (SPACE), sonst ein kaum merkliches Atmen
    vec2 look = vec2(uFire.x + 0.1, uFire.y + uFire.w * 0.4);
    vec2 uv = mix(vUv, look + (vUv - look) / 1.8, uZoom);
    uv += vec2(0.0010 * sin(t * 0.19), 0.0008 * cos(t * 0.15)) * (1.0 - uCal);
    // Kaminöffnung: x -1..1, y 0..1
    vec2 fp = vec2((uv.x - uFire.x) / (0.5 * uFire.z), (uv.y - uFire.y) / uFire.w);
    bool inFire = abs(fp.x) < 1.0 && fp.y > 0.0 && fp.y < 1.0;
    vec2 suv = uv;
    if (inFire)                                                             // Hitzeflimmern über der Glut
        suv.x += 0.0014 * (0.3 + lvl) * sin(fp.y * 26.0 - uFireT * 7.0 + 5.0 * noise(vec2(fp.x * 3.0, fp.y * 4.0 - uFireT))) * smoothstep(0.1, 0.5, fp.y) * smoothstep(1.0, 0.75, abs(fp.x));
    vec3 plate = scene(suv);
    vec3 col = plate;
    float lumP = dot(plate, vec3(0.3, 0.59, 0.11));
    vec2 q = vec2(uv.x * aspect, uv.y);
    vec3 emit = vec3(0.0);                                                  // alles, was selbst leuchtet (kommt nach dem Raumlicht dazu)

    // ---- Fenster: Gäste draußen, Schnee in drei Tiefen, Eisblumen am Rand jeder Scheibe
    float glass = 0.0;
    if (uv.x > uWin.x && uv.x < uWin.z && uv.y > uWin.y && uv.y < uWin.w) {
        vec2 ws = uWin.zw - uWin.xy;
        vec2 wp = (uv - uWin.xy) / ws;
        vec2 g = fract(wp * uWinGrid.xy);
        vec2 e2 = min(g, 1.0 - g) / uWinGrid.xy * ws * vec2(aspect, 1.0);    // Abstand zur Scheibenkante in Bildhöhen
        float edge = min(e2.x, e2.y);
        glass = smoothstep(uWinGrid.z * 0.5, uWinGrid.z * 0.5 + 0.004, edge);
        if (glass > 0.0) {
            vec3 wcol = col;
            wspr(wcol, uS0, uSP0, uv, aspect);
            wspr(wcol, uS1, uSP1, uv, aspect);
            float sn = snow(q, 24.0, 0.5, 1.0) * 0.5 + snow(q, 14.0, 0.75, 2.0) * 0.75 + snow(q, 8.0, 1.1, 3.0);
            wcol = mix(wcol, uOut * 1.05 + 0.06, clamp(sn, 0.0, 1.0) * 0.85);
            float fz = smoothstep(0.075, 0.0, edge - uWinGrid.z * 0.5 + 0.035 * (noise(q * 9.0 + uSeed) - 0.5));
            if (fz > 0.01) {
                float n1 = noise(q * 30.0 + uSeed), n2 = noise(q * 58.0 + 3.0);
                float crystal = sq(1.0 - abs(2.0 * n1 - 1.0)) * 0.6 + sq(1.0 - abs(2.0 * n2 - 1.0)) * 0.4;
                float frost = fz * (0.3 + 0.7 * crystal);
                wcol = mix(wcol, uOut * vec3(0.86, 0.93, 1.0) + 0.08, frost * 0.5);
                vec2 sc = q * 105.0;
                float hc = hash12(floor(sc));
                float tw = step(0.86, hc) * smoothstep(0.42, 0.06, length(fract(sc) - 0.5)) * (0.5 + 0.5 * sin(t * (2.0 + 5.0 * hc) + hc * 50.0));
                wcol += vec3(0.9, 0.95, 1.0) * tw * frost * (0.12 + 1.5 * uHighS);
            }
            col = mix(col, wcol, glass);
        }
    }

    // ---- Figuren im Zimmer (von hinten nach vorn): Eisenbahn, Geschenke, Katze, Teller, Weihnachtsmann; Dampf der Lok
    if (uv.x > uSprBox.x && uv.x < uSprBox.z && uv.y > uSprBox.y && uv.y < uSprBox.w) {
        float hide = 1.0;
        if (uFront.z > uFront.x) {
            vec2 a = smoothstep(uFront.xy - 0.005, uFront.xy + 0.005, uv) * (1.0 - smoothstep(uFront.zw - 0.005, uFront.zw + 0.005, uv));
            hide = 1.0 - a.x * a.y;
        }
        float kyT = (uv.y - uTree.z) / max(uTree.y - uTree.z, 0.01);
        float dxT = abs(uv.x - uTree.x);
        float treeM = smoothstep(0.0, 0.01, uTree.w * (1.0 - kyT) - dxT) * smoothstep(-0.01, 0.01, kyT);   // Kegel des Baums
        treeM = max(treeM, smoothstep(0.0, 0.006, uTree.w * 0.2 - dxT) * step(uTrack.y, uv.y));            // Stamm und Ständer
        spr(col, uS2, uSP2, uv, aspect, hide, treeM);    spr(col, uS3, uSP3, uv, aspect, hide, treeM);
        spr(col, uS4, uSP4, uv, aspect, hide, treeM);    spr(col, uS5, uSP5, uv, aspect, hide, treeM);
        spr(col, uS6, uSP6, uv, aspect, hide, treeM);    spr(col, uS7, uSP7, uv, aspect, hide, treeM);
        spr(col, uS8, uSP8, uv, aspect, hide, treeM);    spr(col, uS9, uSP9, uv, aspect, hide, treeM);
        spr(col, uS10, uSP10, uv, aspect, hide, treeM);  spr(col, uS11, uSP11, uv, aspect, hide, treeM);
        spr(col, uS12, uSP12, uv, aspect, hide, treeM);  spr(col, uS13, uSP13, uv, aspect, hide, treeM);
        spr(col, uS14, uSP14, uv, aspect, hide, treeM);  spr(col, uS15, uSP15, uv, aspect, hide, treeM);
        puff(col, uPuff0, uv, aspect); puff(col, uPuff1, uv, aspect); puff(col, uPuff2, uv, aspect); puff(col, uPuff3, uv, aspect);
        // Goldglitzer um den Weihnachtsmann
        if (uSanta.z > 0.0 && uSanta.w > 0.0) {
            vec2 sd = (uv - uSanta.xy) * vec2(aspect, 1.0) / uSanta.w;
            float g2 = dot(sd, sd);
            if (g2 < 5.0) {
                float sp = dust(q * 92.0, 0.3, t) + 0.6 * dust(q * 57.0 + 9.0, 0.22, t * 0.7);
                emit += GOLD * sp * exp(-g2 * 0.9) * uSanta.z * 1.5 + GOLD * exp(-g2 * 1.6) * uSanta.z * 0.07;
            }
        }
        // Glitzer-Plopp (neues Geschenk, Plätzchenkrümel)
        if (uPlop.z >= 0.0) {
            vec2 pd = (uv - uPlop.xy) * vec2(aspect, 1.0);
            if (dot(pd, pd) < 0.02) {
                float k = uPlop.z / 0.9, acc = 0.0;
                for (int i = 0; i < 10; i++) {
                    float fi = float(i);
                    float ang = fi * 0.6283 + uPlop.w;
                    float rr = 0.012 + (0.05 + 0.035 * hash12(vec2(fi, uPlop.w))) * sqrt(k);
                    vec2 pos = vec2(cos(ang), sin(ang) * 0.8) * rr + vec2(0.0, 0.035 * k - 0.06 * k * k);
                    vec2 dd = pd - pos;
                    acc += gauss(dot(dd, dd), 0.000016) * (0.6 + 0.4 * sin(fi * 2.0 + t * 20.0));
                }
                emit += vec3(1.0, 0.92, 0.6) * (acc * 1.6 + gauss(dot(pd, pd), 0.0018) * 0.3 * (1.0 - k)) * (1.0 - k);
            }
        }
    }

    float crewCov = 0.0;
    // ---- die Crew auf dem Sofa
    if (uv.x > uCrewBox.x && uv.x < uCrewBox.z && uv.y > uCrewBox.y && uv.y < uCrewBox.w) {
        crewSpr(col, crewCov, uC0, uCP0, uv, aspect); crewSpr(col, crewCov, uC1, uCP1, uv, aspect); crewSpr(col, crewCov, uC2, uCP2, uv, aspect);
    }

    // ---- Raumlicht: Feuerschein (flackert, nahe am Kamin stärker, draußen vor dem Fenster nicht) und der Schein des Baums
    float roomM = 1.0 - 0.9 * glass * (1.0 - crewCov);   // wer vor dem Fenster sitzt, ist im Zimmer und bekommt dessen Licht
    vec2 fd = (uv - vec2(uFire.x, uFire.y + 0.45 * uFire.w)) * vec2(aspect, 1.0);
    float flick = 0.84 + 0.16 * noise(vec2(t * 6.5, uSeed)) + 0.05 * sin(t * 13.0 + 2.0 * sin(t * 3.1));
    float fireK = (0.2 + 0.8 * lvl + 0.3 * flare + 0.5 * uGlow) * flick * uLight.x;
    float fall = 1.0 / (1.0 + dot(fd, fd) * 4.5);
    col += col * WARM * fireK * fall * 1.25 * roomM;
    col += WARM * fireK * fall * fall * 0.07 * roomM;
    float treeL = max(uTreeK.x * min(uTreeK.y, 1.0), uTreeK2.y);
    float th = max(uTree.y - uTree.z, 0.01);
    if (treeL > 0.003) {
        vec2 td = (uv - vec2(uTree.x, uTree.z + 0.4 * th)) * vec2(aspect, 1.0);
        col += col * vec3(1.0, 0.82, 0.56) * treeL * uLight.y * (0.5 + 0.2 * uBeatPulse * live) * roomM / (1.0 + dot(td, td) * 7.0);
    }

    // ---- Christbaum: Lichterkette (acht Reihen = acht Bänder), Kugeln glänzen, Stern auf der Spitze
    float bxT = max(uTree.w * 1.3, 0.34 / aspect);
    if (abs(uv.x - uTree.x) < bxT && uv.y > uTree.z - 0.03 && uv.y < uTree.y + 0.34) {
        float ky = (uv.y - uTree.z) / th;
        float on = uTreeK.x, grow = uTreeK.y, boost = uTreeK2.y;
        float show = max(max(on, boost), uCal);
        if (show > 0.005 && ky > -0.06 && ky < 1.06) {
            float r0 = floor((ky - ROW0) / ROWSTEP + 0.5);
            vec3 acc = vec3(0.0), cc = vec3(0.0);
            float ca = 0.0;
            float sz2 = sq(th / 0.645);
            for (int dr = -1; dr <= 1; dr++) {
                float r = r0 + float(dr);
                if (r < 0.0 || r > 7.0) continue;
                float kyr = ROW0 + ROWSTEP * r;
                float n = 9.0 - r;
                float dir = mod(r, 2.0) < 0.5 ? 1.0 : -1.0;
                float hw = uTree.w * (1.0 - kyr) * 0.9 + 0.004;
                float xn = (uv.x - uTree.x) / hw;
                float j0 = floor((xn * 0.5 + 0.5) * n);
                float band = rowBand(r);
                float base = r * 9.0 - r * (r - 1.0) * 0.5;                 // Birnen vor dieser Reihe
                for (int dj = -1; dj <= 1; dj++) {
                    float j = j0 + float(dj);
                    if (j < 0.0 || j > n - 0.5) continue;
                    float fj = (j + 0.5) / n;
                    float h = hash12(vec2(j + 3.0, r * 7.0 + 1.0));
                    vec2 bp = vec2(uTree.x + (fj * 2.0 - 1.0) * hw,
                                   uTree.z + th * (kyr + ROWTILT * (fj * 2.0 - 1.0) * dir - 0.014 * sin(PI * fj) + (h - 0.5) * 0.014));
                    vec2 dd = (uv - bp) * vec2(aspect, 1.0);
                    float d2 = dot(dd, dd) / sz2;
                    float along = dir > 0.0 ? fj : 1.0 - fj;
                    float s = (r + along) / 8.0;                            // Platz an der Kette 0..1 von unten
                    float lit = smoothstep(grow + 0.02, grow - 0.04, s);
                    float head = gauss(sq(s - grow), 0.003) * step(grow, 0.999);   // die Spitze des Wachsens funkelt
                    vec4 bc = bulb(base + along * n - 0.5, h, band);
                    float b = max(max(bc.a * max(on * lit, boost), 0.0), uCal);
                    float core = gauss(d2, 0.000032), halo = gauss(d2, 0.00055);
                    float cb = core * min(b * 1.6, 1.0);
                    cc += (bc.rgb * 0.8 + 0.2) * cb;                        // die Birne selbst deckt, so bleibt ihre Farbe
                    ca += cb;
                    acc += bc.rgb * b * (core * 0.7 + halo * 0.42);
                    acc += vec3(1.0, 0.95, 0.8) * head * on * (core * 2.0 + halo * 0.8);
                }
            }
            if (ca > 0.001) col = mix(col, cc / ca, min(ca, 1.0));
            // die Zweige leuchten im Licht ihrer Reihe mit
            float rf = clamp((ky - ROW0) / ROWSTEP, 0.0, 7.0);
            float bandS = mix(rowBand(floor(rf)), rowBand(min(floor(rf) + 1.0, 7.0)), fract(rf));
            float coneS = smoothstep(-0.02, 0.03, uTree.w * (1.0 - ky) - abs(uv.x - uTree.x)) * smoothstep(-0.03, 0.02, ky) * smoothstep(1.05, 0.95, ky);
            col += col * vec3(1.0, 0.86, 0.6) * coneS * 0.4 * max(bandS * on * smoothstep(grow + 0.06, grow - 0.06, ky * 0.9), boost);
            emit += acc;
        }
        // Kugeln und Lametta glänzen: helle Stellen des Bilds im Baum funkeln mit den Höhen
        float coneM = smoothstep(0.0, 0.01, uTree.w * (1.0 - ky) - abs(uv.x - uTree.x)) * step(0.0, ky) * step(ky, 1.0);
        if (coneM > 0.0) {
            float gl = smoothstep(0.5, 0.85, lumP);
            if (gl > 0.0) {
                float hc = hash12(floor(q * 160.0));
                float tw = 0.5 + 0.5 * sin(t * (2.0 + 5.0 * hc) + hc * 50.0);
                emit += plate * gl * coneM * (0.12 * show + 0.9 * uHighS * tw);
            }
        }
        // Stern: Kern, Hof, vier lange und vier kurze Strahlen (wachsen mit den Höhen); beim Zünden ein Strahlenkranz
        float star = max(uTreeK2.z, uCal), sAge = uTreeK2.w;
        if (star > 0.003 || boost > 0.003 || sAge >= 0.0) {
            vec2 sd = (uv - uTree.xy) * vec2(aspect, 1.0);
            float r = length(sd);
            if (r < 0.34) {
                float a = r > 0.0001 ? atan(sd.y, sd.x) : 0.0;
                float sw = min(1.5, star + 0.7 * boost * step(0.003, uTreeK.x + boost));
                float c4 = abs(cos(a * 2.0 + 0.12 * sin(t * 0.4)));
                float c8 = abs(sin(a * 2.0 + 0.12 * sin(t * 0.4)));
                float ray4 = sq(sq(sq(sq(c4)))), ray8 = sq(sq(sq(c8)));
                float len = 0.03 + 0.07 * uHighS + 0.03 * uBeatPulse * live + 0.07 * boost;
                float far = smoothstep(0.33, 0.14, r);                      // läuft vor dem Rand des Kastens weich aus
                float rays = (ray4 * exp(max(-r / len, -60.0)) + 0.4 * ray8 * exp(max(-r / (len * 0.5), -60.0))) * far;
                emit += GOLD * sw * (gauss(r * r, 0.00011) * 1.6 + gauss(r * r, 0.0026) * (0.3 + 0.45 * uHighS) + rays * (0.55 + 0.8 * uHighS));
                if (sAge >= 0.0) {
                    float k = clamp(sAge / 1.8, 0.0, 1.0);
                    float ring = gauss(sq(r - 0.02 - k * 0.27), 0.0002) * (1.0 - k);
                    float cr = abs(cos(a * 8.0));
                    float crown = sq(sq(cr)) * cr * exp(max(-r / (0.035 + 0.11 * k), -60.0)) * sq(1.0 - k);
                    emit += GOLD * (ring * 0.7 + crown * 1.1) * far;
                }
            }
        }
    }

    // ---- Kaminfeuer in der Öffnung: Glutbett, Flammenzungen (nach oben schneller), Funken ziehen in den Schornstein
    if (inFire) {
        float lean = uFireK.z;
        float edgeX = smoothstep(1.0, 0.86, abs(fp.x));
        // Glutbett: glimmende Kohlen, pulsen langsam und mit dem Bass
        float eb = smoothstep(0.2, 0.02, fp.y) * edgeX * uEmber;
        if (eb > 0.003) {
            float coal = noise(vec2(fp.x * 7.0 + uSeed, fp.y * 26.0));       // einzelne Kohlen
            float pulse = 0.5 + 0.5 * sin(t * (0.6 + 1.5 * coal) + coal * 40.0);
            float breath = noise(vec2(fp.x * 4.0 + t * 0.12, t * 0.33));
            float ember = eb * (0.35 + 0.65 * breath) * (0.35 + 0.65 * smoothstep(0.25, 0.75, coal)) * (0.6 + 0.4 * pulse) * (0.75 + 0.5 * flare + 0.35 * lvl);
            emit += vec3(1.0, 0.3, 0.05) * ember * 0.85 + vec3(1.0, 0.7, 0.3) * sq(ember) * 0.45;
        }
        // Flammen
        float H = 0.1 + 0.8 * lvl + 0.14 * flare;                           // Höhe in Öffnungshöhen
        float yy = fp.y / H;
        if (yy < 1.25) {
            float v = pow(max(fp.y, 0.0), 0.75);                            // nach oben gestreckt = schneller
            float px = fp.x - lean * 0.9 * fp.y * fp.y / max(H, 0.2) * 0.6;
            float n1 = noise(vec2(px * 2.4 + uSeed, v * 3.2 - uFireT * 2.0));
            float n2 = noise(vec2(px * 5.5 - uSeed, v * 7.0 - uFireT * 3.6));
            float n3 = noise(vec2(px * 11.0, v * 13.0 - uFireT * 5.6));
            float turb = n1 * 0.55 + n2 * 0.3 + n3 * 0.15;
            px += (n1 - 0.5) * 0.5 * yy;                                    // die Zungen schlängeln
            float tongue = noise(vec2(fp.x * 3.3 + uSeed * 2.0, uFireT * 0.55)); // einzelne Zungen ragen höher
            float thr = 0.1 + 0.6 * yy / (0.6 + 0.75 * tongue) + 0.42 * sq(px / 0.9);
            float I = clamp((turb - thr) * 3.6, 0.0, 1.0) * (1.0 - 0.3 * clamp(yy, 0.0, 1.0));
            if (I > 0.0) {
                vec3 fc = mix(vec3(0.9, 0.14, 0.02), vec3(1.0, 0.5, 0.07), smoothstep(0.0, 0.4, I));
                fc = mix(fc, vec3(1.0, 0.84, 0.34), smoothstep(0.35, 0.8, I));
                fc = mix(fc, vec3(1.0, 0.97, 0.8), smoothstep(0.75, 1.0, I) * 0.7);
                float fa = smoothstep(0.0, 0.3, I) * edgeX * smoothstep(1.0, 0.9, fp.y) * smoothstep(0.0, 0.1, lvl + 0.04);
                col = mix(col, fc, fa * 0.8);
                emit += fc * fa * (0.35 + 0.25 * flare);
            }
        }
        // Funken steigen aus der Glut und verschwinden im Schornstein (mehr bei großem Feuer)
        float count = 3.0 + 9.0 * lvl, sacc = 0.0;
        for (int i = 0; i < 12; i++) {
            float fi = float(i);
            if (fi >= count) break;
            vec2 h = hash22(vec2(fi * 5.3 + uSeed, fi * 2.9));
            float life = fract(uFireT * (0.16 + 0.14 * h.x) + h.y * 9.0);
            vec2 sp = vec2((h.x - 0.5) * 1.3 + 0.22 * sin(life * 7.0 + fi * 2.0) + lean * life * 0.5,
                           0.05 + life * (0.55 + 0.6 * h.y) * (0.6 + 0.6 * lvl));
            vec2 dd = (fp - sp) * vec2(0.5 * uFire.z * aspect, uFire.w);
            sacc += gauss(dot(dd, dd), 0.0000075) * smoothstep(0.0, 0.1, life) * (1.0 - life) * smoothstep(1.0, 0.85, sp.y);
        }
        emit += vec3(1.0, 0.62, 0.2) * sacc * 1.5;
        // Goldglitzer, wenn der Weihnachtsmann kommt oder geht
        if (uFireK.w > 0.003) {
            float gs = dust(q * 92.0 + 4.0, 0.34, t) + 0.6 * dust(q * 57.0, 0.25, t * 0.7);
            emit += GOLD * gs * uFireK.w * (0.6 + 0.4 * sin(fp.y * 9.0 - t * 6.0)) * 1.4 + GOLD * uFireK.w * 0.07;
        }
    }

    // ---- Funkenstoß beim Drop: Funken fliegen in hohem Bogen aus dem Kamin ins Zimmer
    if (uBurst.x >= 0.0) {
        vec2 bq = (uv - vec2(uFire.x, uFire.y + 0.2 * uFire.w)) * vec2(aspect, 1.0);
        if (abs(bq.x) < 0.55 && bq.y > -0.3 && bq.y < 0.5) {
            float a = uBurst.x, acc = 0.0;
            for (int i = 0; i < 20; i++) {
                float fi = float(i);
                vec2 h = hash22(vec2(fi * 3.7 + uBurst.y, fi * 1.3));
                float h3 = hash12(vec2(fi, uBurst.y));
                float life = 1.3 + 1.4 * h3;
                if (a > life) continue;
                vec2 v = vec2((h.x - 0.38) * 0.5, 0.2 + 0.4 * h.y);
                vec2 pos = vec2((h3 - 0.5) * uFire.z * aspect * 0.7 + 0.015 * sin(a * 5.0 + fi), 0.0) + v * a - vec2(0.0, 0.3 * a * a);
                vec2 dd = bq - pos;
                float k = 1.0 - a / life;
                float d2 = dot(dd, dd);
                acc += (gauss(d2, 0.000018) * (0.65 + 0.35 * sin(a * 22.0 + fi * 3.0)) + gauss(d2, 0.0004) * 0.1) * k;
            }
            emit += vec3(1.0, 0.6, 0.2) * acc * uBurst.z * 1.7;
        }
    }

    // ---- Kerzen: kleine Flamme und warmer Hof, flackern jede für sich
    if (uCanK.x > 0.5 && uv.x > uCanBox.x && uv.x < uCanBox.z && uv.y > uCanBox.y && uv.y < uCanBox.w) {
        for (int i = 0; i < 6; i++) {
            if (float(i) >= uCanK.x) break;
            float on = i < 2 ? uCanK.y : uCanK.z;
            if (on <= 0.01) continue;
            vec2 c = i == 0 ? uCan0.xy : (i == 1 ? uCan0.zw : (i == 2 ? uCan1.xy : (i == 3 ? uCan1.zw : (i == 4 ? uCan2.xy : uCan2.zw))));
            vec2 d = (uv - c) * vec2(aspect, 1.0);
            float fi = float(i);
            float fl = 0.78 + 0.22 * noise(vec2(t * 7.0 + fi * 9.1, 2.0));
            float sway = 0.0018 * sin(t * 5.0 + fi * 2.3) * smoothstep(0.0, 0.02, d.y);
            float flame = gauss(sq((d.x - sway) / 0.0042) + sq((d.y - 0.011) / 0.012), 1.0);
            float halo = gauss(dot(d, d), 0.0032);
            emit += (vec3(1.0, 0.86, 0.52) * flame * 1.5 + (col * 0.9 + 0.03) * vec3(1.0, 0.6, 0.25) * halo * 0.55) * on * fl;
        }
    }
    col += emit;

    // ---- Einmessen (KITT_FIRESIDE_CAL=1): Kamin rot, Fenster blau, Baum grün, Gleis magenta, Geschenke türkis,
    //      Vordergrund grau, Sofa und Plätze gelb, Katze orange, Teller weiß, Weg des Weihnachtsmanns rosa, Kerzen weiß
    if (uCal > 0.5) {
        float e = 0.003;
        col = mix(col, vec3(1.0, 0.2, 0.2), frame(uv, vec4(uFire.x - 0.5 * uFire.z, uFire.y, uFire.x + 0.5 * uFire.z, uFire.y + uFire.w), e, aspect));
        col = mix(col, vec3(0.3, 0.6, 1.0), frame(uv, uWin, e, aspect));
        if (uv.x > uWin.x && uv.x < uWin.z && uv.y > uWin.y && uv.y < uWin.w) col = mix(col, vec3(0.3, 0.6, 1.0), 0.6 * (1.0 - glass));
        float ky = (uv.y - uTree.z) / th;
        float cone = abs(uTree.w * (1.0 - ky) - abs(uv.x - uTree.x)) * aspect;
        col = mix(col, vec3(0.2, 1.0, 0.3), step(cone, e) * step(0.0, ky) * step(ky, 1.0) + step(abs(uv.y - uTree.z), e * 0.5) * step(abs(uv.x - uTree.x), uTree.w));
        vec2 te = (uv - uTrack.xy) / max(uTrack.zw, vec2(0.001));
        col = mix(col, vec3(1.0, 0.2, 1.0), step(abs(length(te) - 1.0), 0.05));
        col = mix(col, vec3(0.2, 1.0, 1.0), frame(uv, uGifts, e, aspect));
        if (uFront.z > uFront.x) col = mix(col, vec3(0.7), frame(uv, uFront, e, aspect));
        float sofaL = step(abs(uv.y - uSofa.y), e * 0.5) * step(abs(uv.x - uSofa.x), uSofa.z * 0.5);
        sofaL += cross2(uv, vec2(uSofa.x + uSeats.x * uSofa.z, uSofa.y), aspect) + cross2(uv, vec2(uSofa.x + uSeats.y * uSofa.z, uSofa.y), aspect)
               + cross2(uv, vec2(uSofa.x + uSeats.z * uSofa.z, uSofa.y), aspect);
        col = mix(col, vec3(1.0, 0.9, 0.2), clamp(sofaL, 0.0, 1.0));
        col = mix(col, vec3(1.0, 0.55, 0.1), clamp(cross2(uv, uCalA.xy, aspect) + cross2(uv, uCalA.zw, aspect), 0.0, 1.0));
        col = mix(col, vec3(1.0), cross2(uv, uCalB.xy, aspect));
        col = mix(col, vec3(1.0, 0.5, 0.7), step(abs(uv.y - uCalB.z), e * 0.5) * step(uFire.x, uv.x) * step(uv.x, uCalB.w));
        for (int i = 0; i < 6; i++) {
            if (float(i) >= uCanK.x) break;
            vec2 c = i == 0 ? uCan0.xy : (i == 1 ? uCan0.zw : (i == 2 ? uCan1.xy : (i == 3 ? uCan1.zw : (i == 4 ? uCan2.xy : uCan2.zw))));
            col = mix(col, vec3(1.0), step(abs(length((uv - c) * vec2(aspect, 1.0)) - 0.012), 0.002));
        }
    }
    // ---- der Drop lässt alles einen Moment wärmer leuchten (weich, kein Blitz); sanfte Vignette, Lichter weich begrenzt
    col *= 1.0 + 0.08 * uGlow;
    col *= 1.0 - 0.2 * sq(length(vUv - 0.5) * 1.25);
    col = col / (1.0 + max(col - 0.88, 0.0) * 0.75);
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
