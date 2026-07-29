type IconProps = { className?: string; size?: number };

/** Original 8-legged spider mark. Flat ink silhouette, no gradients — sits next to the wordmark. */
export function SpiderMark({ className = "", size = 28 }: IconProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      width={size}
      height={size}
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
    >
      <ellipse cx="16" cy="13" rx="4.2" ry="5.2" fill="currentColor" stroke="none" />
      <ellipse cx="16" cy="21.5" rx="6" ry="6.5" fill="currentColor" stroke="none" />
      <path d="M13 10 L4 5" />
      <path d="M13 13 L2 12" />
      <path d="M13.5 17 L3 19" />
      <path d="M14.5 20.5 L5 26" />
      <path d="M19 10 L28 5" />
      <path d="M19 13 L30 12" />
      <path d="M18.5 17 L29 19" />
      <path d="M17.5 20.5 L27 26" />
      <circle cx="14" cy="11.5" r="0.9" fill="var(--newsprint)" stroke="none" />
      <circle cx="18" cy="11.5" r="0.9" fill="var(--newsprint)" stroke="none" />
    </svg>
  );
}

/**
 * Quarter-web radiating from a corner — pure line art, ink at low opacity.
 * Fixed + pointer-events-none: it sits behind everything, decoration only.
 */
export function CornerWeb({ className = "" }: { className?: string }) {
  const spokes = 7;
  const rings = [40, 85, 135, 190];
  const lines: { x1: number; y1: number; x2: number; y2: number }[] = [];
  for (let i = 0; i < spokes; i++) {
    const a = (Math.PI / 2 / (spokes - 1)) * i;
    const x2 = Math.cos(a) * 220;
    const y2 = Math.sin(a) * 220;
    lines.push({ x1: 0, y1: 0, x2, y2 });
  }
  return (
    <svg
      viewBox="0 0 220 220"
      className={`pointer-events-none select-none ${className}`}
      stroke="var(--ink)"
      strokeWidth="1"
      fill="none"
      opacity="0.08"
    >
      {lines.map((l, i) => (
        <line key={`s-${i}`} x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2} />
      ))}
      {rings.map((r) => {
        const pts = Array.from({ length: spokes }).map((_, i) => {
          const a = (Math.PI / 2 / (spokes - 1)) * i;
          return `${Math.cos(a) * r},${Math.sin(a) * r}`;
        });
        return <polyline key={r} points={pts.join(" ")} />;
      })}
    </svg>
  );
}
