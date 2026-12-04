import { timingSafeEqual } from "crypto";
import { getStore } from "@/lib/store";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

// Private CSV export of the whole waitlist: /api/waitlist/export?key=<ADMIN_KEY>
// Includes how many people each person referred, so you can invite top referrers first.

function allowed(given: string | null): boolean {
  const key = process.env.ADMIN_KEY;
  if (!key || !given) return false;
  const a = Buffer.from(given);
  const b = Buffer.from(key);
  return a.length === b.length && timingSafeEqual(a, b);
}

const cell = (v: string | number | null) => {
  const s = v === null ? "" : String(v);
  // Quote, and defuse spreadsheet formulas.
  return `"${(/^[=+\-@]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`;
};

export async function GET(req: Request) {
  if (!allowed(new URL(req.url).searchParams.get("key"))) {
    return new Response("Not found", { status: 404 });
  }

  const rows = await getStore().list();
  const referrals = new Map<string, number>();
  for (const r of rows) if (r.referredBy) referrals.set(r.referredBy, (referrals.get(r.referredBy) ?? 0) + 1);

  const csv = [
    ["position", "email", "joined_at", "referrals", "ref_code", "referred_by", "assistant_name", "mascot"].join(","),
    ...rows.map((r) =>
      [r.position, r.email, r.at, referrals.get(r.refCode) ?? 0, r.refCode, r.referredBy, r.assistantName ?? "", r.mascot ?? ""].map(cell).join(","),
    ),
  ].join("\n");

  return new Response(csv, {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="waitlist-${new Date().toISOString().slice(0, 10)}.csv"`,
      "Cache-Control": "no-store",
    },
  });
}

// Remove one signup (spam, tests): DELETE /api/waitlist/export?key=<ADMIN_KEY>&email=<email>
export async function DELETE(req: Request) {
  const params = new URL(req.url).searchParams;
  if (!allowed(params.get("key"))) return new Response("Not found", { status: 404 });
  const email = (params.get("email") ?? "").trim().toLowerCase();
  if (!email) return Response.json({ error: "email is required" }, { status: 400 });
  return Response.json({ removed: await getStore().remove(email) });
}
