"use client";

import { motion, useReducedMotion, type Transition } from "motion/react";
import { useEffect, useId, useState, type ReactNode } from "react";
import type { MascotId } from "@/config/site";

/*
  Original mascots, drawn from the same eight parts so any of them can "suit up":
  shell · visor · eyeL · eyeR · earL · earR · sideL · sideR   (viewBox 0 0 120 120)

  state="pill": the shell is squashed into a wide pill, the eyes sit at its ends like
  two buttons, everything else is folded away. state="head": the parts spring into place.
*/

export type MascotState = "pill" | "head";

const INK = "#141311";
const PAPER = "#F6F2E8";

type Parts = Record<"shell" | "visor" | "eyeL" | "eyeR" | "earL" | "earR" | "sideL" | "sideR", ReactNode>;

function parts(id: MascotId, clip: string, eyesOn: boolean): Parts {
  const glow = (on: string, off = "#3a3833") => (eyesOn ? on : off);
  switch (id) {
    case "owl":
      return {
        shell: (
          <g>
            <rect x="18" y="30" width="84" height="74" rx="30" fill="#B07A52" stroke={INK} strokeWidth="3" vectorEffect="non-scaling-stroke" />
            <ellipse cx="60" cy="104" rx="30" ry="16" fill="#EBD5B6" clipPath={`url(#${clip})`} />
          </g>
        ),
        visor: (
          <g>
            <circle cx="45" cy="64" r="16" fill="#F3E7D0" stroke={INK} strokeWidth="2.5" />
            <circle cx="75" cy="64" r="16" fill="#F3E7D0" stroke={INK} strokeWidth="2.5" />
            <path d="M60 74 l-5 7 h10 z" fill="#FFC83D" stroke={INK} strokeWidth="2" strokeLinejoin="round" />
          </g>
        ),
        eyeL: <circle cx="45" cy="64" r="7" fill={glow(INK, "#6b5a49")} />,
        eyeR: <circle cx="75" cy="64" r="7" fill={glow(INK, "#6b5a49")} />,
        earL: <path d="M26 44 L20 14 L46 33 Z" fill="#B07A52" stroke={INK} strokeWidth="3" strokeLinejoin="round" />,
        earR: <path d="M94 44 L100 14 L74 33 Z" fill="#B07A52" stroke={INK} strokeWidth="3" strokeLinejoin="round" />,
        sideL: <path d="M20 58 C6 66 6 88 18 96 Z" fill="#87583A" stroke={INK} strokeWidth="2.5" strokeLinejoin="round" />,
        sideR: <path d="M100 58 C114 66 114 88 102 96 Z" fill="#87583A" stroke={INK} strokeWidth="2.5" strokeLinejoin="round" />,
      };
    case "cat":
      return {
        shell: (
          <g>
            <rect x="18" y="30" width="84" height="74" rx="30" fill="#2B2825" stroke={INK} strokeWidth="3" vectorEffect="non-scaling-stroke" />
            <ellipse cx="60" cy="88" rx="15" ry="10" fill="#3D3833" clipPath={`url(#${clip})`} />
          </g>
        ),
        visor: <path d="M56 82 h8 l-4 5 z" fill="#F29BAA" />,
        eyeL: (
          <g>
            <ellipse cx="45" cy="64" rx="8" ry="9" fill={glow("#C9F25E")} />
            <rect x="43.8" y="57" width="2.4" height="14" rx="1.2" fill={INK} />
          </g>
        ),
        eyeR: (
          <g>
            <ellipse cx="75" cy="64" rx="8" ry="9" fill={glow("#C9F25E")} />
            <rect x="73.8" y="57" width="2.4" height="14" rx="1.2" fill={INK} />
          </g>
        ),
        earL: (
          <g>
            <path d="M24 46 L26 12 L52 33 Z" fill="#2B2825" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
            <path d="M30 38 L31 22 L43 32 Z" fill="#F29BAA" />
          </g>
        ),
        earR: (
          <g>
            <path d="M96 46 L94 12 L68 33 Z" fill="#2B2825" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
            <path d="M90 38 L89 22 L77 32 Z" fill="#F29BAA" />
          </g>
        ),
        sideL: <path d="M4 80 L30 84 M6 92 L30 89" stroke="#8C8579" strokeWidth="2" strokeLinecap="round" />,
        sideR: <path d="M116 80 L90 84 M114 92 L90 89" stroke="#8C8579" strokeWidth="2" strokeLinecap="round" />,
      };
    case "bot":
      return {
        shell: (
          <g>
            <rect x="18" y="30" width="84" height="74" rx="22" fill="#D6DAE0" stroke={INK} strokeWidth="3" vectorEffect="non-scaling-stroke" />
            <g clipPath={`url(#${clip})`} fill="#9AA1AB">
              <circle cx="30" cy="42" r="2.5" />
              <circle cx="90" cy="42" r="2.5" />
              <circle cx="30" cy="94" r="2.5" />
              <circle cx="90" cy="94" r="2.5" />
            </g>
          </g>
        ),
        visor: <rect x="26" y="51" width="68" height="28" rx="9" fill={INK} />,
        eyeL: <rect x="39" y="58" width="13" height="13" rx="3" fill={glow("#5CE1FF")} />,
        eyeR: <rect x="68" y="58" width="13" height="13" rx="3" fill={glow("#5CE1FF")} />,
        earL: (
          <g>
            <path d="M60 31 V15" stroke={INK} strokeWidth="3" strokeLinecap="round" />
            <circle cx="60" cy="12" r="5.5" fill="#FF5A4E" stroke={INK} strokeWidth="2.5" />
          </g>
        ),
        earR: <g />,
        sideL: <rect x="7" y="55" width="12" height="24" rx="4" fill="#A6ADB7" stroke={INK} strokeWidth="2.5" />,
        sideR: <rect x="101" y="55" width="12" height="24" rx="4" fill="#A6ADB7" stroke={INK} strokeWidth="2.5" />,
      };
    case "bee":
    default:
      return {
        shell: (
          <g>
            <rect x="18" y="30" width="84" height="74" rx="30" fill="#FFC83D" stroke={INK} strokeWidth="3" vectorEffect="non-scaling-stroke" />
            <g clipPath={`url(#${clip})`}>
              <rect x="0" y="86" width="120" height="9" fill={INK} />
            </g>
          </g>
        ),
        visor: <rect x="27" y="51" width="66" height="27" rx="13.5" fill={INK} />,
        eyeL: <rect x="40" y="57" width="11" height="15" rx="5.5" fill={glow("#FFF3C4")} />,
        eyeR: <rect x="69" y="57" width="11" height="15" rx="5.5" fill={glow("#FFF3C4")} />,
        earL: (
          <g>
            <path d="M47 32 Q43 19 34 15" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
            <circle cx="33" cy="14" r="5.5" fill={INK} />
          </g>
        ),
        earR: (
          <g>
            <path d="M73 32 Q77 19 86 15" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
            <circle cx="87" cy="14" r="5.5" fill={INK} />
          </g>
        ),
        sideL: <ellipse cx="13" cy="50" rx="10" ry="16" transform="rotate(-24 13 50)" fill="#FFFFFF" fillOpacity="0.85" stroke={INK} strokeWidth="2.5" />,
        sideR: <ellipse cx="107" cy="50" rx="10" ry="16" transform="rotate(24 107 50)" fill="#FFFFFF" fillOpacity="0.85" stroke={INK} strokeWidth="2.5" />,
      };
  }
}

