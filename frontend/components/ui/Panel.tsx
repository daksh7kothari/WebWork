import { ReactNode } from "react";

type PanelProps = {
  children: ReactNode;
  ghost?: "red" | "blue";
  className?: string;
};

/** Hard-bordered rectangle with a flat offset colour ghost. No blur, no gradient. */
export function Panel({ children, ghost = "red", className = "" }: PanelProps) {
  return (
    <div className={`panel ${ghost === "blue" ? "panel--b" : ""} relative p-5 pt-8 ${className}`}>
      {children}
    </div>
  );
}
