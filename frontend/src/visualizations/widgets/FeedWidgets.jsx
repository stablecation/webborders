import { Link } from "react-router-dom";
import { Panel, Loading, EmptyState } from "@/components/common/Page";
import { EventList } from "@/components/EventList";
import { useApi } from "@/hooks/useApi";

export const AlertsWidget = () => {
  const { data, isLoading } = useApi("/v1/alerts", { limit: 6 });
  return (
    <Panel title="Availability changes" description="Significant status transitions" testId="alerts-widget"
      actions={<Link to="/alerts" className="text-xs text-primary hover:underline" data-testid="alerts-widget-all">Alert feed</Link>}>
      {isLoading ? <Loading /> : <EventList items={data?.items} compact testId="alerts-widget-list" />}
    </Panel>
  );
};

export const CoverageWidget = () => {
  const { data, isLoading } = useApi("/v1/coverage");
  const community = (data?.countries || []).filter((c) => c.vantage === "community");
  return (
    <Panel title="Community coverage" description="Countries with volunteer agents" testId="coverage-widget"
      actions={<Link to="/coverage" className="text-xs text-primary hover:underline" data-testid="coverage-widget-all">Coverage</Link>}>
      {isLoading ? <Loading /> : !community.length ? (
        <EmptyState
          title="No community agents yet"
          description="Every country shows insufficient data until volunteers run agents on residential, mobile or other non-datacenter networks."
          action={<Link to="/contribute" className="text-sm font-medium text-primary hover:underline" data-testid="coverage-widget-contribute">Run an agent</Link>}
        />
      ) : (
        <ul className="divide-y text-sm">
          {community.slice(0, 8).map((c) => (
            <li key={c.country} className="flex items-center justify-between py-2">
              <Link to={`/countries/${c.country}`} className="hover:underline">{c.country_name}</Link>
              <span className="font-mono text-xs text-muted-foreground">{c.online}/{c.agents} online</span>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
};
