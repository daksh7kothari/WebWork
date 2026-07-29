type SliderProps = {
  label: string;
  value: number;
  min?: number;
  max?: number;
  onChange: (value: number) => void;
  className?: string;
};

/** Labelled 0-100 tension slider, live value in mono. Styling lives in styles/tokens.css. */
export function Slider({ label, value, min = 0, max = 100, onChange, className = "" }: SliderProps) {
  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      <div className="flex items-center justify-between">
        <span className="font-body text-sm text-ink">{label}</span>
        <span className="font-mono text-sm text-ink">{value}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="tension-slider"
      />
    </div>
  );
}
