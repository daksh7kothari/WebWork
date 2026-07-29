import { ReactNode } from "react";

type BadgeProps = {
  children: ReactNode;
  tone?: "hard" | "soft" | "warn";
  className?: string;
};

const TONE_CLASSES: Record<NonNullable<BadgeProps["tone"]>, string> = {
  hard: "bg-ink text-newsprint border-ink",
  soft: "bg-newsprint text-ink border-ink",
  warn: "bg-tangle text-ink border-ink",
};

/** Small mono-uppercase tag — hard/soft constraint labels, warnings, kind labels. */
export function Badge({ children, tone = "soft", className = "" }: BadgeProps) {
  return (
    <span className={`inline-block border px-1.5 py-0.5 font-mono text-xs uppercase ${TONE_CLASSES[tone]} ${className}`}>
      {children}
    </span>
  );
}
