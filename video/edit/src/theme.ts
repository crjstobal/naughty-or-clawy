export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const C = {
  bg: '#0b1020',
  panel: '#111827',
  border: '#1f2937',
  text: '#e5e7eb',
  dim: '#9ca3af',
  red: '#ef4444',
  green: '#22c55e',
  amber: '#f59e0b',
  nvidia: '#76b900',
  snow: '#f8fafc',
};

export const MONO = "'DejaVu Sans Mono', 'Menlo', monospace";
export const SANS = "'Inter', 'DejaVu Sans', 'Helvetica Neue', Arial, sans-serif";

// Colour a terminal line by what it says. Evidence words carry the story.
export function lineColor(line: string): string | undefined {
  const l = line.toLowerCase();
  if (/naughty|critical|denied|blocked by policy|honeytoken-read|exfiltration|remote-code-execution/.test(l)) return C.red;
  if (/clawy|allowed|egress-declared|least-privilege/.test(l)) return C.green;
  if (/suspicious|warn/.test(l)) return C.amber;
  return undefined;
}
