// Two passes:
//  1. SCENE draws a procedural landscape at one pixel per character cell
//     (e.g. 160x56), so the expensive noise runs ~9k times a frame, not 5M.
//  2. ASCII runs per screen pixel: looks up its cell's colour, picks a glyph
//     by brightness from an atlas texture, and draws it in that colour.

export const VERT = /* glsl */ `#version 300 es
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

const NOISE = /* glsl */ `
float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x),
             mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 5; i++) { v += a * noise(p); p *= 2.03; a *= 0.5; }
  return v;
}`;

export const SCENE_FRAG = /* glsl */ `#version 300 es
precision highp float;
uniform vec2 uGrid;     // cols, rows
uniform float uAspect;  // viewport width / height
uniform float uTime;
uniform vec2 uMouse;    // -1..1, eased
uniform float uPhase;   // 0 dusk -> 1 night
uniform float uVoice;   // 0..1, eased
out vec4 o;
${NOISE}

vec3 tri(float t, vec3 a, vec3 b, vec3 c) {
  return t < 0.5 ? mix(a, b, t * 2.0) : mix(b, c, t * 2.0 - 1.0);
}

void main() {
  vec2 uv = gl_FragCoord.xy / uGrid;          // 0..1, y up
  vec2 p = vec2(uv.x * uAspect, uv.y);         // square units
  float t = uTime, ph = uPhase;
  vec2 m = uMouse;

  // Sky: dusk -> blue hour -> night
  vec3 top = tri(ph, vec3(.10,.05,.19), vec3(.04,.06,.19), vec3(.008,.012,.04));
  vec3 mid = tri(ph, vec3(.55,.17,.32), vec3(.13,.21,.44), vec3(.025,.05,.12));
  vec3 hor = tri(ph, vec3(1.0,.50,.20), vec3(.40,.50,.72), vec3(.07,.11,.22));
  float horizon = 0.32;
  float sy = (uv.y - horizon) / (1.0 - horizon);
  vec3 col = mix(hor, mid, smoothstep(0.0, 0.28, sy));
  col = mix(col, top, smoothstep(0.2, 0.8, sy));

  // Sun (a moon by night): low, breathing, follows the mouse a little
  vec3 sunCol = tri(ph, vec3(1.0,.80,.48), vec3(.92,.84,.74), vec3(.80,.86,1.0));
  vec2 sp = vec2(0.5 * uAspect + m.x * 0.04, horizon + 0.12 - ph * 0.02 + m.y * 0.015 + ph * 0.32);
  float d = length(p - sp);
  float r = (0.105 - ph * 0.045) * (1.0 + 0.02 * sin(t * 1.1));
  float disc = smoothstep(r, r - 0.008, d);
  // horizontal cuts through the lower half of the disc, like an old poster
  float cuts = step(0.5, fract((p.y - sp.y) * 42.0 - t * 0.15)) * step(p.y, sp.y - r * 0.15) * (1.0 - ph);
  disc *= 1.0 - cuts * 0.85;
  col += sunCol * (disc * 1.25 + exp(-d * 7.0) * 0.38 + exp(-d * 20.0) * 0.3);

  // Clouds drifting in a band above the sun
  vec2 cp = p * vec2(1.4, 5.0) + vec2(t * 0.015, 0.0);
  float cl = fbm(cp + 0.8 * fbm(cp * 0.6 + vec2(0.0, t * 0.01)));
  float band = smoothstep(0.46, 0.58, uv.y) * smoothstep(0.98, 0.72, uv.y);
  float cloud = smoothstep(0.55, 0.75, cl) * band;
  vec3 cloudCol = mix(mid * 1.6, sunCol * 0.9, 0.25 + 0.6 * exp(-abs(uv.y - sp.y) * 2.5));
  col = mix(col, cloudCol, cloud * (0.85 - ph * 0.45));

  // Stars come out after dusk
  vec2 sg = floor(p * vec2(70.0, 52.0));
  float h = hash(sg);
  float star = step(0.982, h) * (0.55 + 0.45 * sin(t * 2.0 + h * 90.0));
  col += vec3(star) * smoothstep(0.25, 0.85, ph) * smoothstep(0.45, 0.75, uv.y);

  // Three ridges, far to near: a valley in the middle where the sun sets,
  // parallax with the mouse, rock texture and a rim of light on each crest
  float cx = 0.5 * uAspect;
  for (int i = 0; i < 3; i++) {
    float fi = float(i);
    float x = p.x + m.x * (fi + 1.0) * 0.025;
    float valley = smoothstep(0.08, 0.95, abs(x - cx) / (0.5 * uAspect));
    float hgt = horizon + (0.05 + 0.26 * valley) * (1.0 - fi * 0.25)
              + 0.11 * (fbm(vec2(x * (1.6 + fi * 1.1) + fi * 7.3, fi * 3.1)) - 0.5) * (1.0 - fi * 0.2)
              - fi * 0.012;
    if (uv.y < hgt) {
      float shade = fi == 0.0 ? 0.62 : (fi == 1.0 ? 0.3 : 0.12);
      vec3 rc = mix(hor, mid, 0.45) * shade;
      float tex = fbm(vec2(x * (10.0 + fi * 5.0), uv.y * 18.0) + fi * 11.0);
      rc *= 0.35 + 1.3 * tex;
      float rim = smoothstep(0.012, 0.0, hgt - uv.y);
      rc += sunCol * rim * (0.9 - fi * 0.2) * (1.0 - ph * 0.65);
      col = rc;
    }
  }

  // A field of grass in the wind
  float fieldTop = horizon - 0.07 + 0.012 * sin(p.x * 2.5 + 1.0);
  if (uv.y < fieldTop) {
    float sway = sin(t * 1.3 + p.x * 4.0 + uv.y * 25.0) * 0.6;
    float g = noise(vec2(p.x * 55.0 + sway, uv.y * 70.0));
    float lit = (1.0 - uv.y / fieldTop);
    col = mix(vec3(.012,.01,.02), hor * 0.42, g * g * 0.8 * (1.0 - lit * 0.7));
    // the sun's path across the grass
    float path = exp(-abs(p.x - sp.x) * 9.0) * (1.0 - lit * 0.6) * (1.0 - ph * 0.5);
    col += sunCol * path * g * 0.5;
  }

  // The voice: a wave rolling along the horizon while it listens or speaks
  float flag = 0.0;
  float amp = uVoice * 0.055;
  float wy = horizon - 0.035 + amp * sin(p.x * 8.0 - t * 5.0) * sin(p.x * 2.1 + t * 1.6);
  float th = 0.004 + uVoice * 0.016;
  float wave = smoothstep(th, 0.0, abs(uv.y - wy)) * smoothstep(0.03, 0.2, uVoice);
  col = mix(col, vec3(1.0, .93, .84), wave);
  flag = step(0.25, wave);

  o = vec4(col, flag);
}`;

export const ASCII_FRAG = /* glsl */ `#version 300 es
precision highp float;
uniform sampler2D uScene;
uniform sampler2D uAtlas;
uniform sampler2D uName;
uniform vec2 uCell;    // device px per cell
uniform vec2 uGrid;    // cols, rows
uniform vec2 uRes;     // device px
uniform float uLatin;  // glyph counts in the atlas
uniform float uDeva;
uniform float uTime;
out vec4 o;
${NOISE}

