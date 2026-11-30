import { Link } from "react-router-dom";
import { Panel, Loading, EmptyState } from "@/components/common/Page";
import { OutcomeBadge } from "@/components/common/StatusBadge";
import { VantageBadge } from "@/components/common/VantageBadge";
import { useApi } from "@/hooks/useApi";
import { formatMs, timeAgo } from "@/lib/status";
import { useT } from "@/i18n";

export const LatestWidget = () => {
  const t = useT();
  const { data, isLoading } = useApi("/v1/measurements/latest", { limit: 12 }, { refetchInterval: 60_000 });
  return (
    <Panel title="Latest measurements" description="Raw observations as they arrive, newest first" testId="latest-widget">
      {isLoading ? <Loading /> : !data?.items.length ? (
        <EmptyState title="No measurements yet" description="Measurements appear here as soon as an agent submits them." />
      ) : (
        <ul className="divide-y text-sm">
          {data.items.map((m) => (
            <li key={m.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <div className="flex items-center gap-2">
                <Link to={`/services/${m.service_slug}`} className="font-medium hover:underline">{m.service_slug}</Link>
                <span className="font-mono text-xs text-muted-foreground">{m.country}</span>
                <VantageBadge vantage={m.vantage} />
              </div>
              <div className="flex items-center gap-3">
                {m.failure_reason && <span className="text-xs text-muted-foreground">{t(`reason.${m.failure_reason}`)}</span>}
                <OutcomeBadge outcome={m.outcome} />
                <span className="w-16 text-right font-mono text-xs">{formatMs(m.total_ms)}</span>
                <span className="w-14 text-right text-xs text-muted-foreground">{timeAgo(m.started_at)}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
};
