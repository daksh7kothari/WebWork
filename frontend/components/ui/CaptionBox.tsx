import { ReactNode } from "react";

type CaptionBoxProps = {
  children: ReactNode;
  className?: string;
};

/**
 * Comic caption box for section headers. Place as a child of a `relative`-
 * positioned Panel — it overlaps the panel's top-left corner by design.
 * This is the one place the grid alignment is allowed to break.
 */
export function CaptionBox({ children, className = "" }: CaptionBoxProps) {
  return (
    <div
      className={`caption-box absolute -top-3 -left-3 z-10 px-3 py-1 font-display uppercase text-sm tracking-tight ${className}`}
    >
      {children}
    </div>
  );
}
