"use client";

import { useEffect, useState } from "react";
import { PuffyCloud } from "trazo-stickers";

// Painted stand-in for the generated photo. If public/bg/hills.jpg exists,
// the photo is used instead (see usePhoto).
export function usePhoto(src: string) {
  const [ok, setOk] = useState(false);
  useEffect(() => {
    const img = new Image();
    img.onload = () => setOk(true);
    img.src = src;
  }, [src]);
  return ok;
}

export function Clouds({ className = "" }: { className?: string }) {
  const clouds = [
    { top: "12%", left: "6%", size: 120, r: -6, d: "0s" },
    { top: "22%", left: "78%", size: 150, r: 4, d: "1.5s" },
    { top: "58%", left: "88%", size: 90, r: -3, d: "3s" },
    { top: "64%", left: "2%", size: 100, r: 5, d: "2s" },
  ];
  return (
    <div aria-hidden className={`pointer-events-none absolute inset-0 ${className}`}>
      {clouds.map((c, i) => (
        <div
          key={i}
          className="absolute animate-float opacity-90"
          style={{ top: c.top, left: c.left, animationDelay: c.d, ["--r" as string]: `${c.r}deg` }}
        >
          <PuffyCloud size={c.size} />
        </div>
      ))}
    </div>
  );
}

/** Rolling hills. `children` render between the back and front hills. */
export function Hills({ children }: { children?: React.ReactNode }) {
  return (
    <div className="relative h-full w-full overflow-hidden">
      <svg aria-hidden className="absolute inset-0 h-full w-full" viewBox="0 0 1600 700" preserveAspectRatio="none">
        <defs>
          <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f4f3ef" />
            <stop offset="0.25" stopColor="#bfe3ff" />
            <stop offset="0.7" stopColor="#6fc3f5" />
          </linearGradient>
          <linearGradient id="hillBack" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#7cc35a" />
            <stop offset="1" stopColor="#2f8f3a" />
          </linearGradient>
          <filter id="grass">
            <feTurbulence type="fractalNoise" baseFrequency="0.9 0.25" numOctaves="2" seed="3" />
            <feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.35  0 0 0 0 0.1  0 0 0 0.35 0" />
            <feComposite in2="SourceGraphic" operator="in" />
            <feBlend in2="SourceGraphic" mode="multiply" />
          </filter>
        </defs>
        <rect width="1600" height="700" fill="url(#sky)" />
        <path
          d="M0 470 C 220 380, 420 400, 640 450 S 1080 360, 1300 410 S 1520 450, 1600 430 V700 H0Z"
          fill="url(#hillBack)"
          filter="url(#grass)"
        />
      </svg>
      {children}
      <svg aria-hidden className="absolute inset-x-0 bottom-0 h-[62%] w-full" viewBox="0 0 1600 430" preserveAspectRatio="none">
        <defs>
          <linearGradient id="hillFront" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#5fb24a" />
            <stop offset="1" stopColor="#1f6b2a" />
          </linearGradient>
          <linearGradient id="hillNear" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#4aa23c" />
            <stop offset="1" stopColor="#175a22" />
          </linearGradient>
        </defs>
        <path d="M0 150 C 300 60, 560 70, 820 130 S 1300 60, 1600 120 V430 H0Z" fill="url(#hillFront)" filter="url(#grass)" />
        <path d="M0 320 C 260 250, 520 260, 760 310 S 1250 240, 1600 300 V430 H0Z" fill="url(#hillNear)" filter="url(#grass)" />
      </svg>
    </div>
  );
}
