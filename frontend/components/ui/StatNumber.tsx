type StatNumberProps = {
  value: number | string;
  label: string;
  className?: string;
};

/** Big mono number over a small uppercase label — the Readout's building block. */
export function StatNumber({ value, label, className = "" }: StatNumberProps) {
  return (
    <div className={`flex flex-col items-start ${className}`}>
      <span className="font-mono text-3xl leading-none text-ink">{value}</span>
      <span className="font-body text-xs uppercase tracking-wide text-ink/70">{label}</span>
    </div>
  );
}
