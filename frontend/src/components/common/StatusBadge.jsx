import { cn } from "@/lib/utils";
import { STATUS_CLASSES, STATUS_COLORS, statusKey } from "@/lib/status";
import { useT } from "@/i18n";

export const StatusDot = ({ status, className }) => (
  <span
    className={cn("inline-block h-2 w-2 shrink-0 rounded-full", status === "insufficient_data" && "hatch", className)}
    style={status === "insufficient_data" ? undefined : { backgroundColor: STATUS_COLORS[status] }}
    aria-hidden="true"
  />
);

export const StatusBadge = ({ status = "insufficient_data", confidence, vantage, className, testId }) => {
  const t = useT();
  return (
    <span
      data-testid={testId}
      data-status={status}
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium",
        STATUS_CLASSES[status] || STATUS_CLASSES.insufficient_data,
        className,
      )}
    >
      <StatusDot status={status} />
      {t(statusKey(status, confidence, vantage))}
    </span>
  );
};

export const OutcomeBadge = ({ outcome, testId }) => {
  const t = useT();
  const status = { ok: "available", partial: "partial", failed: "unreachable" }[outcome] || "insufficient_data";
  return (
    <span data-testid={testId} className={cn("inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium", STATUS_CLASSES[status])}>
      <StatusDot status={status} />
      {t(`outcome.${outcome}`)}
    </span>
  );
};
