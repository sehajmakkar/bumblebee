import { randomUUID } from "node:crypto";
import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { put } from "@vercel/blob";

// Storage. On Vercel: one private JSON blob per signup in the "broski-waitlist"
// Blob store (BLOB_READ_WRITE_TOKEN is set by the store connection; private
// means no public URL). Locally, with no token: one JSON line per signup in
// web/.data/ (gitignored). The email never goes into a pathname.
const DATA_DIR = path.join(process.cwd(), ".data");
const FILE = path.join(DATA_DIR, "waitlist.jsonl");

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export async function POST(request: Request) {
  let body: Record<string, unknown>;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Bad request." }, { status: 400 });
  }

  const email = String(body.email ?? "").trim().toLowerCase();
  if (email.length > 254 || !EMAIL.test(email)) {
    return Response.json({ error: "That email doesn't look right." }, { status: 400 });
  }

  // What they named their assistant is product research: keep it, trimmed.
  const row = {
    email,
    name: String(body.name ?? "").slice(0, 24),
    mascot: String(body.mascot ?? "").slice(0, 16),
    voice: String(body.voice ?? "").slice(0, 16),
    at: new Date().toISOString(),
  };

  try {
    if (process.env.BLOB_READ_WRITE_TOKEN) {
      await put(`waitlist/${row.at}-${randomUUID().slice(0, 8)}.json`, JSON.stringify(row), {
        access: "private",
        contentType: "application/json",
        addRandomSuffix: false,
      });
    } else {
      await mkdir(DATA_DIR, { recursive: true });
      await appendFile(FILE, `${JSON.stringify(row)}\n`, "utf8");
    }
  } catch {
    return Response.json({ error: "Couldn't save that. Try again in a bit." }, { status: 500 });
  }
  return Response.json({ ok: true });
}
