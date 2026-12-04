import type { Metadata } from "next";
import { Cal_Sans, Caveat, Plus_Jakarta_Sans } from "next/font/google";
import { brand } from "@/config/site";
import "./globals.css";

const cal = Cal_Sans({ subsets: ["latin"], weight: "400", variable: "--font-cal" });
const jakarta = Plus_Jakarta_Sans({ subsets: ["latin"], weight: "variable", variable: "--font-jakarta" });
const caveat = Caveat({ subsets: ["latin"], weight: "variable", variable: "--font-caveat" });

export const metadata: Metadata = {
  title: `${brand.name}: bol de, kar dega`,
  description:
    "Broski is a voice buddy for your Mac. Talk in Hinglish, it answers in under a second and does the clicking. Join the waitlist.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${cal.variable} ${jakarta.variable} ${caveat.variable}`}>
      <body>{children}</body>
    </html>
  );
}
