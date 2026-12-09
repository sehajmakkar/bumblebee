"use client";

import { useId, useState } from "react";
import { Plus } from "lucide-react";
import { faqs } from "@/config/site";

// A plain list: press a question, the answer opens under it. One open at a time.
export function Faq() {
  const [open, setOpen] = useState<number | null>(null);
  const id = useId();
  return (
    <div className="border-b border-white/10">
      {faqs.map((f, i) => {
        const on = open === i;
        return (
          <div key={f.q} className="border-t border-white/10">
            <h3>
              <button
                type="button"
                id={`${id}-q${i}`}
                aria-expanded={on}
                aria-controls={`${id}-a${i}`}
                onClick={() => setOpen(on ? null : i)}
                className="flex w-full cursor-pointer items-center justify-between gap-4 py-4 text-left text-[16.5px] tracking-[-0.01em] md:py-5 md:text-[18px]"
              >
                {f.q}
                <Plus aria-hidden className={`size-[18px] shrink-0 text-fg-3 transition-transform duration-200 ${on ? "rotate-45" : ""}`} strokeWidth={1.8} />
              </button>
            </h3>
            <div
              id={`${id}-a${i}`}
              role="region"
              aria-labelledby={`${id}-q${i}`}
              inert={!on}
              className={`grid transition-[grid-template-rows] duration-200 ease-out ${on ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}
            >
              <div className="overflow-hidden">
                <p className="max-w-xl pb-5 text-[15px] leading-relaxed text-fg-2">{f.a}</p>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
