"use client";

import { useEffect, useRef } from "react";
import { film } from "./film-state";
import { ASCII_FRAG, SCENE_FRAG, VERT } from "./shaders";

const LATIN = " .'`:-=+*%#@"; // dark -> bright
const DEVA = "कखगघचजटडतदनपबमयरलवसहॐ";
const CELL = { w: 9, h: 16 }; // CSS px per character
const TILE = { w: 36, h: 64 }; // atlas px per glyph

function cssFont(variable: string, fallback: string) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(variable).trim();
  return v || fallback;
}

function buildAtlas() {
  const chars = [...LATIN, ...DEVA];
  const c = document.createElement("canvas");
  c.width = TILE.w * chars.length;
  c.height = TILE.h;
  const x = c.getContext("2d")!;
  x.fillStyle = "#000";
  x.fillRect(0, 0, c.width, c.height);
  x.fillStyle = "#fff";
  x.textAlign = "center";
  x.textBaseline = "middle";
  const mono = cssFont("--font-martian", "ui-monospace, monospace");
  const deva = cssFont("--font-anek", "sans-serif");
  chars.forEach((ch, i) => {
    const isDeva = i >= LATIN.length;
    x.font = isDeva ? `500 44px ${deva}` : `400 46px ${mono}`;
    x.fillText(ch, i * TILE.w + TILE.w / 2, TILE.h / 2 + (isDeva ? 6 : 2));
  });
  return c;
}

function compile(gl: WebGL2RenderingContext, vs: string, fs: string) {
  const mk = (type: number, src: string) => {
    const s = gl.createShader(type)!;
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? "shader");
    return s;
  };
  const p = gl.createProgram()!;
  gl.attachShader(p, mk(gl.VERTEX_SHADER, vs));
  gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? "link");
  const u = (n: string) => gl.getUniformLocation(p, n);
  return { p, u };
}

function texture(gl: WebGL2RenderingContext, filter: number) {
  const t = gl.createTexture()!;
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}

export function AsciiFilm() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current!;
    const gl = canvas.getContext("webgl2", { antialias: false, alpha: false });
    if (!gl) {
      canvas.dataset.fallback = "1";
      return;
    }
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    let disposed = false;

    const scene = compile(gl, VERT, SCENE_FRAG);
    const ascii = compile(gl, VERT, ASCII_FRAG);
    gl.bindVertexArray(gl.createVertexArray());

    const sceneTex = texture(gl, gl.NEAREST);
    const fbo = gl.createFramebuffer();
    const atlasTex = texture(gl, gl.LINEAR);
    const nameTex = texture(gl, gl.NEAREST);
    const nameCanvas = document.createElement("canvas");

    let cols = 0, rows = 0, dpr = 1;
    let nameDrawn = -1;
    const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    let voice = 0;
    const start = performance.now();

    const uploadAtlas = () => {
      gl.bindTexture(gl.TEXTURE_2D, atlasTex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, buildAtlas());
    };

    const drawName = () => {
      nameCanvas.width = cols;
      nameCanvas.height = rows;
      const x = nameCanvas.getContext("2d")!;
      x.fillStyle = "#000";
      x.fillRect(0, 0, cols, rows);
      const text = film.name.trim();
      if (text) {
        // one canvas pixel = one character cell; cells are ~1.8x taller than wide
        x.save();
        x.scale(1, CELL.w / CELL.h);
        let size = Math.min(rows * 0.34 * (CELL.h / CELL.w), (cols * 1.6) / Math.max(text.length, 3));
        x.font = `700 ${Math.floor(size)}px ${cssFont("--font-isans", "sans-serif")}`;
        const w = x.measureText(text).width;
        if (w > cols * 0.86) {
          size *= (cols * 0.86) / w;
          x.font = `700 ${Math.floor(size)}px ${cssFont("--font-isans", "sans-serif")}`;
        }
        x.fillStyle = "#fff";
        x.textAlign = "center";
        x.textBaseline = "middle";
        x.fillText(text, cols / 2, rows * 0.3 * (CELL.h / CELL.w));
        x.restore();
      }
      gl.bindTexture(gl.TEXTURE_2D, nameTex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, nameCanvas);
      nameDrawn = film.nameVersion;
    };

    const resize = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = window.innerWidth, h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      cols = Math.ceil(w / CELL.w);
      rows = Math.ceil(h / CELL.h);
      gl.bindTexture(gl.TEXTURE_2D, sceneTex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, cols, rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, sceneTex, 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      drawName();
      if (reduce) frame();
    };

    const frame = () => {
      if (disposed) return;
      const t = reduce ? 12 : (performance.now() - start) / 1000;
      mouse.x += (mouse.tx - mouse.x) * 0.04;
      mouse.y += (mouse.ty - mouse.y) * 0.04;
      voice += (film.voice - voice) * 0.07;
      if (nameDrawn !== film.nameVersion) drawName();

      // pass 1: scene at one pixel per cell
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.viewport(0, 0, cols, rows);
      gl.useProgram(scene.p);
      gl.uniform2f(scene.u("uGrid"), cols, rows);
      gl.uniform1f(scene.u("uAspect"), (cols * CELL.w) / (rows * CELL.h));
      gl.uniform1f(scene.u("uTime"), t);
      gl.uniform2f(scene.u("uMouse"), mouse.x, mouse.y);
      gl.uniform1f(scene.u("uPhase"), film.phase);
      gl.uniform1f(scene.u("uVoice"), voice);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // pass 2: characters at full resolution
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.useProgram(ascii.p);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, sceneTex);
      gl.uniform1i(ascii.u("uScene"), 0);
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, atlasTex);
      gl.uniform1i(ascii.u("uAtlas"), 1);
      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, nameTex);
      gl.uniform1i(ascii.u("uName"), 2);
      gl.uniform2f(ascii.u("uCell"), CELL.w * dpr, CELL.h * dpr);
      gl.uniform2f(ascii.u("uGrid"), cols, rows);
      gl.uniform2f(ascii.u("uRes"), canvas.width, canvas.height);
      gl.uniform1f(ascii.u("uLatin"), [...LATIN].length);
      gl.uniform1f(ascii.u("uDeva"), [...DEVA].length);
      gl.uniform1f(ascii.u("uTime"), t);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      if (!reduce) raf = requestAnimationFrame(frame);
    };

    const onScroll = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      film.phase = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      if (reduce) frame();
    };
    const onMove = (e: PointerEvent) => {
      mouse.tx = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.ty = -((e.clientY / window.innerHeight) * 2 - 1);
    };

    uploadAtlas();
    resize();
    onScroll();
    // the atlas needs the web fonts; rebuild once they're in
    document.fonts.ready.then(() => {
      if (disposed) return;
      uploadAtlas();
      drawName();
      if (reduce) frame();
    });
    window.addEventListener("resize", resize);
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("pointermove", onMove, { passive: true });
    if (!reduce) raf = requestAnimationFrame(frame);
    else frame();

    return () => {
      disposed = true;
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("pointermove", onMove);
    };
  }, []);

  return (
    <canvas
      ref={ref}
      aria-hidden
      className="fixed inset-0 -z-10 h-full w-full bg-[#07060a] data-[fallback]:bg-[linear-gradient(#2b1747,#b8466b_55%,#ff8a3d_75%,#0b0a10_76%)]"
    />
  );
}
