package com.jack.somdual;

import android.opengl.GLES20;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/** GRAPHICS (0.59; SHADOWS, CLOUD SHADE and WEATHER 0.61): SUN RAYS, GLOW, DEPTH BLUR, LAYER DEPTH, COLOR AND VIGNETTE and the SCREEN LOOK, drawn from the game's
 *  own picture and what each of its pixels is (native/somgfx.inc: ground, overhead, sprite, interface). Plain OpenGL ES 2,
 *  no Android views, so tests/gfx runs this very class on the PC. Gfx.java has the thread and the surface.
 *
 *  Everything soft is worked out at the game's size or less, which costs a phone next to nothing; only FINAL (and SCREEN
 *  after it) runs at the screen's. What is read, the HUD and the windows, is taken from the picture as it is, last of all,
 *  so no effect touches it. Each set of effects has programs of its own with only its own code in them (#define), since one
 *  shader holding everything has come out wrong on the Duo's Adreno before (Portrait of Ruin Dual). */
final class GfxRenderer {
    static final int RAYS = 1, GLOW = 2, BLUR = 4, DEPTH = 8, COLOR = 16, SHADOW = 32, CLOUD = 64, WEATHER = 128;
    static final int HEAD = 32 * 4, MAGIC = 0x31474D53;
    static final int FIELD = 1, MODE7 = 2, RING = 4, FEET = 11 * 4, MORE = 26 * 4;       // where the packet has everyone's feet, 15 ints, and more of each, 12 bits

    /** The effects on (bits above), and the look: 0 off, 1 LCD grid, 2 CRT curved, 3 CRT flat. */
    int fx, screen;
    /** What the weather is, for WEATHER. */
    GfxWeather weather = GfxWeather.NOW;

    private static final String PRE = "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\nvarying vec2 vUv;\nuniform vec2 uT;\n";
    private static final String VS = "attribute vec2 aPos;\nvarying vec2 vUv;\nuniform float uFlip;\nvoid main(){ vUv = vec2(aPos.x * .5 + .5, aPos.y * uFlip * .5 + .5); gl_Position = vec4(aPos, 0., 1.); }\n";
    /** What a pixel is: 0 backdrop, 1 ground, 2 overhead, 3 sprite, 4 interface, 5 water and other see-through tiles; .5 more where the sub screen shows through. .5 itself (0.62) is a painted sky and the land far under it. Its lowest four bits (0.65) are not of that: whose a sprite's pixel is, the record + 1. */
    private static final String KIND = "uniform sampler2D uC;\nfloat kind(vec2 p){ return floor((texture2D(uC, p).r * 255. + .5) / 16.) * .5; }\n";

    /** Half size: overhead, sprites and open sky/ground as coverage, for shadows and for the light's way down. */
    private static final String MASK = PRE + KIND +
        "vec4 one(vec2 p){ float k = floor(kind(p)); return vec4(k == 2. ? 1. : 0., k == 3. ? 1. : 0., k == 2. ? 0. : 1., 1.); }\n" +
        "void main(){ vec2 h = uT * .5; gl_FragColor = (one(vUv + vec2(-h.x, -h.y)) + one(vUv + vec2(h.x, -h.y)) + one(vUv + vec2(-h.x, h.y)) + one(vUv + h)) * .25; }\n";

    /** Half size: the colours of the overhead tiles (or of the ground), each weighed by how much of it is there. */
    private static final String COAT = PRE + KIND + "uniform sampler2D uA;\nuniform float uK;\n" +
        "vec4 one(vec2 p){ return floor(kind(p)) == uK ? vec4(texture2D(uA, p).rgb, 1.) : vec4(0.); }\n" +
        "void main(){ vec2 h = uT * .5; gl_FragColor = (one(vUv + vec2(-h.x, -h.y)) + one(vUv + vec2(h.x, -h.y)) + one(vUv + vec2(-h.x, h.y)) + one(vUv + h)) * .25; }\n";

    /** Half size (0.61, SHADOWS): each figure's own shape laid on the ground from its feet, away from the light at the upper left; under no sun a soft spot under it. Whoever walks off the top or the left, where the shape can't be read any more, loses it over their last steps (0.62). uF: the feet's place and how far the figure reaches left and right. uE (0.64): the soft spot, its middle from there and its half width, and how much of a shadow there is; (0.65) the record + 1, whose own pixels alone the shape is made of, and as its fraction how much of the shape there is, .9 all of it: none for whoever is in the air, whose shadow is the oval under them. */
    private static final String CAST = PRE + KIND + "uniform vec4 uP, uK, uF[15], uE[15];\nfloat whose(vec2 p){ return mod(floor(texture2D(uC, p).r * 255. + .5), 16.); }\n" +
        "float one(vec2 g, vec4 f, vec4 u){ if (u.z < .01) return 0.; vec2 d = g - f.xy; float tall = 40. + max(0., f.z + f.w - 34.) * .5, h = d.y / .40; vec2 e = vec2(d.x - u.x, d.y) / (vec2(1., .45) * u.y);\n" +
        " float o = (1. - smoothstep(.35, 1., dot(e, e))) * uK.y, edge = clamp((f.x + f.w - 6.) / 14., 0., 1.) * clamp((f.y - 2.) / 12., 0., 1.) * u.z; o *= edge; if (h < -3. || h > tall || uK.x * fract(u.w) < .01) return o; vec2 q = vec2(g.x - h * .62, f.y - h); if (q.x < f.x - f.z - 1. || q.x > f.x + f.w + 1.) return o;\n" +
        " return max(o, (abs(whose(q / uP.zw) - floor(u.w)) < .5 ? 1. : 0.) * (1. - max(h, 0.) / tall * .52) * uK.x * edge * min(fract(u.w) / .9, 1.)); }\n" +
        "void main(){ vec2 g = vUv * uP.zw; float s = 0.; for (int i = 0; i < 15; i++) s = max(s, one(g, uF[i], uE[i])); gl_FragColor = vec4(s, s, s, 1.); }\n";

