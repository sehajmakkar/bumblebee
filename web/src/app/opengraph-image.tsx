import { readFile } from "node:fs/promises";
import path from "node:path";
import { ImageResponse } from "next/og";

// The link preview (X, LinkedIn, WhatsApp, Slack, iMessage): the hero's marble
// sculpture on the right, the headline on the empty wall at the left.
// Rendered once at build time.
export const alt = "Broski: talk to your Mac in Hinglish. It does the clicking.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const WALL = "#1d1d1e";

export default async function Image() {
  const jpg = await readFile(path.join(process.cwd(), "src/assets/hero-marble.jpg"));
  const src = `data:image/jpeg;base64,${jpg.toString("base64")}`;

  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", position: "relative", background: WALL }}>
        {/* 1536×864 scaled to 560 tall, anchored bottom-right */}
        <img src={src} width={996} height={560} style={{ position: "absolute", right: 0, bottom: 0 }} />
        {/* blend the image's left and top edges into the wall */}
        <div
          style={{
            position: "absolute",
            left: 204,
            bottom: 0,
            width: 260,
            height: 560,
            background: `linear-gradient(90deg, ${WALL}, rgba(29,29,30,0))`,
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 70,
            width: 1200,
            height: 140,
            background: `linear-gradient(180deg, ${WALL}, rgba(29,29,30,0))`,
          }}
        />

        <div style={{ position: "absolute", left: 64, top: 56, display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 20, letterSpacing: 5, color: "rgba(255,255,255,0.55)" }}>MACOS · VOICE AGENT</div>
          <div style={{ marginTop: 18, fontSize: 64, lineHeight: 1.02, letterSpacing: -2.5, color: "#f4f4f5", fontWeight: 600 }}>
            Talk to your Mac.
          </div>
          <div style={{ fontSize: 64, lineHeight: 1.02, letterSpacing: -2.5, color: "rgba(255,255,255,0.5)", fontWeight: 600 }}>
            It does the clicking.
          </div>
        </div>

        <div style={{ position: "absolute", left: 64, bottom: 52, display: "flex", alignItems: "center", gap: 14 }}>
          <svg width="34" height="34" viewBox="0 0 24 24">
            <rect x="0.5" y="0.5" width="23" height="23" rx="6" fill="#16171a" stroke="rgba(255,255,255,0.18)" />
            <path d="M7 5.5 L7 17.5 L10.2 14.6 L12.4 19.2 L14.5 18.3 L12.4 13.8 L16.6 13.6 Z" fill="#c6f36d" />
          </svg>
          <div style={{ fontSize: 28, color: "#f4f4f5", fontWeight: 600, letterSpacing: -0.5 }}>broski</div>
          <div style={{ fontSize: 22, color: "rgba(255,255,255,0.5)", marginLeft: 6 }}>Hinglish voice agent</div>
        </div>
      </div>
    ),
    size,
  );
}
