"use client";

import { useState } from "react";
import ConstraintInput from "./ConstraintInput";
import { SpiderMark } from "@/components/ui";
import { useWebStore } from "@/lib/store";

/** Floating corner assistant — wraps ConstraintInput (the natural-language
 * constraint compiler) behind a spider-logo toggle button, so it reads as a
 * chat bot rather than an inline sidebar form. */
export function BotWidget() {
  const [open, setOpen] = useState(false);
  const addConstraint = useWebStore((s) => s.addConstraint);

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end gap-3">
      {open && (
        <div className="w-80 border-2 border-ink bg-paper-2 shadow-[4px_4px_0_var(--web-blue)]">
          <div className="flex items-center justify-between border-b-2 border-ink bg-ink px-3 py-2">
            <span className="font-display text-xs uppercase tracking-tight text-newsprint">
              The Weaver
            </span>
            <button
              onClick={() => setOpen(false)}
              aria-label="Close the assistant"
              className="font-mono text-sm leading-none text-newsprint/70 hover:text-newsprint"
            >
              ✕
            </button>
          </div>
          <div className="p-3">
            <ConstraintInput onAdd={addConstraint} />
          </div>
        </div>
      )}

      <button
        onClick={() => setOpen((v) => !v)}
        aria-label={open ? "Close the assistant" : "Open the assistant"}
        className="flex h-16 w-16 items-center justify-center rounded-full border-2 border-ink bg-web-red shadow-[3px_3px_0_var(--ink)] transition-transform hover:scale-105 active:scale-95"
      >
        <SpiderMark size={34} className="pointer-events-none select-none text-newsprint" />
      </button>
    </div>
  );
}
