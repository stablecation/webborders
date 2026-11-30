export const STATUSES = ["available", "partial", "unreachable", "insufficient_data"];

export const STATUS_COLORS = {
  available: "#10B981",
  partial: "#F59E0B",
  unreachable: "#EF4444",
  insufficient_data: "#64748B",
};

export const STATUS_CLASSES = {
  available: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-500/30",
  partial: "bg-amber-500/10 text-amber-700 dark:text-amber-400 border-amber-500/30",
  unreachable: "bg-rose-500/10 text-rose-700 dark:text-rose-400 border-rose-500/30",
  insufficient_data: "bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/30",
};

export const OUTCOME_TO_STATUS = { ok: "available", partial: "partial", failed: "unreachable" };

export const STAGES = ["dns", "tcp", "tls", "http"];

export function statusKey(status, confidence, vantage) {
  if (status === "available") {
    if (vantage === "datacenter") return "status.available_datacenter";
    return confidence === "corroborated" ? "status.available_confirmed" : "status.available_single";
  }
  if (status === "partial" || status === "unreachable") return `status.${status}`;
  return "status.insufficient_data";
}

export function formatMs(value) {
  if (value === null || value === undefined) return "—";
  if (value < 10) return `${Number(value).toFixed(1)} ms`;
  if (value >= 10000) return `${(value / 1000).toFixed(1)} s`;
  return `${Math.round(value)} ms`;
}

export function formatRatio(value) {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(value === 1 ? 0 : 1)}%`;
}

export function formatNumber(value) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat("en").format(value);
}

export function timeAgo(iso, now = Date.now()) {
  if (!iso) return "never";
  const seconds = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000));
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}

export function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export function bucketLabel(iso, bucket) {
  const d = new Date(iso);
  if (bucket === "hour") return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit" });
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}