// Where each part sits while the mascot is folded into a pill.
const PILL: Record<keyof Parts, { x?: number; y?: number; scale?: number; scaleX?: number; scaleY?: number; rotate?: number; opacity?: number }> = {
  shell: { scaleX: 1.38, scaleY: 0.46, y: -2 },
  visor: { scaleY: 0, opacity: 0 },
  eyeL: { x: -30, y: 2, scale: 1.25 },
  eyeR: { x: 30, y: 2, scale: 1.25 },
  earL: { y: 26, x: 8, rotate: -40, scale: 0.2, opacity: 0 },
  earR: { y: 26, x: -8, rotate: 40, scale: 0.2, opacity: 0 },
  sideL: { x: 18, rotate: 60, scale: 0, opacity: 0 },
  sideR: { x: -18, rotate: -60, scale: 0, opacity: 0 },
};
const HEAD = { x: 0, y: 0, scale: 1, scaleX: 1, scaleY: 1, rotate: 0, opacity: 1 };

// Order the panels lock in: shell first, then the visor drops, eyes slide in, ears and wings pop.
const ORDER: (keyof Parts)[] = ["sideL", "sideR", "earL", "earR", "shell", "visor", "eyeL", "eyeR"];
const DELAY: Record<keyof Parts, number> = { shell: 0, visor: 0.18, eyeL: 0.3, eyeR: 0.34, earL: 0.42, earR: 0.48, sideL: 0.52, sideR: 0.56 };

export function Mascot({
  id,
  size = 120,
  state = "head",
  eyesOn = true,
  blink = false,
  instant = false,
  className,
}: {
  id: MascotId;
  size?: number;
  state?: MascotState;
  eyesOn?: boolean;
  /** Blink every few seconds while awake. */
  blink?: boolean;
  /** Skip the spring (nav icons, tiles). */
  instant?: boolean;
  className?: string;
}) {
  const clip = `shell-${useId().replace(/:/g, "")}`;
  const reduce = useReducedMotion();
  const p = parts(id, clip, eyesOn);
  const [blinking, setBlinking] = useState(false);

  useEffect(() => {
    if (!blink || state !== "head" || reduce) return;
    let t: ReturnType<typeof setTimeout>;
    const loop = () => {
      t = setTimeout(() => {
        setBlinking(true);
        setTimeout(() => setBlinking(false), 140);
        loop();
      }, 2200 + Math.random() * 2600);
    };
    loop();
    return () => clearTimeout(t);
  }, [blink, state, reduce]);

  const spring = (k: keyof Parts): Transition =>
    instant || reduce
      ? { duration: 0 }
      : state === "head"
        ? { type: "spring", stiffness: 420, damping: 22, mass: 0.8, delay: DELAY[k] }
        : { type: "spring", stiffness: 380, damping: 30, delay: (0.56 - DELAY[k]) * 0.5 };

  return (
    <svg viewBox="0 0 120 120" width={size} height={size} className={className} style={{ overflow: "visible" }} aria-hidden>
      <defs>
        <clipPath id={clip}>
          <rect x="18" y="30" width="84" height="74" rx={id === "bot" ? 22 : 30} />
        </clipPath>
      </defs>
      {ORDER.map((k) => {
        const isEye = k === "eyeL" || k === "eyeR";
        const target = state === "head" ? HEAD : { ...HEAD, ...PILL[k] };
        return (
          <motion.g
            key={k}
            initial={false}
            animate={{ ...target, ...(isEye && blinking ? { scaleY: 0.1 } : {}) }}
            transition={isEye && blinking ? { duration: 0.07 } : spring(k)}
            style={{ transformBox: "fill-box", transformOrigin: k === "shell" ? "50% 50%" : "center" }}
          >
            {p[k]}
          </motion.g>
        );
      })}
    </svg>
  );
}
