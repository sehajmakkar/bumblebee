"use client";

import { useId, useRef, useState } from "react";
import { GlassActionButton } from "@/components/liquid-glass/glass-action-button";
import { displayName, useAssistant } from "../assistant-provider";
import { useWide } from "../use-wide";

/*
  Email field + Liquid Glass action button (its documented job: one async
  commit whose result shows on the button). Enter in the field presses the
  button, so the button animation runs either way. On an error the button
  says what went wrong and a press tries again.
*/
// deep, vivid, light, pale (the order sweepPage reads them in)
const SWEEP_GREYS = ["#1b1c20", "#6b6e76", "#c9cbd0", "#f4f4f5"] as const;

export function WaitlistForm({ className = "" }: { className?: string }) {
  const { name, color } = useAssistant();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("Try again");
  const [joined, setJoined] = useState(false);
  const wide = useWide();
  const id = useId();
  const form = useRef<HTMLFormElement>(null);

  async function join() {
    if (!form.current?.reportValidity()) {
      setError("Check the email");
      throw new Error("invalid email");
    }
    const res = await fetch("/api/waitlist", {
      method: "POST",
      headers: { "content-type": "application/json" },
      // `mascot` is the stored field name; it now holds the cursor colour.
      body: JSON.stringify({ email, name: displayName(name), mascot: color }),
    });
    if (!res.ok) {
      const msg = (await res.json().catch(() => ({}))).error as string | undefined;
      setError(msg?.includes("email") ? "Check the email" : "Try again");
      throw new Error(msg ?? "failed");
    }
    if (!wide) setJoined(true);
  }

  return (
    <form
      ref={form}
      noValidate
      // Enter in the field clicks the submit button (implicit submission),
      // which runs onAction; the native submit itself is cancelled.
      onSubmit={(e) => e.preventDefault()}
      className={`w-full ${className}`}
    >
      <label htmlFor={id} className="sr-only">Email address</label>
      <div className="flex h-12 items-center gap-2">
        {joined ? (
          <p className="flex h-12 min-w-0 flex-1 items-center truncate rounded-full border border-white/15 bg-black/30 px-5 text-left text-[15px] text-fg-2 backdrop-blur-md">
            <span className="truncate text-fg">{email}</span>
          </p>
        ) : (
        <input
          id={id}
          type="email"
          required
          autoComplete="email"
          placeholder="you@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="h-12 min-w-0 flex-1 rounded-full border border-white/15 bg-black/30 px-5 text-[15px] text-fg outline-none backdrop-blur-md placeholder:text-fg-3 focus:border-white/35"
        />
        )}
        <GlassActionButton
          type="submit"
          size="lg"
          material="tinted"
          className="shrink-0 bg-white text-neutral-950"
          pendingLabel="Joining"
          successLabel="You're in"
          errorLabel={error}
          onAction={join}
          // The kit's page turn: the page leans in while the request runs,
          // then a band crosses it and the "on the list" state lands behind
          // it. Greys only, so it stays in the graphite page's palette.
          // Desktop only: on a phone the whole screen moving is too much.
          sweep={wide ? { from: "center", colors: SWEEP_GREYS, change: () => setJoined(true) } : undefined}
        >
          Join
        </GlassActionButton>
      </div>
    </form>
  );
}
