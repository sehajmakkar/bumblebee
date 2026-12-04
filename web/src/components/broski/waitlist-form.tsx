"use client";

import { useId, useState } from "react";
import { ArrowRight } from "lucide-react";
import { PartyPopper } from "trazo-stickers";
import { displayName, useAssistant } from "../assistant-provider";

export function WaitlistForm({ dark = false }: { dark?: boolean }) {
  const { name, partner } = useAssistant();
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
        body: JSON.stringify({ email, name: displayName(name), mascot: partner }),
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
      <div role="status" className={`flex items-center gap-3 rounded-2xl px-5 py-3.5 text-[16px] font-semibold ${dark ? "bg-white text-ink" : "bg-ink text-white"}`}>
        <PartyPopper size={34} /> You&apos;re in. {displayName(name)} will say hi soon.
      </div>
    );

  return (
    <form onSubmit={submit} className="w-full">
      <label htmlFor={id} className="sr-only">Email address</label>
      <div className={`flex gap-2 rounded-2xl p-1.5 ${dark ? "bg-white/15 backdrop-blur" : "border border-line bg-white shadow-[0_10px_30px_-15px_rgb(0_0_0/0.25)]"}`}>
        <input
          id={id}
          type="email"
          required
          autoComplete="email"
          placeholder="you@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className={`min-w-0 flex-1 bg-transparent px-4 text-[16px] outline-none ${dark ? "text-white placeholder:text-white/60" : "placeholder:text-ink-3"}`}
        />
        <button
          type="submit"
          disabled={state === "sending"}
          className={`group inline-flex shrink-0 items-center gap-2 rounded-xl px-5 py-3 text-[15px] font-semibold transition disabled:opacity-60 ${dark ? "bg-white text-ink" : "bg-ink text-white hover:bg-black"}`}
        >
          {state === "sending" ? "Joining…" : "Get early access"}
          <ArrowRight className="size-4 transition group-hover:translate-x-0.5" />
        </button>
      </div>
      {state === "error" && <p className="mt-2 text-left text-[13px] text-[#c2410c]">{error}</p>}
    </form>
  );
}
