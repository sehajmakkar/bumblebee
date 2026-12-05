"use client";

import { useId, useState } from "react";
import { ArrowRight, Check } from "lucide-react";
import { displayName, useAssistant } from "../assistant-provider";

export function WaitlistForm({ className = "" }: { className?: string }) {
  const { name, color } = useAssistant();
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "done" | "error">("idle");
  const [error, setError] = useState("");
  const id = useId();

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setState("sending");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "content-type": "application/json" },
        // `mascot` is the stored field name; it now holds the cursor colour.
        body: JSON.stringify({ email, name: displayName(name), mascot: color }),
      });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error ?? "Try again?");
      setState("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Try again?");
      setState("error");
    }
  }

  if (state === "done")
    return (
      <div role="status" className={`flex h-[52px] items-center gap-2.5 rounded-xl border border-line-2 bg-bg-2 px-4 text-[15px] ${className}`}>
        <Check className="size-4 text-signal" strokeWidth={3} /> You&apos;re on the list. {displayName(name)} will say hi.
      </div>
    );

  return (
    <form onSubmit={submit} className={`w-full ${className}`}>
      <label htmlFor={id} className="sr-only">Email address</label>
      <div className="flex h-[52px] gap-1.5 rounded-xl border border-line-2 bg-bg-2 p-1.5 focus-within:border-white/30">
        <input
          id={id}
          type="email"
          required
          autoComplete="email"
          placeholder="you@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="min-w-0 flex-1 bg-transparent px-3 text-[15px] text-fg outline-none placeholder:text-fg-3"
        />
        <button
          type="submit"
          disabled={state === "sending"}
          className="group inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-fg px-4 text-[14px] font-medium text-bg transition hover:bg-white active:scale-[0.97] disabled:opacity-60"
        >
          {state === "sending" ? "Joining…" : "Join the waitlist"}
          <ArrowRight className="size-4 transition group-hover:translate-x-0.5" />
        </button>
      </div>
      {state === "error" && <p className="mt-2 text-left text-[13px] text-[#ff8a8a]">{error}</p>}
    </form>
  );
}
