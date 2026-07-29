import { ButtonHTMLAttributes } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement>;

/**
 * The one button variant: web-red fill, ink border, white Anton uppercase
 * text, 3px offset ghost that collapses to 1px on press so it visibly gives.
 */
export function Button({ className = "", children, ...props }: ButtonProps) {
  return (
    <button
      className={`bg-web-red border-2 border-ink rounded-[2px] px-4 py-2 font-display uppercase tracking-tight text-white shadow-[3px_3px_0_var(--ink)] transition-[box-shadow,transform] duration-100 active:translate-x-[2px] active:translate-y-[2px] active:shadow-[1px_1px_0_var(--ink)] disabled:opacity-50 disabled:cursor-not-allowed ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
