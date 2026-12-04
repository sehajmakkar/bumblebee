import "server-only";
import { promises as fs } from "fs";
import os from "os";
import path from "path";
import { randomBytes } from "crypto";
import { createClient } from "redis";

// Waitlist storage.
//  - Production: Redis at REDIS_URL. Keys are prefixed "bb:" so the database can be shared.
//      bb:signups  hash   email -> JSON Signup
//      bb:seq      int    last position handed out
//  - Local dev (no REDIS_URL): .data/db.json. Serverless hosts wipe this, so production needs Redis.

export interface SignupInput {
  email: string;
  referredBy: string | null;
  // What they want to call their assistant, and which mascot they picked.
  assistantName: string;
  mascot: string;
}

export interface Signup {
  email: string;
  position: number;
  refCode: string;
  referredBy: string | null;
  assistantName: string;
  mascot: string;
  at: string;
}

export interface SignupResult {
  position: number;
  refCode: string;
  existing: boolean;
}

interface Store {
  addSignup(s: SignupInput): Promise<SignupResult>;
  count(): Promise<number>;
  list(): Promise<Signup[]>;
  /** Removes one signup (spam, tests). Returns whether it existed. */
  remove(email: string): Promise<boolean>;
}

function newRefCode(): string {
  const alphabet = "abcdefghjkmnpqrstuvwxyz23456789";
  let out = "";
  for (const b of randomBytes(8)) out += alphabet[b % alphabet.length];
  return out;
}

/* ------------------------------------ Redis ---------------------------------- */

const HASH = "bb:signups";
const SEQ = "bb:seq";

function redisStore(url: string): Store {
  // One short-lived connection per call: simple and safe on serverless.
  async function withRedis<T>(fn: (r: ReturnType<typeof createClient>) => Promise<T>): Promise<T> {
    const r = createClient({ url, socket: { connectTimeout: 4000 } });
    r.on("error", () => {}); // surfaced through the awaited command instead
    await r.connect();
    try {
      return await fn(r);
    } finally {
      await r.quit().catch(() => r.disconnect());
    }
  }

  const parse = (raw: string) => JSON.parse(raw) as Signup;

  return {
    addSignup(s) {
      return withRedis(async (r) => {
        const found = await r.hGet(HASH, s.email);
        if (found) {
          const row = parse(found);
          return { position: row.position, refCode: row.refCode, existing: true };
        }
        const row: Signup = {
          email: s.email,
          position: await r.incr(SEQ),
          refCode: newRefCode(),
          referredBy: s.referredBy,
          assistantName: s.assistantName,
          mascot: s.mascot,
          at: new Date().toISOString(),
        };
        // HSETNX guards against two requests for the same email racing past the check above.
        if (!(await r.hSetNX(HASH, s.email, JSON.stringify(row)))) {
          const winner = parse((await r.hGet(HASH, s.email))!);
          return { position: winner.position, refCode: winner.refCode, existing: true };
        }
        return { position: row.position, refCode: row.refCode, existing: false };
      });
    },

    count() {
      return withRedis((r) => r.hLen(HASH));
    },

    list() {
      return withRedis(async (r) =>
        Object.values(await r.hGetAll(HASH))
          .map(parse)
          .sort((a, b) => a.position - b.position),
      );
    },

    remove(email) {
      return withRedis(async (r) => {
        const raw = await r.hGet(HASH, email);
        if (!raw || (await r.hDel(HASH, email)) === 0) return false;
        // Hand the number back if this was the newest signup (a test or instant spam),
        // so the next real person doesn't skip a position. WATCH makes this a no-op if
        // someone signs up in between.
        const { position } = parse(raw);
        await r.watch(SEQ);
        if (Number(await r.get(SEQ)) === position) {
          await r.multi().decr(SEQ).exec().catch(() => null);
        } else {
          await r.unwatch();
        }
        return true;
      });
    },
  };
}

/* --------------------------------- Local file -------------------------------- */

type FileDB = { signups: Signup[] };

function fileStore(): Store {
  const dir = process.env.VERCEL ? path.join(os.tmpdir(), "bumblebee-waitlist") : path.join(process.cwd(), ".data");
  const file = path.join(dir, "db.json");
  let queue: Promise<unknown> = Promise.resolve();

  async function read(): Promise<FileDB> {
    try {
      return JSON.parse(await fs.readFile(file, "utf8")) as FileDB;
    } catch {
      return { signups: [] };
    }
  }

  return {
    async count() {
      await queue;
      return (await read()).signups.length;
    },

    async list() {
      await queue;
      return (await read()).signups;
    },

    remove(email) {
      const run = queue.then(async () => {
        const db = await read();
        const before = db.signups.length;
        db.signups = db.signups.filter((x) => x.email !== email);
        if (db.signups.length === before) return false;
        await fs.writeFile(file, JSON.stringify(db, null, 2));
        return true;
      });
      queue = run.catch(() => undefined);
      return run;
    },

    addSignup(s) {
      // Serialize writes so concurrent requests don't clobber each other.
      const run = queue.then(async () => {
        const db = await read();
        const found = db.signups.find((x) => x.email === s.email);
        if (found) return { refCode: found.refCode, position: found.position, existing: true };
        const row: Signup = {
          email: s.email,
          position: db.signups.length + 1,
          refCode: newRefCode(),
          referredBy: s.referredBy,
          assistantName: s.assistantName,
          mascot: s.mascot,
          at: new Date().toISOString(),
        };
        db.signups.push(row);
        await fs.mkdir(dir, { recursive: true });
        await fs.writeFile(file, JSON.stringify(db, null, 2));
        return { refCode: row.refCode, position: row.position, existing: false };
      });
      queue = run.catch(() => undefined);
      return run;
    },
  };
}

/* ----------------------------------------------------------------------------- */

let cached: Store | null = null;

/** On Vercel without Redis, signups would land in a temp file that gets wiped. Refuse them instead. */
export function storageReady(): boolean {
  return Boolean(process.env.REDIS_URL ?? process.env.STORAGE_URL ?? process.env.KV_URL) || !process.env.VERCEL;
}

export function getStore(): Store {
  if (cached) return cached;
  const url = process.env.REDIS_URL ?? process.env.STORAGE_URL ?? process.env.KV_URL;
  if (url) {
    cached = redisStore(url);
  } else {
    if (process.env.VERCEL) {
      console.warn("[store] REDIS_URL not set. Signups go to a temporary file and will NOT persist.");
    }
    cached = fileStore();
  }
  return cached;
}
