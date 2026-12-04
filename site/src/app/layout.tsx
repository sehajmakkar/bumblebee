import type { Metadata } from "next";
import { Geist_Mono, Instrument_Serif, Inter, Inter_Tight } from "next/font/google";
import { AssistantProvider } from "@/components/assistant-context";
import "./globals.css";

const display = Inter_Tight({ variable: "--nf-display", subsets: ["latin"], weight: ["500", "600", "700", "800", "900"] });
const body = Inter({ variable: "--nf-body", subsets: ["latin"] });
const serif = Instrument_Serif({ variable: "--nf-serif", subsets: ["latin"], weight: "400", style: ["normal", "italic"] });
const mono = Geist_Mono({ variable: "--nf-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Bumblebee: a voice assistant for your Mac that you name",
  description:
    "Name it, give it a mascot, and talk to it in Hinglish. It answers in under a second, stops when you say ruko, and does the work on your Mac after asking out loud. Join the waitlist.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${display.variable} ${body.variable} ${serif.variable} ${mono.variable} antialiased`}>
        <AssistantProvider>{children}</AssistantProvider>
      </body>
    </html>
  );
}
