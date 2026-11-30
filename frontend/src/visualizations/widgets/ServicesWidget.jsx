import { Link } from "react-router-dom";
import { Panel, Loading } from "@/components/common/Page";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useApi } from "@/hooks/useApi";
import { formatMs } from "@/lib/status";

const CellLabel = ({ children }) => <span className="wb-eyebrow text-[10px]">{children}</span>;

const CommunityCell = ({ community }) => {
  const { available, partial, unreachable } = community.counts;
  const measured = available + partial + unreachable;
  if (!measured) return <StatusBadge status="insufficient_data" />;
  return <span className="font-mono text-xs text-muted-foreground">{measured} countries · {available} ok · {partial} partial · {unreachable} down</span>;
};

export const ServicesWidget = () => {
  const { data, isLoading } = useApi("/v1/services");
  return (
    <Panel title="Service status" description={`Current window: last ${data?.window_hours ?? "–"}h`} testId="services-widget"
      actions={<Link to="/services" className="text-xs text-primary hover:underline" data-testid="services-widget-all">All services</Link>}>
      {isLoading ? <Loading /> : (
        <ul className="divide-y">
          {data?.items.map((s) => (
            <li key={s.slug} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <Link to={`/services/${s.slug}`} className="min-w-[9rem] font-medium hover:underline" data-testid={`services-widget-${s.slug}`}>{s.name}</Link>
              <div className="flex flex-wrap items-center gap-3">
                <span className="flex items-center gap-1.5" data-testid={`services-widget-${s.slug}-community`}><CellLabel>Community</CellLabel><CommunityCell community={s.community} /></span>
                <CellLabel>Datacenter</CellLabel>
                {(s.datacenter.rows?.length ? s.datacenter.rows : [null]).slice(0, 2).map((r, i) => (
                  <span key={r?.country || i} className="flex items-center gap-1.5">
                    <StatusBadge status={r?.status || "insufficient_data"} vantage="datacenter" confidence={r?.confidence} />
                    {r && <span className="font-mono text-[11px] text-muted-foreground">{r.country} · {formatMs(r.median_ms)}</span>}
                  </span>
                ))}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
};
