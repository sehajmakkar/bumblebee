import type { Metadata } from "next";
import { Anek_Devanagari, Doto, Instrument_Sans, Martian_Mono } from "next/font/google";
import { brand } from "@/config/site";
import "./globals.css";

const doto = Doto({ subsets: ["latin"], weight: "variable", variable: "--font-doto" });
const martian = Martian_Mono({ subsets: ["latin"], weight: "variable", variable: "--font-martian" });
const sans = Instrument_Sans({ subsets: ["latin"], weight: "variable", variable: "--font-isans" });
const anek = Anek_Devanagari({
  subsets: ["devanagari", "latin"],
  weight: "variable",
  variable: "--font-anek",
});

export const metadata: Metadata = {
  title: `${brand.name}: talk to your Mac in Hinglish`,
  description:
    "A voice assistant for your Mac. Talk in Hinglish, it answers in under a second and does the clicking. Name it whatever you like. Join the waitlist.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${doto.variable} ${martian.variable} ${sans.variable} ${anek.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