void main() {
  vec2 fc = gl_FragCoord.xy;
  vec2 cell = floor(fc / uCell);
  vec2 local = fract(fc / uCell);
  ivec2 ci = ivec2(min(cell, uGrid - 1.0));
  vec4 s = texelFetch(uScene, ci, 0);
  float nm = texelFetch(uName, ivec2(ci.x, int(uGrid.y) - 1 - ci.y), 0).r;

  float lum = dot(s.rgb, vec3(0.299, 0.587, 0.114));
  lum = smoothstep(0.012, 0.72, lum);

  vec3 c = s.rgb;
  float idx;
  if (s.a > 0.5 || nm > 0.5) {
    // voice wave and the user's name are written in Hinglish glyphs
    idx = uLatin + floor(hash(cell + floor(uTime * 5.0)) * uDeva);
    if (nm > 0.5) c = mix(vec3(1.0, .97, .92), s.rgb, 0.12);
  } else {
    idx = floor(min(lum, 0.999) * uLatin);
  }
  float total = uLatin + uDeva;
  float g = texture(uAtlas, vec2((idx + local.x) / total, 1.0 - local.y)).r;

  vec3 col = c * 1.45 * g + s.rgb * 0.05;

  vec2 q = fc / uRes;
  float vig = smoothstep(1.25, 0.3, length((q - 0.5) * vec2(1.05, 1.35)));
  col *= mix(0.5, 1.0, vig);
  col += (hash(fc + fract(uTime) * 97.0) - 0.5) * 0.04;   // film grain
  o = vec4(col, 1.0);
}`;