    /** Noise that comes round every 64 cells, so what drifts can go on for hours with small numbers (uO and the like: how far each layer has gone, in cells). */
    private static final String HASH = "float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }\n" +
        "float h64(vec2 p){ return h1(mod(p, 64.)); }\n" +
        "float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h64(i), h64(i + vec2(1., 0.)), f.x), mix(h64(i + vec2(0., 1.)), h64(i + 1.), f.x), f.y); }\n";
    /** Half size (0.61, CLOUD SHADE): the shade of clouds over the land, fixed to the map and drifting. */
    private static final String SKY = PRE + HASH + "uniform vec4 uP;\nuniform vec2 uO;\n" +
        "void main(){ vec2 a = (vUv * uP.zw + uP.xy) / 150. + uO; float c = vn(a) * .56 + vn(a * 2. + 7.37) * .29 + vn(a * 4. + 3.61) * .15; gl_FragColor = vec4(smoothstep(.47, .68, c), 0., 0., 1.); }\n";

    /** What is in the air (0.61, WEATHER), over the finished light, one kind a program (AIR: GfxWeather's numbers). uW: how much, the time; uO, uQ: how far its layers have gone. */
    private static final String IN_AIR = HASH + "uniform vec4 uP, uO;\nuniform vec2 uW, uQ;\n" +
        "#if AIR == 1\n" +
        "float dots(vec2 p, float s, float r, float some){ vec2 i = floor(p), o = vec2(h64(i), h64(i + 17.)); return smoothstep(r, r * .30, length(p - i - (.2 + .6 * o)) * s) * step(some, h64(i + 5.)); }\n" +
        "vec3 air(vec3 c, vec2 g, float k){ vec2 w = g + uP.xy; float T = uW.y, a = dots((w + vec2(5. * sin(T * .8 + g.y * .03), 0.)) / 25. + uO.xy, 25., 1.7, .30) * .95 + dots((w * 1.12 + vec2(7. * sin(T * .6 + g.y * .02), 0.)) / 47. + uO.zw, 47., 2.7, .30) * .95 + dots(w * 1.35 / 120. + uQ, 120., 5.5, .40) * .55;\n" +
        " return mix(c * mix(vec3(1.), vec3(.86, .90, .97), uW.x), vec3(.97, .985, 1.), min(a, 1.) * uW.x); }\n" +
        "#elif AIR == 2 || AIR == 3\n" +
        // every rate here goes evenly into the clock's round (draw()'s time), so nothing jumps as it starts again
        "vec2 leaf(vec2 p, float s, float some){ vec2 i = floor(p), o = vec2(h64(i), h64(i + 17.)); vec2 d = (p - i - (.22 + .56 * o)) * s; float t = o.x * 6.28 + uW.y * (1.1 + floor(o.y * 100.) * .01), c = cos(t), n = sin(t);\n" +
        " d = vec2(c * d.x + n * d.y, c * d.y - n * d.x) / vec2(3.0, 1.0 + 1.0 * abs(sin(t * 1.7 + o.y * 5.))); return vec2(smoothstep(1.1, .72, dot(d, d)) * step(some, h64(i + 5.)), o.y); }\n" +
        "vec3 air(vec3 c, vec2 g, float k){ vec2 w = g + uP.xy; float v = 9. * sin(uW.y * .9 + g.y * .025); vec2 a = leaf((w + vec2(v, 0.)) / 56. + uO.xy, 56., .30), b = leaf((w * 1.2 + vec2(v * 1.6, 0.)) / 90. + uO.zw, 90., .35);\n" +
        "#if AIR == 2\n vec3 p = mix(vec3(1., .72, .82), vec3(1., .88, .93), a.y), q = vec3(1., .80, .88);\n#else\n vec3 p = mix(vec3(.80, .42, .12), vec3(.93, .70, .20), a.y), q = mix(vec3(.72, .30, .10), vec3(.90, .62, .18), b.y);\n#endif\n" +
        " return mix(mix(c, p, a.x * uW.x), q, b.x * uW.x * .92); }\n" +
        "#elif AIR == 4\n" +
        "vec3 air(vec3 c, vec2 g, float k){ vec2 w = g + uP.xy; float a = vn(vec2(w.x / 95., w.y / 5.5 + sin(w.x * .012 + uW.y) * .8) + uO.xy), b = vn(vec2(w.x / 42., w.y / 3.2) + uO.zw), n = vn(w / 130. + uQ);\n" +
        " return mix(c, vec3(.93, .80, .57), (smoothstep(.60, .92, a) * .20 + smoothstep(.70, .95, b) * .14 + smoothstep(.35, .85, n) * .06) * uW.x); }\n" +
        "#else\n" +
        "float drop(vec2 p, float s, float some){ p.y += h64(vec2(floor(p.x), 3.)) * 9.; vec2 i = floor(p), f = p - i; return smoothstep(.75, .2, abs(f.x - .5) * s) * smoothstep(0., .22, f.y) * smoothstep(.26, .24, f.y) * step(some, h64(i)); }\n" +
        "vec3 air(vec3 c, vec2 g, float k){ vec2 w = g + uP.xy, v = w * 1.3 + vec2(31., 0.); c *= mix(vec3(1.), vec3(.70, .78, .92), uW.x);\n" +
        " float a = drop(vec2(w.x + w.y * .20, w.y) / vec2(7., 60.) + uO.xy, 7., .62) * .48 + drop(vec2(v.x + v.y * .20, v.y) / vec2(13., 88.) + uO.zw, 13., .60) * .42;\n" +
        // drops that land: rings on the ground and on water, not on roofs and people
        " if (k == 1. || k == 5.) { vec2 p = w / 21., i = floor(p); float t = uW.y * 2.5 + h64(i) * 7., z = fract(t), n = mod(floor(t), 68.); vec2 o = .25 + .5 * vec2(h64(i + n), h64(i + 9. + n)), d = (p - i - o) * 21. * vec2(1., 1.9);\n" +
        "  a += smoothstep(1.1, .3, abs(length(d) - z * 5.)) * (1. - z) * step(.55, h64(i + n + 3.)) * .38; }\n" +
        " return mix(c, vec3(.82, .90, 1.), min(a, 1.) * uW.x); }\n" +
        "#endif\n";
    /** How far each kind's layers go in a second, in their own cells: uO's two, uQ. The rain's cells lean as its streaks do, so down along them is all there is to it (0.61 had them go across too, which came to straight down: its streaks slid sideways). */
    private static final float[][] DRIFT = { null,
        { 7 / 25f, -20 / 25f, 12 / 47f, -34 / 47f, 22 / 120f, -58 / 120f },
        { 14 / 56f, -17 / 56f, 14 * 1.6f / 90, -17 * 1.6f / 90, 0, 0 }, { 14 / 56f, -17 / 56f, 14 * 1.6f / 90, -17 * 1.6f / 90, 0, 0 },
        { -1.55f, 0, -2.6f, 0, -.35f, .03f },
        { 0, -430 / 60f, 0, -560 / 88f, 0, 0 } };

