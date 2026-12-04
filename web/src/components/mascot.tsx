"use client";

import { motion, useReducedMotion } from "motion/react";
import { mascots, type MascotId } from "@/config/site";

const bodies: Record<MascotId, React.ReactNode> = {
  blob: (
    <path d="M60 10c24 0 46 15 48 42 2 30-18 58-48 58S10 86 12 54C14 26 36 10 60 10Z" />
  ),
  bot: (
    <>
      <line x1="60" y1="6" x2="60" y2="22" strokeWidth="4" strokeLinecap="round" stroke="currentColor" />
      <circle cx="60" cy="7" r="6" />
      <rect x="14" y="22" width="92" height="84" rx="26" />
    </>
  ),
  ghost: (
    <path d="M60 10c27 0 46 20 46 46v50c0 4-5 6-8 3l-7-7-8 8c-2 2-5 2-7 0l-8-8-8 8c-2 2-5 2-7 0l-8-8-8 8c-2 2-5 2-7 0l-7-7c-3-3-9-1-9 3V56C14 30 33 10 60 10Z" />
  ),
  pebble: (
    <>
      <path d="M60 22c2-10 10-16 22-16-1 11-9 17-20 18" />
      <path d="M60 24c30 0 48 12 48 42s-18 42-48 42-48-12-48-42 18-42 48-42Z" />
    </>
  ),
};

const faceY: Record<MascotId, number> = { blob: 56, bot: 60, ghost: 54, pebble: 64 };

export function Mascot({
  id,
  speaking = false,
  size = 96,
  className,
}: {
  id: MascotId;
  speaking?: boolean;
  size?: number;
  className?: string;
}) {
  const reduce = useReducedMotion();
  const m = mascots.find((x) => x.id === id) ?? mascots[0];
  const y = faceY[id];

  return (
    <svg
      viewBox="0 0 120 120"
      width={size}
      height={size}
      className={className}
      role="img"
      aria-label={`${m.label} mascot`}
    >
      <g fill={m.color} style={{ color: m.color }}>
        {bodies[id]}
      </g>
      {/* cheeks */}
      <ellipse cx="36" cy={y + 14} rx="7" ry="4" fill="#fff" opacity="0.28" />
      <ellipse cx="84" cy={y + 14} rx="7" ry="4" fill="#fff" opacity="0.28" />
      {/* eyes */}
      <g className="animate-blink" style={{ transformBox: "fill-box", transformOrigin: "center" }}>
        <ellipse cx="46" cy={y} rx="5.5" ry="7.5" fill="#16140f" />
        <ellipse cx="74" cy={y} rx="5.5" ry="7.5" fill="#16140f" />
        <circle cx="48" cy={y - 3} r="1.8" fill="#fff" />
        <circle cx="76" cy={y - 3} r="1.8" fill="#fff" />
      </g>
      {/* mouth */}
      {speaking && !reduce ? (
        <motion.ellipse
          cx="60"
          cy={y + 17}
          rx="7"
          fill="#16140f"
          initial={{ ry: 2 }}
          animate={{ ry: [2, 6, 3, 7, 2.5, 5, 2] }}
          transition={{ duration: 1.1, repeat: Infinity, ease: "easeInOut" }}
        />
      ) : (
        <path
          d={`M52 ${y + 14} q8 7 16 0`}
          stroke="#16140f"
          strokeWidth="3.5"
          strokeLinecap="round"
          fill="none"
        />
      )}
    </svg>
  );
}
