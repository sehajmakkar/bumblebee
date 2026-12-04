"use client";

import { useInView } from "motion/react";
import { useCallback, useEffect, useRef } from "react";
import { numbers, stack } from "@/config/site";
import CountUp from "../reactbits/CountUp";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";

/*
  Swiss-poster numbers, after the electronic-music posters: a pixel mosaic (sky + the visitor's
  own mascot, rasterised from its SVG), a giant quoted word, and micro columns of real data.
*/

const COLS = 48;
const ROWS = 36;

function hash(n: number) {
  const x = Math.sin(n * 127.1) * 43758.5453;
  return x - Math.floor(x);
}

function PixelSky({ mascotSvg }: { mascotSvg: () => SVGSVGElement | null }) {
  const { mascot } = useAssistant();
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const c = canvas.current;
    const svg = mascotSvg();
    if (!c || !svg) return;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    const cell = 20;
    c.width = COLS * cell;
    c.height = ROWS * cell;

    const sky = (r: number, col: number) => {
      const t = r / (ROWS - 1);
      const j = (hash(r * 97 + col) - 0.5) * 22;
      const R = 22 + t * 120 + j * 0.6;
      const G = 120 + t * 95 + j;
      const B = 214 + t * 40 + j * 0.4;
      return `rgb(${R | 0},${G | 0},${Math.min(255, B) | 0})`;
    };

    const drawSky = () => {
      for (let r = 0; r < ROWS; r++) for (let col = 0; col < COLS; col++) {
        ctx.fillStyle = sky(r, col);
        ctx.fillRect(col * cell, r * cell, cell, cell);
      }
    };
    drawSky();

    // Rasterise the mascot to a tiny canvas, then paint each opaque sample as one big cell.
    const S = 26;
    const off = document.createElement("canvas");
    off.width = off.height = S;
    const octx = off.getContext("2d");
    const xml = new XMLSerializer().serializeToString(svg);
    const img = new Image();
    let cancelled = false;
    img.onload = () => {
      if (cancelled || !octx) return;
      octx.clearRect(0, 0, S, S);
      octx.drawImage(img, 0, 0, S, S);
      const data = octx.getImageData(0, 0, S, S).data;
      drawSky();
      const ox = COLS - S - 3;
      const oy = ROWS - S + 4; // let it sit low, cropped by the bottom edge like the poster's figure
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const i = (y * S + x) * 4;
        if (data[i + 3] < 110) continue;
        const r = y + oy;
        if (r >= ROWS) continue;
        ctx.fillStyle = `rgb(${data[i]},${data[i + 1]},${data[i + 2]})`;
        ctx.fillRect((x + ox) * cell, r * cell, cell, cell);
      }
    };
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
    return () => {
      cancelled = true;
    };
  }, [mascot, mascotSvg]);

  return <canvas ref={canvas} className="absolute inset-0 h-full w-full object-cover [image-rendering:pixelated]" aria-hidden />;
}

function Barcode() {
  const bars = Array.from({ length: 34 }, (_, i) => 1 + Math.round(hash(i + 3) * 3));
  let x = 4;
  return (
    <svg viewBox="0 0 120 30" className="h-7 w-28 bg-white" aria-hidden>
      {bars.map((w, i) => {
        const el = i % 2 === 0 ? <rect key={i} x={x} y="4" width={w} height="16" fill="#141311" /> : null;
        x += w;
        return el;
      })}
      <text x="60" y="27.5" textAnchor="middle" fontSize="5" fontFamily="var(--font-mono)" fill="#141311">
        BB 0.1 · 2026 · 12 · 04
      </text>
    </svg>
  );
}

export function Poster() {
  const { display, mascot } = useAssistant();
  const hidden = useRef<HTMLDivElement>(null);
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-20% 0px" });
  const getSvg = useCallback(() => hidden.current?.querySelector("svg") ?? null, []);

  return (
    <section aria-label="Numbers" className="px-3 py-24 sm:px-5">
      {/* full-size mascot to rasterise from (eyes on) */}
      <div ref={hidden} className="pointer-events-none fixed -left-[9999px] top-0" aria-hidden>
        <Mascot id={mascot} size={260} instant />
      </div>

      <div ref={ref} className="relative mx-auto aspect-[3/4] max-w-6xl overflow-hidden rounded-[6px] text-white sm:aspect-[4/3]">
        <PixelSky mascotSvg={getSvg} />

        <div className="relative flex h-full flex-col p-5 sm:p-9">
          <div className="flex items-start justify-between">
            <p className="font-display text-[13px] font-bold leading-tight sm:text-[15px]">
              {display}
              <br />
              <span className="font-medium opacity-80">Voice test, build log day 3</span>
            </p>
            <p className="font-serif text-[22px] leading-none sm:text-[30px]">2026</p>
          </div>

          <div className="mt-auto grid gap-6 pb-[16%] sm:mt-[9%] sm:grid-cols-[1fr_auto] sm:pb-0">
            <div>
              <div className="flex items-center gap-3">
                <Barcode />
                <span className="font-mono text-[10px] leading-tight opacity-80">
                  barge-in
                  <br />
                  live run, Dec 4
                </span>
              </div>
              <h2 className="mt-2 font-display text-[clamp(72px,15vw,200px)] font-black leading-[0.86] tracking-[-0.055em]">‘Ruko.’</h2>
              <div className="mt-5 grid max-w-[560px] grid-cols-3 gap-4 font-display font-bold leading-[1.05]">
                <div>
                  <p className="text-[12px] font-semibold opacity-80">Heard you → silent</p>
                  <p className="text-[clamp(26px,3.6vw,44px)] tracking-[-0.04em]">
                    <CountUp to={numbers.bargeIn} startWhen={inView} duration={1} />
                    <span className="text-[0.5em]"> ms</span>
                  </p>
                </div>
                <div>
                  <p className="text-[12px] font-semibold opacity-80">Reply, p50</p>
                  <p className="text-[clamp(26px,3.6vw,44px)] tracking-[-0.04em]">
                    <CountUp to={numbers.v2vP50} startWhen={inView} duration={1.4} />
                    <span className="text-[0.5em]"> ms</span>
                  </p>
                </div>
                <div>
                  <p className="text-[12px] font-semibold opacity-80">Interruptions</p>
                  <p className="text-[clamp(26px,3.6vw,44px)] tracking-[-0.04em]">{numbers.interruptions}</p>
                </div>
              </div>
            </div>

            <div className="hidden max-w-[230px] self-start sm:block">
              <p className="font-display text-[clamp(15px,1.7vw,21px)] font-extrabold leading-[1.08] tracking-[-0.02em]">
                Built on
                <br />
                {stack.stt}
                <br />
                {stack.llm}
                <br />
                {stack.tts}
                <br />
                {stack.aec}
              </p>
            </div>
          </div>

          <div className="mt-6 hidden max-w-[520px] grid-cols-3 gap-4 text-[9.5px] font-semibold leading-[1.25] opacity-90 sm:grid">
            <p>“Ruko” means stop. Once its ears catch you, the speaker goes quiet in {numbers.bargeIn} ms, the median of five live tries.</p>
            <p>From your very first sound it takes about {numbers.bargeInFromSound} ms, because it needs a fifth of a second of speech to be sure it&apos;s you, not a cough.</p>
            <p>A reply starts {numbers.v2vP50} ms after you stop talking (p50), {numbers.v2vP95} ms at p95. Every turn is logged.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