    /** The game's size: the picture less the interface (its place empty: alpha 0), with LAYER DEPTH's shadows, SHADOWS and CLOUD SHADE. */
    private static final String SCENE = PRE + KIND +
        "uniform sampler2D uA;\n#ifdef DEPTH\nuniform sampler2D uM, uO, uN;\nuniform float uD;\n#endif\n#ifdef SHADOW\nuniform sampler2D uX;\nuniform float uXs;\n#endif\n#ifdef CLOUD\nuniform sampler2D uY;\nuniform float uYs;\n#endif\n" +
        "void main(){ float q = kind(vUv), k = floor(q); vec3 c = texture2D(uA, vUv).rgb; if (k == 4.) { gl_FragColor = vec4(0.); return; }\n" +
        "#ifdef DEPTH\n" +
        " vec4 o = texture2D(uO, vUv - vec2(3.5, 5.) * uT), n = texture2D(uN, vUv); float near = texture2D(uM, vUv - vec2(2., 2.5) * uT).g;\n" +
        // a wall or a fence made of both kinds of tile goes on with the same colours: no edge there, no shadow
        " float over = o.a * smoothstep(.12, .27, length(o.rgb / max(o.a, .02) - n.rgb / max(n.a, .02))), s = 0.;\n" +
        " if (k == 1.) s = 1. - (1. - .58 * over) * (1. - .45 * near); else if (k == 3.) s = .22 * o.a;\n" +
        " c *= mix(vec3(1.), mix(vec3(1.), vec3(.30, .26, .46), s), uD);\n" +
        " if (k == 2.) { float up = 1. - texture2D(uM, vUv + vec2(2., 3.) * uT).r; c *= 1. + uD * (.05 - .10 * up); }\n" +
        "#endif\n#ifdef SHADOW\n if (k == 1. || k == 5.) c *= mix(vec3(1.), vec3(.30, .29, .48), texture2D(uX, vUv).r * uXs * (k == 5. ? .45 : 1.));\n" +
        // on the land here, not on a painted sky
        "#endif\n#ifdef CLOUD\n if (q != .5) c *= mix(vec3(1.), vec3(.56, .62, .78), texture2D(uY, vUv).r * uYs);\n" +
        "#endif\n gl_FragColor = vec4(c, 1.); }\n";

    /** Half the source's size, alpha carried along (the interface's place weighs nothing). */
    private static final String HALF = PRE + "uniform sampler2D uA;\n" +
        "void main(){ vec2 h = uT * .5; gl_FragColor = (texture2D(uA, vUv + vec2(-h.x, -h.y)) + texture2D(uA, vUv + vec2(h.x, -h.y)) + texture2D(uA, vUv + vec2(-h.x, h.y)) + texture2D(uA, vUv + h)) * .25; }\n";
    /** One way of a Gaussian, 9 texels as 5 reads between texels. */
    private static final String SOFT = PRE + "uniform sampler2D uA;\nuniform vec2 uDir;\n" +
        "void main(){ vec2 a = uDir * 1.3846, b = uDir * 3.2308; gl_FragColor = texture2D(uA, vUv) * .22703 + (texture2D(uA, vUv + a) + texture2D(uA, vUv - a)) * .31622 + (texture2D(uA, vUv + b) + texture2D(uA, vUv - b)) * .07027; }\n";

    /** Half size: what shines. Bright against what is round it, so snow or a white wall doesn't: sprites most (magic, sparks), fire and lamps next, water a little. */
    private static final String EMIT = PRE + KIND + "uniform sampler2D uA, uW;\n" +
        "vec3 one(vec2 p, float r){ vec4 c = texture2D(uA, p); float k = kind(p), f = floor(k), hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));\n" +
        " float g = f == 3. ? (k > f ? 1.25 : .55) : f == 5. ? .45 : f == 0. ? 0. : .34, l = dot(c.rgb, vec3(.30, .59, .11)) * .55 + hi * .45;\n" +
        " float e = smoothstep(.20, .62, l - r * .80) * smoothstep(.50, .86, hi) * (.70 + .30 * (hi - lo) / max(hi, .01)) * g;\n" +
        // the game's flames: red at its fullest with no blue, in whatever layer they burn
        " e = max(e, (k == 3. ? .40 : 1.1) * smoothstep(.90, 1., c.r) * smoothstep(.115, .05, c.b)); return c.rgb * (e * c.a); }\n" +
        "void main(){ vec2 h = uT * .5; vec4 w = texture2D(uW, vUv); float r = dot(w.rgb, vec3(.30, .59, .11)) / max(w.a, .05);\n" +
        " gl_FragColor = vec4((one(vUv + vec2(-h.x, -h.y), r) + one(vUv + vec2(h.x, -h.y), r) + one(vUv + vec2(-h.x, h.y), r) + one(vUv + h, r)) * .25, 1.); }\n";

    /** Half size: shafts of light from the upper left, moving with the map and slowly by themselves, thinner where treetops and roofs stand in their way. */
    private static final String SHAFT = PRE + "uniform sampler2D uM, uA;\nuniform vec4 uP;\nuniform float uTime;\nfloat lum(vec2 p){ return dot(texture2D(uA, p).rgb, vec3(.30, .59, .11)); }\n" +
        "float hump(float x){ float s = .5 + .5 * sin(x); return s * s * s; }\n" +
        "void main(){ vec2 g = vUv * uP.zw; float open = 0., sum = 0.;\n" +
        " for (int i = 0; i < 10; i++) { float t = float(i) + .5, w = 1. - t * .06; vec2 p = (g - vec2(4.6, 8.4) * t) / uP.zw; open += w * (p.y < 0. ? .8 : texture2D(uM, p).b); sum += w; }\n" +
        " open /= sum; float x = (g.x + uP.x) * .877 - (g.y + uP.y) * .480;\n" +
        " float a = hump(x * .0470 + uTime * .11) * .70 + hump(x * .1130 - uTime * .17 + 1.7) * .34 + hump(x * .0230 + uTime * .05 + 4.) * .42;\n" +
        " a *= .55 + .45 * hump(x * .0072 - uTime * .031); vec2 q = 5. / uP.zw; a *= smoothstep(.17, .30, max(max(lum(vUv + q), lum(vUv - q)), max(lum(vUv + vec2(q.x, -q.y)), lum(vUv + vec2(-q.x, q.y)))));\n" +
        " gl_FragColor = vec4(vec3(a * (.30 + .70 * open * open) * (1. - .42 * vUv.y)), 1.); }\n";

