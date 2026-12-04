import "server-only";
import type { SignupResult } from "./store";

// Emails NOTIFY_EMAIL about each new signup, through Resend (https://resend.com).
// Needs RESEND_API_KEY and NOTIFY_EMAIL. Without a verified domain, Resend only delivers
// from onboarding@resend.dev to the address the Resend account was created with.
// If either variable is missing this does nothing; signups are stored either way.
export async function notifySignup(email: string, result: SignupResult, referredBy: string | null, assistantName: string, mascot: string) {
  const key = process.env.RESEND_API_KEY;
  const to = process.env.NOTIFY_EMAIL;
  if (!key || !to) return;

  const from = process.env.NOTIFY_FROM ?? "Bumblebee waitlist <onboarding@resend.dev>";
  const lines = [
    `${email} joined the waitlist.`,
    `Position: #${result.position}`,
    `Wants to call it "${assistantName}" (mascot: ${mascot}).`,
    referredBy ? `Referred by code: ${referredBy}` : "Came in directly (no referral).",
  ];

  try {
    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        from,
        to: [to],
        subject: `Waitlist #${result.position}: ${email}`,
        text: lines.join("\n"),
      }),
    });
    if (!res.ok) console.error("[notify] Resend failed", res.status, (await res.text()).slice(0, 200));
  } catch (err) {
    console.error("[notify] Resend request failed", err);
  }
}
