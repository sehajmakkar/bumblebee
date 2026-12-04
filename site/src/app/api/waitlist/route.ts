import { after, NextResponse } from "next/server";
import { notifySignup } from "@/lib/notify";
import { getStore, storageReady } from "@/lib/store";
import { DEFAULT_NAME, mascots } from "@/config/site";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const REF_RE = /^[a-z0-9]{4,16}$/;
const NAME_RE = /^[\p{L}\p{M}][\p{L}\p{M}\p{N} .'-]{0,23}$/u;

export async function POST(req: Request) {
  const body = (await req.json().catch(() => null)) as Record<string, unknown> | null;
  if (!body) return NextResponse.json({ error: "Invalid request." }, { status: 400 });

  // Honeypot: hidden from people, bots fill it in.
  if (typeof body.company === "string" && body.company.trim() !== "") {
    return NextResponse.json({ position: null, refCode: null });
  }

  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  if (!EMAIL_RE.test(email) || email.length > 254) {
    return NextResponse.json({ error: "That email doesn't look right." }, { status: 400 });
  }
  const referredBy = typeof body.ref === "string" && REF_RE.test(body.ref) ? body.ref : null;
  // The name they want for their assistant: letters, spaces, a few marks, 1-24 chars.
  const rawName = typeof body.assistantName === "string" ? body.assistantName.trim().replace(/\s+/g, " ") : "";
  const assistantName = NAME_RE.test(rawName) ? rawName : DEFAULT_NAME;
  const mascot = mascots.some((m) => m.id === body.mascot) ? String(body.mascot) : mascots[0].id;

  if (!storageReady()) {
    console.error("[waitlist] REDIS_URL is not set; refusing signup so it isn't lost");
    return NextResponse.json({ error: "The waitlist opens in a few minutes. Try again shortly." }, { status: 503 });
  }

  try {
    const result = await getStore().addSignup({ email, referredBy, assistantName, mascot });
    // Email the owner after the response is sent, so the visitor never waits on it.
    if (!result.existing) after(() => notifySignup(email, result, referredBy, assistantName, mascot));
    return NextResponse.json(result);
  } catch (err) {
    console.error("[waitlist] signup failed", err);
    return NextResponse.json({ error: "Something went wrong. Try again in a moment." }, { status: 500 });
  }
}