    private static final String FINAL = PRE + KIND +
        "uniform sampler2D uA, uS;\nuniform vec2 uG;\n" +
        "#ifdef BLUR\nuniform sampler2D uB1, uB2;\nuniform vec3 uF;\n#endif\n#ifdef GLOW\nuniform sampler2D uL1, uL2;\nuniform float uL;\n#endif\n#ifdef RAYS\nuniform sampler2D uR;\nuniform vec4 uSun;\nuniform float uDay;\n#endif\n#ifdef COLOR\nuniform float uV;\n#endif\n#ifdef AIR\n" + IN_AIR + "#endif\n" +
        "void main(){ vec2 p = (floor(vUv * uG) + .5) / uG; float q0 = kind(p), k = floor(q0); if (k == 4.) { gl_FragColor = vec4(texture2D(uA, vUv).rgb, 1.); return; }\n" +
        " vec3 c = texture2D(uS, p).rgb;\n" +
        "#ifdef BLUR\n" +
        " float d = abs(vUv.y - uF.x), a = smoothstep(.25, .68, d) * uF.y * (k == 3. ? .28 : 1.); vec4 b1 = texture2D(uB1, vUv), b2 = texture2D(uB2, vUv);\n" +
        " vec3 s1 = b1.rgb / max(b1.a, .02), s2 = b2.rgb / max(b2.a, .02); c = a < .5 ? mix(c, s1, a * 2.) : mix(s1, s2, (a - .5) * .50);\n" +
        "#endif\n#ifdef RAYS\n" +
        " float r = texture2D(uR, vUv).r, y0 = dot(c, vec3(.30, .59, .11)); c *= 1. - .15 * uDay * smoothstep(.25, .60, y0) * min(uSun.a, 1.) * (1. - min(r * 1.6, 1.)); r *= uSun.a * mix(1., .40, smoothstep(.40, .80, y0)); if (q0 == 0.) r *= smoothstep(.22, .42, y0);\n" +
        " c = c * (1. + .44 * r); c = 1. - (1. - min(c, 1.)) * (1. - uSun.rgb * r * .22);\n" +
        "#endif\n#ifdef GLOW\n" +
        " vec3 l = texture2D(uL1, vUv).rgb * .50 + max(texture2D(uL2, vUv).rgb - .030, 0.) * 2.05; c = 1. - (1. - min(c, 1.)) * (1. - min(l * uL, 1.));\n" +
        // nothing falls through the plain black round a place
        "#endif\n#ifdef AIR\n" +
        // a painted sky clouds over in the rain, and the land under it, which is darker, only loses some of its colour
        "#if AIR == 5\n if (q0 == .5) { float g0 = dot(c, vec3(.30, .59, .11)), up = smoothstep(.24, .46, g0); c = mix(c, vec3(mix(g0, .50, .45 * up)) * vec3(.95, .98, 1.03), mix(.35, .80, up) * uW.x); }\n#endif\n" +
        " if (k != 0. || dot(texture2D(uA, p).rgb, vec3(1.)) > .06) c = min(air(min(c, 1.), vUv * uP.zw, k), 1.);\n" +
        "#endif\n#ifdef COLOR\n" +
        " float y = dot(c, vec3(.30, .59, .11)); float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b)); c = mix(vec3(y), c, 1. + .17 - .13 * smoothstep(.35, .85, hi - lo)); c = clamp(c, 0., 1.); c = mix(c, c * c * (3. - 2. * c), .30); c *= mix(vec3(.97, .985, 1.05), vec3(1.035, 1.01, .955), y * (1. - smoothstep(.62, .92, y) * .62));\n" +
        " vec2 q = (vUv - .5) * vec2(1.05, 1.); c *= 1. - uV * smoothstep(.16, .56, dot(q, q));\n" +
        "#endif\n gl_FragColor = vec4(clamp(c, 0., 1.), 1.); }\n";

    /** The screen look over the finished picture: the family's (Aria of Sorrow Dual 0.8), and the pages' screen.js has this very text (tests/gfx/screen_same.py).
     *  Each screen pixel gets the share of the LCD's dark line that falls inside it (dark: the line's sum up to there). Asking only whether the
     *  pixel's middle lies in the line loses lines wherever the scale isn't a whole number. As cells near 3 screen pixels the line moves half a
     *  screen pixel into its cell, or two pixels would share it and it would pale. A CRT's line is wider where the picture is bright but carries no
     *  more light for that (.42 / w), or pale patches glare and dark ones sink. tests/gfx/look_light.py measures both, patch by patch and line by
     *  line. */
    static final String SCREEN =
        "uniform sampler2D uA;\nuniform vec4 uS;\nuniform vec3 uK;\n" +
        "vec3 row(vec2 g){ float x = floor(g.x), p = g.x - x - .5, y = (floor(g.y) + .5) / uS.y; vec3 w = exp(-4.3 * vec3((p + 1.) * (p + 1.), p * p, (p - 1.) * (p - 1.)));\n" +
        " vec3 a = texture2D(uA, vec2((x - .5) / uS.x, y)).rgb, b = texture2D(uA, vec2((x + .5) / uS.x, y)).rgb, c = texture2D(uA, vec2((x + 1.5) / uS.x, y)).rgb; return (a * a * w.x + b * b * w.y + c * c * w.z) / (w.x + w.y + w.z); }\n" +
        "vec2 dark(vec2 e){ vec2 m = min(abs(e), vec2(.16667)); return sign(e) * (m - 3. * m * m); }\n" +
        "vec3 beam(vec3 c, float p){ float w = .30 + .22 * sqrt(dot(c, vec3(.3, .59, .11))); return c * exp(-p * p / (w * w)) * (.42 / w); }\n" +
        "void main(){ vec2 c = vUv * 2. - 1., b = c * (1. + uK.y * vec2(.028, .045) * c.yx * c.yx), g = (b * .5 + .5) * uS.xy, f = fract(g); vec3 d;\n" +
        " if (uK.x < 1.5) { d = texture2D(uA, vUv).rgb; d *= d; vec2 h = uS.xy / uS.zw, e = f - h * .5 * clamp((h - .2) * 10., 0., 1.), l; e -= step(.5, e); l = (dark(e + h * .5) - dark(e - h * .5)) / h;\n" +
        "  float k = 17.4 / (1. + 2.9 * h.x * h.x); vec3 s = abs(f.x - vec3(.1667, .5, .8333)); s = min(s, 1. - s); s = sqrt(k / 17.4) * exp(-s * s * k);\n" +
        "  d *= mix(vec3(1.), (.64 + .86 * s) * (1. - .38 * l.x) * (1. - .55 * l.y) * 1.17, uK.z);\n" +
        " } else { vec3 a = row(g); float p = f.y - .5, q = p < 0. ? -1. : 1.; vec3 t = beam(a, p) + beam(row(g + vec2(0., q)), p - q);\n" +
        "  float m = mod(floor(vUv.x * uS.z * .5), 3.); t *= (vec3(.78) + .52 * vec3(m < .5, m > .5 && m < 1.5, m > 1.5)) * 1.41; d = mix(a, t, uK.z);\n" +
        "  d *= 1. - .24 * clamp(dot(c, c) - .6, 0., 1.) * uK.y; vec2 o = abs(b); d *= step(max(o.x, o.y), 1.); }\n" +
        " gl_FragColor = vec4(sqrt(min(d, 1.)), 1.); }\n";

