// Shared formatters — money reads as $1.23M / $922K, always tabular.

export function money(n: number | null | undefined): string {
  if (n == null) return "—";
  if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (Math.abs(n) >= 1_000) return `$${Math.round(n / 1_000)}K`;
  return `$${Math.round(n)}`;
}

export function moneyFull(n: number | null | undefined): string {
  if (n == null) return "—";
  return `$${Math.round(n).toLocaleString("en-AU")}`;
}

export function num(n: number | null | undefined): string {
  if (n == null) return "—";
  return n.toLocaleString("en-AU");
}

export function pct(n: number | null | undefined, sign = true): string {
  if (n == null) return "—";
  const s = sign && n > 0 ? "+" : "";
  return `${s}${n.toFixed(1)}%`;
}
