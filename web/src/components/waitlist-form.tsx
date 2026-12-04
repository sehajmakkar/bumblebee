"use client";

import { useId, useState } from "react";
import { ArrowRight, Check } from "lucide-react";
import { displayName, useAssistant } from "./assistant-provider";

type State = "idle" | "sending" | "done" | "error";

export function WaitlistForm({ tone = "light" }: { tone?: "light" | "dark" }) {
  const { name, mascot, voice } = useAssistant();
  const [email, setEmail] = useState("");
  const [state, setState] = useState<State>("idle");
  const [error, setError] = useState("");
  const id = useId();
  const dark = tone === "dark";

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setState("sending");
    setError("");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email, name: displayName(name), mascot, voice }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.error ?? "Something went wrong. Try again?");
      }
      setState("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again?");
      setState("error");
    }
  }

  if (state === "done") {
    return (
      <div
        role="status"
        className={`flex items-center gap-3 rounded-full px-5 py-3.5 text-[15px] ${
          dark ? "bg-white/10 text-paper" : "bg-ink text-paper"
        }`}
      >
        <span className="grid size-6 place-items-center rounded-full bg-signal text-white">
          <Check className="size-3.5" strokeWidth={3} />
        </span>
        You&apos;re on the list. {displayName(name)} will say hi soon.
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="w-full max-w-md">
      <label htmlFor={id} className="sr-only">
        Email address
      </label>
      <div
        className={`flex items-center gap-1.5 rounded-full p-1.5 ring-1 transition focus-within:ring-2 focus-within:ring-signal ${
          dark ? "bg-white/5 ring-white/15" : "bg-card ring-line"
        }`}
      >
        <input
          id={id}
          type="email"
          required
          autoComplete="email"
          placeholder="you@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className={`min-w-0 flex-1 bg-transparent px-4 py-2 text-[15px] outline-none ${
            dark ? "text-paper placeholder:text-white/40" : "placeholder:text-ink-3"
          }`}
        />
        <button
          type="submit"
          disabled={state === "sending"}
          className={`group inline-flex shrink-0 items-center gap-2 rounded-full px-5 py-2.5 text-[15px] font-medium transition disabled:opacity-60 ${
            dark ? "bg-paper text-ink hover:bg-white" : "bg-ink text-paper hover:bg-black"
          }`}
        >
          {state === "sending" ? "Joining…" : "Join the waitlist"}
          <ArrowRight className="size-4 transition group-hover:translate-x-0.5" />
        </button>
      </div>
      <p
        className={`mt-3 pl-4 text-[13px] ${dark ? "text-white/50" : "text-ink-3"}`}
        aria-live="polite"
      >
        {state === "error" ? (
          <span className="text-signal">{error}</span>
        ) : (
          "One email when the first build is ready. No spam."
        )}
      </p>
    </form>
  );
}
