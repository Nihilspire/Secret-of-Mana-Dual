/* screen.js - SCREEN LOOK (Dual 0.59, SETTINGS > GRAPHICS; the family's, from Aria of Sorrow Dual 0.8) for the two pages: an
 * LCD's grid, or a CRT's scanlines, over a page's own canvas. The game's picture has the same from GfxRenderer.java, whose
 * SCREEN is this very shader (som-dual/tests/gfx/screen_same.py holds the two together).
 *
 *   SomScreen.set('off' | 'lcd' | 'crt' | 'crtflat')
 *   SomScreen.show(canvas, flat)    after each drawing; flat: no curve (something else lies over the canvas)
 *   SomScreen.from(x, y)            where on the canvas (0..1) the point seen at x, y (0..1) is: 'crt' has curved glass
 *
 * It draws on a WebGL canvas laid over the page's, which takes no touches. Without WebGL, or when its context is lost, the
 * page's own canvas is simply seen. In Secret of Mana Link nothing ever sets it, so there it does nothing. */
(function () {
  'use strict';
  var KINDS = { lcd: 1, crt: 2, crtflat: 3 }, kind = 0, curve = 0, top = null, gl = null, prog = null, uS, uK, dead = false, showing = false;
  var HEAD = '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\nvarying vec2 vUv;\nuniform vec2 uT;\n';
  var VS = 'attribute vec2 aPos;\nvarying vec2 vUv;\nvoid main(){ vUv = aPos * .5 + .5; gl_Position = vec4(aPos, 0., 1.); }\n';
  var BODY = [
    'uniform sampler2D uA;\nuniform vec4 uS;\nuniform vec3 uK;\n',
    'vec3 row(vec2 g){ float x = floor(g.x), p = g.x - x - .5, y = (floor(g.y) + .5) / uS.y; vec3 w = exp(-4.3 * vec3((p + 1.) * (p + 1.), p * p, (p - 1.) * (p - 1.)));\n',
    ' vec3 a = texture2D(uA, vec2((x - .5) / uS.x, y)).rgb, b = texture2D(uA, vec2((x + .5) / uS.x, y)).rgb, c = texture2D(uA, vec2((x + 1.5) / uS.x, y)).rgb; return (a * a * w.x + b * b * w.y + c * c * w.z) / (w.x + w.y + w.z); }\n',
    'vec2 dark(vec2 e){ vec2 m = min(abs(e), vec2(.16667)); return sign(e) * (m - 3. * m * m); }\n',
    'vec3 beam(vec3 c, float p){ float w = .30 + .22 * sqrt(dot(c, vec3(.3, .59, .11))); return c * exp(-p * p / (w * w)) * (.42 / w); }\n',
    'void main(){ vec2 c = vUv * 2. - 1., b = c * (1. + uK.y * vec2(.028, .045) * c.yx * c.yx), g = (b * .5 + .5) * uS.xy, f = fract(g); vec3 d;\n',
    ' if (uK.x < 1.5) { d = texture2D(uA, vUv).rgb; d *= d; vec2 h = uS.xy / uS.zw, e = f - h * .5 * clamp((h - .2) * 10., 0., 1.), l; e -= step(.5, e); l = (dark(e + h * .5) - dark(e - h * .5)) / h;\n',
    '  float k = 17.4 / (1. + 2.9 * h.x * h.x); vec3 s = abs(f.x - vec3(.1667, .5, .8333)); s = min(s, 1. - s); s = sqrt(k / 17.4) * exp(-s * s * k);\n',
    '  d *= mix(vec3(1.), (.64 + .86 * s) * (1. - .38 * l.x) * (1. - .55 * l.y) * 1.17, uK.z);\n',
    ' } else { vec3 a = row(g); float p = f.y - .5, q = p < 0. ? -1. : 1.; vec3 t = beam(a, p) + beam(row(g + vec2(0., q)), p - q);\n',
    '  float m = mod(floor(vUv.x * uS.z * .5), 3.); t *= (vec3(.78) + .52 * vec3(m < .5, m > .5 && m < 1.5, m > 1.5)) * 1.41; d = mix(a, t, uK.z);\n',
    '  d *= 1. - .24 * clamp(dot(c, c) - .6, 0., 1.) * uK.y; vec2 o = abs(b); d *= step(max(o.x, o.y), 1.); }\n',
    ' gl_FragColor = vec4(sqrt(min(d, 1.)), 1.); }\n'].join('');

  function start(cv) {
    top = document.createElement('canvas'); top.id = 'screen'; top.style.position = 'fixed'; top.style.pointerEvents = 'none'; top.style.imageRendering = 'auto'; top.style.display = 'none';
    cv.parentNode.insertBefore(top, cv.nextSibling);
    top.addEventListener('webglcontextlost', function (e) { e.preventDefault(); prog = null; hide(); });
    top.addEventListener('webglcontextrestored', function () { ready(); });
    var o = { alpha: false, antialias: false, depth: false, stencil: false };
    try { gl = top.getContext('webgl', o) || top.getContext('experimental-webgl', o); } catch (e) { gl = null; }
    if (!gl || !ready()) { dead = true; hide(); }
  }
  function ready() {
    function sh(t, s) { var x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }
    var p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, HEAD + BODY));
    gl.bindAttribLocation(p, 0, 'aPos'); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return false;
    prog = p; gl.useProgram(p); uS = gl.getUniformLocation(p, 'uS'); uK = gl.getUniformLocation(p, 'uK'); gl.uniform1i(gl.getUniformLocation(p, 'uA'), 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
    [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(function (a) { gl.texParameteri(gl.TEXTURE_2D, a[0], a[1]); });
    return true;
  }
  function hide() { showing = false; if (top) top.style.display = 'none'; }

  window.SomScreen = {
    BODY: BODY,
    set: function (k) { kind = KINDS[k] || 0; if (!kind) hide(); },
    kind: function () { return kind; }, showing: function () { return showing; },
    from: function (x, y) {
      if (!showing || !curve) return [x, y];
      var u = x * 2 - 1, v = y * 2 - 1; return [(u * (1 + 0.028 * v * v)) * 0.5 + 0.5, (v * (1 + 0.045 * u * u)) * 0.5 + 0.5];
    },
    show: function (cv, flat) {
      if (!kind || dead) return;
      if (!top) start(cv);
      if (!prog || dead || gl.isContextLost()) return;
      var r = cv.getBoundingClientRect(), d = window.devicePixelRatio || 1, w = Math.round(r.width * d), h = Math.round(r.height * d);
      if (w < 1 || h < 1 || cv.width < 1 || cv.height < 1) return;
      if (top.width !== w || top.height !== h) { top.width = w; top.height = h; }
      var s = top.style; s.left = r.left + 'px'; s.top = r.top + 'px'; s.width = r.width + 'px'; s.height = r.height + 'px';
      curve = kind === 2 && !flat ? 1 : 0;
      var px = Math.min(w / cv.width, h / cv.height);
      gl.viewport(0, 0, w, h);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
      gl.uniform4f(uS, cv.width, cv.height, w, h); gl.uniform3f(uK, Math.min(kind, 2), curve, Math.max(0, Math.min(1, (px - 1.5) / 1.5)));   // under 3 screen pixels to one of the page's there's less and less room for a pattern
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      showing = true; s.display = 'block';
    }
  };
})();
