"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState, type FormEvent } from "react";
import { useAssistant } from "./assistant-context";

type Result = { position: number | null; refCode: string | null; existing?: boolean };

export function WaitlistForm({ tone = "light", id }: { tone?: "light" | "honey"; id?: string }) {
  const { display, mascot } = useAssistant();
  const [email, setEmail] = useState("");
  const [company, setCompany] = useState(""); // honeypot
  const [status, setStatus] = useState<"idle" | "sending" | "done" | "error">("idle");
  const [error, setError] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [ref, setRef] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setRef(new URLSearchParams(location.search).get("ref"));
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setStatus("sending");
    setError("");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, company, ref, assistantName: display, mascot }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Something went wrong.");
      setResult(data);
      setStatus("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
      setStatus("error");
    }
  }

  const shareUrl = result?.refCode && typeof window !== "undefined" ? `${location.origin}/?ref=${result.refCode}` : "";
  const field = tone === "honey" ? "bg-paper/90 ring-ink/15" : "bg-white ring-ink/10";

  return (
    <div id={id} className="w-full max-w-[460px]">
      <AnimatePresence mode="wait" initial={false}>
        {status !== "done" ? (
          <motion.form
            key="form"
            onSubmit={submit}
            exit={{ opacity: 0, y: -8, filter: "blur(4px)" }}
            className={`flex items-center gap-1.5 rounded-full p-1.5 shadow-[0_1px_0_rgba(0,0,0,.04),0_12px_30px_-12px_rgba(20,19,17,.25)] ring-1 ${field}`}
          >
            <label className="sr-only" htmlFor={`${id ?? "wl"}-email`}>
              Email
            </label>
            <input
              id={`${id ?? "wl"}-email`}
              type="email"
              required
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="min-w-0 flex-1 bg-transparent px-4 py-2.5 text-[15px] outline-none placeholder:text-muted"
            />
            <input tabIndex={-1} aria-hidden autoComplete="off" value={company} onChange={(e) => setCompany(e.target.value)} className="hidden" name="company" />
            <button
              type="submit"
              disabled={status === "sending"}
              className="shrink-0 rounded-full bg-ink px-5 py-2.5 text-[15px] font-medium text-paper transition hover:bg-ink-2 active:scale-[.98] disabled:opacity-60"
            >
              {status === "sending" ? "Joining…" : "Join the waitlist"}
            </button>
          </motion.form>
        ) : (
          <motion.div
            key="done"
            initial={{ opacity: 0, y: 10, filter: "blur(6px)" }}
            animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
            className={`rounded-3xl p-5 text-left ring-1 ${field}`}
          >
            <p className="font-display text-xl font-bold tracking-tight">
              {result?.existing ? "You're already in." : "You're in."}{" "}
              {result?.position ? <span className="marker px-1">#{result.position}</span> : null}
            </p>
            <p className="mt-1 text-[15px] text-ink/70">
              We saved <b className="text-ink">{display}</b> for you. Early builds go out in waves, and people who bring friends go first.
            </p>
            {shareUrl ? (
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard.writeText(shareUrl).then(() => setCopied(true));
                  setTimeout(() => setCopied(false), 1600);
                }}
                className="mt-3 w-full truncate rounded-full bg-ink/5 px-4 py-2 text-left font-mono text-[13px] text-ink/80 transition hover:bg-ink/10"
              >
                {copied ? "Copied. Send it to a friend." : shareUrl}
              </button>
            ) : null}
          </motion.div>
        )}
      </AnimatePresence>
      {status === "error" ? <p className="mt-2 text-center text-sm text-red-700">{error}</p> : null}
    </div>
  );
}
