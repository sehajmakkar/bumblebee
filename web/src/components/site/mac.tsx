// Pieces of real macOS (Sequoia): window chrome, the system and Terminal fonts,
// the Dock with the real app icons (extracted from this Mac's own app bundles,
// public/mac/*.png). Used by the hero desktop and the pointing room.

export const SYSTEM_FONT = '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", system-ui, sans-serif';
export const TERM_FONT = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, monospace';

// The real button colours, each with its darker 0.5 px rim.
export function TrafficLights({ size = 12 }: { size?: number }) {
  return (
    <span className="flex items-center" style={{ gap: size * 0.67 }}>
      {[
        ["#ff5f57", "#e0443e"],
        ["#febc2e", "#dea123"],
        ["#28c840", "#1aab29"],
      ].map(([fill, rim]) => (
        <span key={fill} className="rounded-full" style={{ width: size, height: size, background: fill, boxShadow: `inset 0 0 0 0.5px ${rim}` }} />
      ))}
    </span>
  );
}

// A standard titled window. `body` is the content's own background (Terminal
// profiles keep the light title bar of a light-mode Mac).
export function MacWindow({
  title,
  body = "#ffffff",
  className = "",
  style,
  children,
}: {
  title: string;
  body?: string;
  className?: string;
  style?: React.CSSProperties;
  children: React.ReactNode;
}) {
  return (
    <div
      className={`flex flex-col overflow-hidden rounded-[10px] shadow-[0_0_0_0.5px_rgb(0_0_0/0.22),0_18px_48px_-8px_rgb(0_0_0/0.32)] ${className}`}
      style={{ background: body, fontFamily: SYSTEM_FONT, ...style }}
    >
      <div className="relative flex h-[28px] shrink-0 items-center border-b border-black/[0.09] bg-[#ececec] px-[9px]">
        <TrafficLights />
        <span className="pointer-events-none absolute inset-x-[70px] truncate text-center text-[13px] font-semibold text-[#4d4d4d]">{title}</span>
      </div>
      {children}
    </div>
  );
}

export const DOCK_APPS = [
  { id: "finder", label: "Finder" },
  { id: "safari", label: "Safari" },
  { id: "messages", label: "Messages" },
  { id: "mail", label: "Mail" },
  { id: "calendar", label: "Calendar" },
  { id: "notes", label: "Notes" },
  { id: "terminal", label: "Terminal" },
  { id: "settings", label: "System Settings" },
] as const;

export function Dock({ running, size = 48 }: { running: string[]; size?: number }) {
  return (
    <div
      className="flex items-end gap-[6px] rounded-[18px] border border-white/45 bg-white/30 px-[6px] pb-[5px] pt-[5px] shadow-[0_10px_30px_-10px_rgb(0_0_0/0.35)] backdrop-blur-xl"
      aria-hidden
    >
      {DOCK_APPS.map((a) => (
        <span key={a.id} className="relative flex flex-col items-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`/mac/${a.id}.png`} alt="" width={size} height={size} draggable={false} className="block" />
          <span className={`mt-[2px] size-[4px] rounded-full ${running.includes(a.id) ? "bg-black/60" : "bg-transparent"}`} />
        </span>
      ))}
      <span className="mx-[2px] mb-[9px] h-[42px] w-px self-end bg-black/15" />
      <span className="relative flex flex-col items-center">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/mac/trash.png" alt="" width={size} height={size} draggable={false} className="block" />
        <span className="mt-[2px] size-[4px]" />
      </span>
    </div>
  );
}

// The Apple logo as a menu-bar glyph.
export function AppleLogo({ size = 14 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 814 1000" aria-hidden>
      <path
        fill="currentColor"
        d="M788 341c-6 4-110 63-110 193 0 151 132 204 136 206-1 3-21 73-70 145-44 63-90 126-160 126s-88-41-169-41c-79 0-107 42-171 42s-109-58-160-130C25 798 0 659 0 528 0 317 137 205 272 205c72 0 132 47 177 47 43 0 110-50 192-50 31 0 143 3 217 109zM554 159c33-40 57-95 57-150 0-8-1-15-2-21-54 2-118 36-157 81-30 34-59 89-59 145 0 8 1 17 2 19 3 1 9 2 14 2 49 0 110-33 145-76z"
      />
    </svg>
  );
}

// Real output: `npm run dev` on a script running `node server.js` while port 3000
// is taken (Node 20.20.0 on macOS, captured Dec 8, 2026; only the user's path is
// replaced). `g` groups lines that mean the same thing to the agent.
export const PROMPT = "you@MacBook-Pro shop % ";
export const NODE_EADDRINUSE: { t: string; g: string }[] = [
  { t: `${PROMPT}npm run dev`, g: "cmd" },
  { t: "", g: "" },
  { t: "> shop@1.0.0 dev", g: "npm" },
  { t: "> node server.js", g: "npm" },
  { t: "", g: "" },
  { t: "node:events:502", g: "ev" },
  { t: "      throw er; // Unhandled 'error' event", g: "ev" },
  { t: "      ^", g: "ev" },
  { t: "", g: "" },
  { t: "Error: listen EADDRINUSE: address already in use :::3000", g: "err" },
  { t: "    at Server.setupListenHandle [as _listen2] (node:net:1908:16)", g: "at" },
  { t: "    at listenInCluster (node:net:1965:12)", g: "at" },
  { t: "    at Server.listen (node:net:2067:7)", g: "at" },
  { t: "    at Object.<anonymous> (/Users/you/code/shop/server.js:1:53)", g: "at" },
  { t: "    at Module._compile (node:internal/modules/cjs/loader:1521:14)", g: "at" },
  { t: "    at Module._extensions..js (node:internal/modules/cjs/loader:1623:10)", g: "at" },
  { t: "    at Module.load (node:internal/modules/cjs/loader:1266:32)", g: "at" },
  { t: "    at Module._load (node:internal/modules/cjs/loader:1091:12)", g: "at" },
  { t: "    at Function.executeUserEntryPoint [as runMain] (node:internal/modules/run_main:164:12)", g: "at" },
  { t: "    at node:internal/main/run_main_module:28:49", g: "at" },
  { t: "Emitted 'error' event on Server instance at:", g: "ev" },
  { t: "    at emitErrorNT (node:net:1944:8)", g: "at" },
  { t: "    at process.processTicksAndRejections (node:internal/process/task_queues:82:21) {", g: "at" },
  { t: "  code: 'EADDRINUSE',", g: "obj" },
  { t: "  errno: -48,", g: "obj" },
  { t: "  syscall: 'listen',", g: "obj" },
  { t: "  address: '::',", g: "obj" },
  { t: "  port: 3000", g: "obj" },
  { t: "}", g: "obj" },
  { t: "", g: "" },
  { t: "Node.js v20.20.0", g: "ver" },
  { t: PROMPT, g: "prompt" },
];
