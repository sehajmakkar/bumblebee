import type { Metadata } from "next";
import { Geist, Geist_Mono, Instrument_Serif } from "next/font/google";
import { brand } from "@/config/site";
import "./globals.css";

const geist = Geist({ subsets: ["latin"], variable: "--font-geist" });
const mono = Geist_Mono({ subsets: ["latin"], variable: "--font-geist-mono" });
// Museum labels and the italic half of section titles: the "old marble" voice.
const serif = Instrument_Serif({ subsets: ["latin"], weight: "400", style: ["normal", "italic"], variable: "--font-instrument-serif" });

const title = `${brand.name}: a Hinglish voice agent for your Mac`;
const description =
  "Talk to your Mac in Hinglish. Broski answers in under a second, does the clicking, and asks before anything that sends, deletes or buys. Join the waitlist.";

// Absolute URLs for the link preview: the production domain on Vercel,
// localhost in dev. The OG image itself comes from app/opengraph-image.tsx.
const site = process.env.VERCEL_PROJECT_PRODUCTION_URL
  ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
  : "http://localhost:3210";

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title,
  description,
  applicationName: brand.name,
  openGraph: {
    type: "website",
    url: "/",
    siteName: brand.name,
    title,
    description: "Talk to your Mac in Hinglish. It does the clicking, and asks out loud before anything that sends, deletes or buys.",
    locale: "en_IN",
  },
  twitter: {
    card: "summary_large_image",
    title,
    description: "Talk to your Mac in Hinglish. It does the clicking.",
  },
};

export const viewport = { themeColor: "#0a0b0d" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${geist.variable} ${mono.variable} ${serif.variable}`}>
      <body>{children}</body>
    </html>
  );
}