    static final class Target { int tex, fb, w, h; }
    static final class Prog { int id; final java.util.HashMap<String, Integer> u = new java.util.HashMap<String, Integer>(); }

    private final java.util.HashMap<String, Prog> progs = new java.util.HashMap<String, Prog>();
    private Prog cur;
    private int quad, tPic, tCls, picW, picH, W, H;
    private Target mask, maskT, coat, bare, scene, half, soft1, soft2, softT, wide, wideT, emit, emitT, glow2, glow2T, ray, rayT, cast, castT, sky, whole;
    private int madeFor = -1;                       // the effects the targets were made for
    private float focus = .5f, blurOn, sunOn, light, day, time;
    private boolean fresh = true;
    private final int[] one = new int[1];

    /** A packet for a picture that came without one (only a screen look on, or the first after an effect goes on): all of it left as it is. It doesn't know the map (-1), so what is known of the light and the weather stays. */
    static void plain(ByteBuffer pack, int w, int h) {
        pack.order(ByteOrder.nativeOrder()); pack.clear();
        for (int i = 0; i < HEAD; i += 4) pack.putInt(i, 0);
        pack.putInt(0, MAGIC); pack.putInt(4, w); pack.putInt(8, h); pack.putInt(16, -1); pack.putInt(28, -1);
        for (int i = 0, n = w * h; i < n; i++) pack.put(HEAD + i, (byte) (4 << 5));
    }

    /** A context of ours is current, with nothing made in it yet. */
    void start() {
        progs.clear(); cur = null; mask = maskT = coat = bare = scene = half = soft1 = soft2 = softT = wide = wideT = emit = emitT = glow2 = glow2T = ray = rayT = cast = castT = sky = whole = null; madeFor = -1; picW = picH = W = H = 0; fresh = true;
        GLES20.glDisable(GLES20.GL_BLEND); GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        FloatBuffer f = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer(); f.put(new float[] { -1, -1, 1, -1, -1, 1, 1, 1 }).position(0);
        GLES20.glGenBuffers(1, one, 0); quad = one[0];
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, quad); GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER, 32, f, GLES20.GL_STATIC_DRAW);
        GLES20.glEnableVertexAttribArray(0); GLES20.glVertexAttribPointer(0, 2, GLES20.GL_FLOAT, false, 0, 0);
        tPic = texture(false); tCls = texture(false);
    }

    /** Draws a frame into the surface, vw x vh: its packet (som_gfx) and its picture, pw x ph RGB565 as the core gave it (rows of twice the game's pixels where they are doubled). dt in seconds. */
    void draw(ByteBuffer pack, ByteBuffer pic, int pw, int ph, int vw, int vh, float dt) {
        pack.order(ByteOrder.nativeOrder());
        int w = pack.getInt(4), h = pack.getInt(8), flags = pack.getInt(12), map = pack.getInt(16);
        if (pack.getInt(0) != MAGIC || w <= 0 || h != ph || pw % w != 0) throw new IllegalStateException("packet " + w + "x" + h + " for " + pw + "x" + ph);
        boolean field = (flags & FIELD) != 0;
        int on = fx;
        if (!field) on &= (flags & MODE7) != 0 ? GLOW | COLOR : 0;            // a title, a menu of the game's own: as they are

        // The map's number changes as the party steps on a door, the old room still in full view: its light stays until the
        // game's own dark, behind which the new one's is simply there. A state loaded has no dark (anew()); a change that
        // never goes dark eases over after 3 s. A picture with no packet of its own (plain()) says nothing of the map: all that
        // is known waits, and the next that does say is believed at once.
        boolean says = map >= 0; float go = says ? dt : 0;
        if (says && map != lastMap) {
            if (lastMap < 0 || !said || pack.getInt(32) <= 12) { lastMap = map; fresh = true; waited = 0; }
            else if ((waited += dt) > 3) { lastMap = map; waited = 0; }
        } else if (says) waited = 0;
        said = says;
        // The picture's place on the map, for what is fixed to the ground. On a map that goes round (the cannons' woods, the
        // desert, the Goblin Village) it starts again at the seam while the picture just goes on: so does the place here, less
        // what it has jumped.
        int px = pack.getInt(20), py = pack.getInt(24);
        if (field) {
            if (fresh) { slipX = slipY = stepX = stepY = 0; }
            else {
                if (Math.abs(px - wasX) > SEAM) slipX += px - wasX - stepX; else stepX = px - wasX;
                if (Math.abs(py - wasY) > SEAM) slipY += py - wasY - stepY; else stepY = py - wasY;
            }
            wasX = px; wasY = py;
        }
        float gx = px - slipX, gy = py - slipY;
        // what changes slowly: the middle of the focus, the effects coming and going, the sun with the scene's own light
        float ease = fresh ? 1 : 1 - (float) Math.exp(-go * 5), slow = fresh ? 1 : 1 - (float) Math.exp(-go * 2.2f), soon = 1 - (float) Math.exp(-go * 18), quick = 1 - (float) Math.exp(-go * 40), some = 1 - (float) Math.exp(-go * 10);
        if (fresh) cast0 = 0;
        int fy = pack.getInt(28); float want = fy < 0 ? .5f : Math.max(.36f, Math.min(.64f, (fy + .5f) / h));
        focus += (want - focus) * slow;
        float lit = Math.max(0, Math.min(1, (pack.getInt(32) - 14) / 60f));
        light += (lit - light) * (fresh ? 1 : 1 - (float) Math.exp(-go * 14));
        float bright = Math.max(0, Math.min(1, (pack.getInt(32) - 88) / 80f)); day += (bright - day) * slow;
        int sun = field ? GfxMaps.sun(lastMap) : 0;
        blurOn += ((field ? 1 : 0) - blurOn) * ease; sunOn += ((sun != 0 ? 1 : 0) - sunOn) * ease;
        if (sun == 0) { if (sunOn < .02f) on &= ~RAYS; } else lastSun = sun;
        time += dt; if (time > 6283.2f) time -= 6283.2f;                     // a thousand turns: every rate in the shaders is so many hundredths, so nothing jumps there
        // WEATHER and CLOUD SHADE come and go as the light does: at once behind the game's own dark, else softly; none on a picture faded to black or white
        int air = field ? weather.at(lastMap) : airOf; float white = Math.max(0, Math.min(1, (228 - pack.getInt(32)) / 24f));
        if (air != airOf && (fresh || airOn < .02f)) { airOf = air; airOn = fresh ? 1 : 0; java.util.Arrays.fill(gone, 0, 6, 0); }
        airOn += ((air == airOf && air != 0 ? 1 : 0) - airOn) * ease;
        if (airOf == 0 || !field) on &= ~WEATHER;
        boolean rains = air == GfxWeather.RAIN && (fx & WEATHER) != 0; dryOn += ((rains ? 0 : 1) - dryOn) * ease;
        cloudOn += ((field && !rains && GfxMaps.clouds(lastMap) ? 1 : 0) - cloudOn) * ease; if (cloudOn < .02f) on &= ~CLOUD;
        if (airOf != 0) for (int i = 0; i < 6; i++) gone[i] = round(gone[i] + DRIFT[airOf][i] * dt);
        gone[6] = round(gone[6] + .060f * dt); gone[7] = round(gone[7] + .022f * dt);
        if (says) fresh = false;

        size(w, h, on);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glPixelStorei(GLES20.GL_UNPACK_ALIGNMENT, 1);
        pic.position(0);
        bind(0, tPic);
        if (picW != pw || picH != ph) { GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_RGB, pw, ph, 0, GLES20.GL_RGB, GLES20.GL_UNSIGNED_SHORT_5_6_5, pic); }
        else GLES20.glTexSubImage2D(GLES20.GL_TEXTURE_2D, 0, 0, 0, pw, ph, GLES20.GL_RGB, GLES20.GL_UNSIGNED_SHORT_5_6_5, pic);
        pack.position(HEAD);
        bind(0, tCls);
        if (picW != pw || picH != ph || W != w || H != h) GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_LUMINANCE, w, h, 0, GLES20.GL_LUMINANCE, GLES20.GL_UNSIGNED_BYTE, pack);
        else GLES20.glTexSubImage2D(GLES20.GL_TEXTURE_2D, 0, 0, 0, w, h, GLES20.GL_LUMINANCE, GLES20.GL_UNSIGNED_BYTE, pack);
        pack.position(0);
        picW = pw; picH = ph; W = w; H = h;

        if ((on & (DEPTH | RAYS)) != 0) {
            use("mask", MASK, 0); tex("uC", 0, tCls); set("uT", 1f / w, 1f / h); into(mask); quad();
            soft(mask, maskT, mask, 1f);
        }
        if ((on & DEPTH) != 0) {
            use("coat", COAT, 0); tex("uC", 0, tCls); tex("uA", 1, tPic); set("uT", 1f / w, 1f / h);
            set("uK", 2f); into(coat); quad(); set("uK", 1f); into(bare); quad();
            soft(coat, maskT, coat, 1f); soft(bare, maskT, bare, 1.2f);
        }
        if ((on & SHADOW) != 0) {
            use("cast", CAST, 0); tex("uC", 0, tCls); set("uP", 0, 0, w, h);
            float s = sunOn * dryOn; set("uK", s, .75f - .20f * s, 0, 0);
            int who = flags >> 8 & 0x7FFF;
            for (int i = 0, k = -1; i < 15; i++) {
                int f = pack.getInt(FEET + i * 4), m = (int) (pack.getLong(MORE + i / 5 * 8) >> i % 5 * 12);
                foot[i * 4] = (f & 2047) - 512; foot[i * 4 + 1] = (f >> 11 & 1023) - 256; foot[i * 4 + 2] = (f >> 21 & 31) * 2; foot[i * 4 + 3] = (f >> 26 & 31) * 2;
                spots[i * 4 + 2] = 0; if (f == 0) continue;
                do k++; while (k < 14 && (who >> k & 1) == 0);
                float mid = (m & 31) * 2 - 32, half = Math.max(8, Math.min(34, (m >> 5 & 15) * 2 + 4)) + 1, much = (m >> 9 & 7) / 7f, had = spot[k * 4 + 2], lies = f < 0 ? 0 : 1, lay = spot[k * 4 + 3];
                if ((cast0 >> k & 1) == 0) { spot[k * 4] = mid; spot[k * 4 + 1] = half; spot[k * 4 + 2] = much; spot[k * 4 + 3] = lies; lag[k] = 0; }
                else {      // for whoever was there in the last picture, where the feet touch the ground: eased over a few, so a step or a turn on the spot moves the shadow and never flicks it
                    if (much > 0) { spot[k * 4] += (mid - spot[k * 4]) * soon; spot[k * 4 + 1] += (half - spot[k * 4 + 1]) * soon; }   // on its way out it stays as it was
                    spot[k * 4 + 3] += (lies - lay) * (lies < lay ? quick : soon);     // the long shadow goes as they leave the ground, and comes back as they land
                    // how much of a shadow: less within a few pictures; more only when it has been so for .15 s (at once in the game's own fades, for the doors): a swing behind a fence shows the feet between its posts for a moment at a time
                    lag[k] = much > had ? lag[k] + go : 0; spot[k * 4 + 2] += (much - had) * (much < had || pack.getInt(36) < 15 ? quick : lag[k] > .15f ? some : 0);
                }
                System.arraycopy(spot, k * 4, spots, i * 4, 3); spots[i * 4 + 3] = k + 1 + spot[k * 4 + 3] * .9f;
            }
            cast0 = who;
            GLES20.glUniform4fv(at("uF"), 15, foot, 0); GLES20.glUniform4fv(at("uE"), 15, spots, 0);
            into(cast); quad(); soft(cast, castT, cast, .45f);
        } else cast0 = 0;
        if ((on & CLOUD) != 0) { use("sky", SKY, 0); set("uP", gx, gy, w, h); set("uO", gone[6], gone[7]); into(sky); quad(); }
        use("scene", SCENE, on & (DEPTH | SHADOW | CLOUD)); tex("uC", 0, tCls); tex("uA", 1, tPic); set("uT", 1f / w, 1f / h);
        if ((on & DEPTH) != 0) { tex("uM", 2, mask.tex); tex("uO", 3, coat.tex); tex("uN", 4, bare.tex); set("uD", white); }
        if ((on & SHADOW) != 0) { tex("uX", 5, cast.tex); set("uXs", .78f * white); }
        if ((on & CLOUD) != 0) { tex("uY", 6, sky.tex); set("uYs", (GfxMaps.air(lastMap) == GfxWeather.SNOW ? .40f : .62f) * cloudOn * light * white); }
        into(scene); quad();
        if ((on & (BLUR | GLOW)) != 0) {
            halve(scene, half);
            soft(half, softT, soft1, .85f);
        }
        if ((on & BLUR) != 0) soft(soft1, softT, soft2, 1.15f);
        if ((on & GLOW) != 0) {
            halve(soft1, wide); soft(wide, wideT, wide, 1.6f); soft(wide, wideT, wide, 2f);
            use("emit", EMIT, 0); tex("uC", 0, tCls); tex("uA", 1, scene.tex); tex("uW", 2, wide.tex); set("uT", 1f / w, 1f / h); into(emit); quad();
            soft(emit, emitT, emit, 1f);
            halve(emit, glow2); soft(glow2, glow2T, glow2, 1.3f);
        }
        if ((on & RAYS) != 0) {
            use("shaft", SHAFT, 0); tex("uM", 0, mask.tex); tex("uA", 1, scene.tex); set("uP", gx, gy, w, h); set("uTime", time); into(ray); quad();
            soft(ray, rayT, ray, 1f);
        }

        float k = Math.max(0, Math.min(1, (Math.min(vw / (float) w, vh / (float) h) - 1.5f) / 1.5f));
        boolean look = screen > 0 && k > 0;
        if (look) { if (whole == null || whole.w != vw || whole.h != vh) { drop(whole); whole = make(vw, vh, false); } } else if (whole != null) { drop(whole); whole = null; }
        use("final", FINAL, on & (RAYS | GLOW | BLUR | COLOR | WEATHER));
        tex("uC", 0, tCls); tex("uA", 1, tPic); tex("uS", 2, scene.tex); set("uG", w, h);
        if ((on & BLUR) != 0) { tex("uB1", 3, soft1.tex); tex("uB2", 4, soft2.tex); set("uF", focus, blurOn, 0); }
        if ((on & GLOW) != 0) { tex("uL1", 5, emit.tex); tex("uL2", 6, glow2.tex); set("uL", 1f - (1f - .42f) * day); }
        if ((on & RAYS) != 0) { tex("uR", 7, ray.tex); set("uDay", day); float s = sunOn * dryOn * light * (lastSun >> 24 & 255) / 100f * white; set("uSun", (lastSun >> 16 & 255) / 255f, (lastSun >> 8 & 255) / 255f, (lastSun & 255) / 255f, s); }
        if ((on & COLOR) != 0) set("uV", .36f * (.45f + (1f - .45f) * day) * Math.max(0, Math.min(1, (244 - pack.getInt(32)) / 24f)));
        if ((on & WEATHER) != 0) { set("uP", gx, gy, w, h); set("uW", airOn * light * white, time); set("uO", gone[0], gone[1], gone[2], gone[3]); set("uQ", gone[4], gone[5]); }
        set("uFlip", look ? 1f : -1f);
        if (look) into(whole); else { GLES20.glBindFramebuffer(GLES20.GL_FRAMEBUFFER, 0); GLES20.glViewport(0, 0, vw, vh); }
        quad();
        if (look) {
            use("screen", PRE + SCREEN, 0); tex("uA", 0, whole.tex); set("uS", w, h, vw, vh); set("uK", Math.min(screen, 2), screen == 2 ? 1 : 0, k); set("uFlip", -1f);
            GLES20.glBindFramebuffer(GLES20.GL_FRAMEBUFFER, 0); GLES20.glViewport(0, 0, vw, vh); quad();
        }
    }
    private int lastSun, lastMap = -1;
    private boolean said;                           // the last picture had a packet of its own
    private float waited;
    private static final int SEAM = 96;             // a step across no camera makes, fast-forward's either: the map's seam, or the party set down elsewhere
    private int wasX, wasY, stepX, stepY;           // the last picture's place and the way it went
    private float slipX, slipY;                     // what the place has jumped by on this map
    private int airOf;                              // the weather shown, and how much of it; the sun not rained out; the clouds
    private float airOn, dryOn = 1, cloudOn;
    private final float[] gone = new float[8], foot = new float[60];     // how far each layer of the weather and the clouds has gone
    private final float[] spot = new float[60], spots = new float[60];   // each record's soft spot as it is now and how much of its long shadow lies, and in the order of the feet
    private final float[] lag = new float[15];      // for how long each has been due more of a shadow
    private int cast0;                              // the records that had a shadow in the last picture
    private static float round(float a) { a %= 64; return a < 0 ? a + 64 : a; }
    /** The next picture is of somewhere else (a state loaded): nothing to ease from. */
    void anew() { lastMap = -1; }

    // ---- the pieces

    private void size(int w, int h, int on) {
        int need = on & (15 | SHADOW | CLOUD);
        if (scene != null && scene.w == w && scene.h == h && (need & ~madeFor) == 0) return;
        if (scene != null && scene.w == w && scene.h == h) need |= madeFor;
        Target[] all = { mask, maskT, coat, bare, scene, half, soft1, soft2, softT, wide, wideT, emit, emitT, glow2, glow2T, ray, rayT, cast, castT, sky };
        for (Target t : all) drop(t);
        mask = maskT = coat = bare = scene = half = soft1 = soft2 = softT = wide = wideT = emit = emitT = glow2 = glow2T = ray = rayT = cast = castT = sky = null;
        int a = (w + 1) / 2, b = (h + 1) / 2, c = (a + 1) / 2, d = (b + 1) / 2;
        scene = make(w, h, false);
        if ((need & (DEPTH | RAYS)) != 0) { mask = make(a, b, true); maskT = make(a, b, true); }
        if ((need & DEPTH) != 0) { coat = make(a, b, true); bare = make(a, b, true); }
        if ((need & (BLUR | GLOW)) != 0) { half = make(a, b, true); soft1 = make(a, b, true); softT = make(a, b, true); }
        if ((need & BLUR) != 0) soft2 = make(a, b, true);
        if ((need & GLOW) != 0) { wide = make(c, d, true); wideT = make(c, d, true); emit = make(a, b, true); emitT = make(a, b, true); glow2 = make(c, d, true); glow2T = make(c, d, true); }
        if ((need & RAYS) != 0) { ray = make(a, b, true); rayT = make(a, b, true); }
        if ((need & SHADOW) != 0) { cast = make(a, b, true); castT = make(a, b, true); }
        if ((need & CLOUD) != 0) sky = make(a, b, true);
        madeFor = need;
    }

    private void halve(Target from, Target to) { use("half", HALF, 0); tex("uA", 0, from.tex); set("uT", 1f / from.w, 1f / from.h); into(to); quad(); }
    /** from, softened both ways by s texels a step, into to (which may be from) by way of tmp. */
    private void soft(Target from, Target tmp, Target to, float s) {
        use("soft", SOFT, 0);
        tex("uA", 0, from.tex); set("uDir", s / from.w, 0); into(tmp); quad();
        tex("uA", 0, tmp.tex); set("uDir", 0, s / tmp.h); into(to); quad();
    }

    private int texture(boolean smooth) {
        GLES20.glGenTextures(1, one, 0); int t = one[0], f = smooth ? GLES20.GL_LINEAR : GLES20.GL_NEAREST;
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, t);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, f); GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, f);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE); GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
        return t;
    }
    private Target make(int w, int h, boolean smooth) {
        Target t = new Target(); t.w = w; t.h = h; GLES20.glActiveTexture(GLES20.GL_TEXTURE0); t.tex = texture(smooth);
        GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_RGBA, w, h, 0, GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, null);
        GLES20.glGenFramebuffers(1, one, 0); t.fb = one[0];
        GLES20.glBindFramebuffer(GLES20.GL_FRAMEBUFFER, t.fb);
        GLES20.glFramebufferTexture2D(GLES20.GL_FRAMEBUFFER, GLES20.GL_COLOR_ATTACHMENT0, GLES20.GL_TEXTURE_2D, t.tex, 0);
        int s = GLES20.glCheckFramebufferStatus(GLES20.GL_FRAMEBUFFER);
        if (s != GLES20.GL_FRAMEBUFFER_COMPLETE) throw new RuntimeException("framebuffer " + w + "x" + h + " " + Integer.toHexString(s));
        return t;
    }
    private void drop(Target t) {
        if (t == null) return;
        one[0] = t.tex; GLES20.glDeleteTextures(1, one, 0); one[0] = t.fb; GLES20.glDeleteFramebuffers(1, one, 0);
    }
    private void into(Target t) { GLES20.glBindFramebuffer(GLES20.GL_FRAMEBUFFER, t.fb); GLES20.glViewport(0, 0, t.w, t.h); if (cur.u.containsKey("uFlip")) set("uFlip", 1f); }
    private void quad() { GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4); }
    private void bind(int unit, int t) { GLES20.glActiveTexture(GLES20.GL_TEXTURE0 + unit); GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, t); }
    private void tex(String name, int unit, int t) { bind(unit, t); GLES20.glUniform1i(at(name), unit); }
    private int at(String n) { Integer v = cur.u.get(n); if (v == null) { v = GLES20.glGetUniformLocation(cur.id, n); cur.u.put(n, v); } return v; }
    private void set(String n, float a) { GLES20.glUniform1f(at(n), a); }
    private void set(String n, float a, float b) { GLES20.glUniform2f(at(n), a, b); }
    private void set(String n, float a, float b, float c) { GLES20.glUniform3f(at(n), a, b, c); }
    private void set(String n, float a, float b, float c, float d) { GLES20.glUniform4f(at(n), a, b, c, d); }

    private void use(String name, String body, int on) {
        String key = name + on + ((on & WEATHER) != 0 ? "/" + airOf : ""); Prog p = progs.get(key);
        if (p == null) {
            StringBuilder s = new StringBuilder();
            if ((on & RAYS) != 0) s.append("#define RAYS\n"); if ((on & GLOW) != 0) s.append("#define GLOW\n"); if ((on & BLUR) != 0) s.append("#define BLUR\n");
            if ((on & DEPTH) != 0) s.append("#define DEPTH\n"); if ((on & COLOR) != 0) s.append("#define COLOR\n");
            if ((on & SHADOW) != 0) s.append("#define SHADOW\n"); if ((on & CLOUD) != 0) s.append("#define CLOUD\n"); if ((on & WEATHER) != 0) s.append("#define AIR ").append(airOf).append("\n");
            p = new Prog(); p.id = GLES20.glCreateProgram();
            GLES20.glAttachShader(p.id, shader(GLES20.GL_VERTEX_SHADER, VS, key)); GLES20.glAttachShader(p.id, shader(GLES20.GL_FRAGMENT_SHADER, s + body, key));
            GLES20.glBindAttribLocation(p.id, 0, "aPos"); GLES20.glLinkProgram(p.id);
            GLES20.glGetProgramiv(p.id, GLES20.GL_LINK_STATUS, one, 0);
            if (one[0] == 0) throw new RuntimeException(key + ": " + GLES20.glGetProgramInfoLog(p.id));
            progs.put(key, p); cur = p; GLES20.glUseProgram(p.id); at("uFlip"); set("uFlip", 1f);
            return;
        }
        cur = p; GLES20.glUseProgram(p.id);
    }
    private int shader(int type, String text, String key) {
        int s = GLES20.glCreateShader(type); GLES20.glShaderSource(s, text); GLES20.glCompileShader(s);
        GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, one, 0);
        if (one[0] == 0) throw new RuntimeException(key + ": " + GLES20.glGetShaderInfoLog(s));
        return s;
    }
}
